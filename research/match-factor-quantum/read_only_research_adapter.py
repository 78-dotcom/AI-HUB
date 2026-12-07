"""Read-only, point-in-time access to Match-Factor raw research tables.

This adapter is deliberately an evidence/research reader, NOT a prediction-data
adapter. Raw research observations and entity history can contain provisional,
single-source, or rights-unreviewed material. Every returned row is therefore
marked prediction_eligible=False. Promotion requires the separate Primary /
independent-Control QC gate and must never be inferred here.

Only HTTPS GET requests are issued. No insert, update, delete, RPC mutation,
schema change, or fallback to local/SQLite data is implemented.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from typing import Any

OBSERVATION_FIELDS = (
    "observation_id,sport,competition,event_name,subject,fact_type,fact_value,"
    "confidence,source_id,source_url,observed_at_utc,valid_for_utc,notes,"
    "created_at_utc,canonical_event_key,canonical_fact_key"
)
HISTORY_FIELDS = (
    "history_id,sport,competition,season,match_id,match_date,entity_type,"
    "entity_name,opponent_name,opponent_strength,venue_or_surface,result,score,"
    "stats,lineup_context,source_id,source_url,collected_at_utc,quality_status,"
    "notes,canonical_event_key,canonical_entity_key"
)
SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL",
    "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}
MAX_PAGE_SIZE = 500
MAX_ROWS = 5000


class ResearchDataError(RuntimeError):
    """Raised when the read-only research data contract cannot be met."""


def _credentials() -> tuple[str, str]:
    base = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not base or not key:
        raise ResearchDataError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured "
            "server-side; research data is unavailable."
        )
    if not base.startswith("https://"):
        raise ResearchDataError("SUPABASE_URL must use HTTPS.")
    return base, key


def _aware_utc(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ResearchDataError(f"{field} must be a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ResearchDataError(f"{field} must include an explicit timezone.")
    return parsed.astimezone(timezone.utc)


def _sport(value: str) -> str:
    normalized = str(value or "").strip().upper()
    if normalized not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized}")
    return normalized


def _get_page(
    table: str,
    *,
    fields: str,
    filters: dict[str, str],
    offset: int,
    limit: int,
) -> list[dict[str, Any]]:
    if table not in {"research_observations", "entity_match_history"}:
        raise ValueError("Only approved read-only research tables may be queried.")
    base, key = _credentials()
    params = {"select": fields, **filters, "order": (
        "observed_at_utc.desc" if table == "research_observations"
        else "match_date.desc,collected_at_utc.desc"
    ), "limit": str(limit), "offset": str(offset)}
    url = f"{base}/rest/v1/{table}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={
            "apikey": key,
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "Accept-Profile": "mfq",
            "Range-Unit": "items",
            "Range": f"{offset}-{offset + limit - 1}",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise ResearchDataError(
            f"Read-only Supabase request failed for {table} (HTTP {exc.code}): {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ResearchDataError(f"Supabase research table {table} is unreachable.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ResearchDataError(f"Supabase research table {table} returned invalid JSON.") from exc
    if not isinstance(payload, list) or any(not isinstance(row, dict) for row in payload):
        raise ResearchDataError(f"Supabase research table {table} returned an invalid row set.")
    return payload


def _read_table(
    table: str,
    *,
    fields: str,
    filters: dict[str, str],
    page_size: int,
    max_rows: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    offset = 0
    while offset < max_rows:
        size = min(page_size, max_rows - offset)
        page = _get_page(
            table, fields=fields, filters=filters, offset=offset, limit=size
        )
        rows.extend(page)
        if len(page) < size:
            break
        offset += len(page)
    return rows


def _stamp_research_only(row: dict[str, Any], table: str) -> dict[str, Any]:
    item = dict(row)
    item["_mfq_table"] = table
    item["prediction_eligible"] = False
    item["eligibility_status"] = "research_only_unverified"
    item["canonical_identity_complete"] = bool(
        item.get("canonical_event_key") and (
            item.get("canonical_fact_key") or item.get("canonical_entity_key")
        )
    )
    item["eligibility_reason"] = (
        "Raw research rows are not approved model inputs. A rights-cleared "
        "Primary assignment and a passing independent-Control QC audit are "
        "required by the separate prediction gate."
    )
    return item


def load_research_observations(
    sport: str,
    before_utc: str,
    *,
    fact_types: list[str] | None = None,
    page_size: int = 250,
    max_rows: int = 2000,
) -> list[dict[str, Any]]:
    """Read observations captured strictly before the target event timestamp."""
    normalized_sport = _sport(sport)
    cutoff = _aware_utc(before_utc, "before_utc")
    if not 1 <= page_size <= MAX_PAGE_SIZE:
        raise ValueError(f"page_size must be between 1 and {MAX_PAGE_SIZE}")
    if not 1 <= max_rows <= MAX_ROWS:
        raise ValueError(f"max_rows must be between 1 and {MAX_ROWS}")
    filters = {
        "sport": f"ilike.{normalized_sport}",
        "observed_at_utc": f"lt.{cutoff.isoformat()}",
    }
    if fact_types is not None:
        selected = list(dict.fromkeys(str(value).strip() for value in fact_types))
        if not selected or any(not value for value in selected):
            raise ValueError("fact_types must contain non-empty values.")
        encoded = ",".join(selected)
        filters["fact_type"] = f"in.({encoded})"
    rows = _read_table(
        "research_observations", fields=OBSERVATION_FIELDS, filters=filters,
        page_size=page_size, max_rows=max_rows,
    )
    output = []
    for row in rows:
        observed = _aware_utc(row.get("observed_at_utc"), "observed_at_utc")
        if observed >= cutoff:
            raise ResearchDataError("Post-cutoff observation returned by Supabase.")
        if str(row.get("sport", "")).upper() != normalized_sport:
            raise ResearchDataError("Supabase returned an observation for another sport.")
        if not row.get("source_id") or not row.get("source_url"):
            raise ResearchDataError("Observation lacks source provenance.")
        if not row.get("fact_type") or row.get("fact_value") is None:
            raise ResearchDataError("Observation lacks fact type or value.")
        output.append(_stamp_research_only(row, "research_observations"))
    return output


def load_entity_match_history(
    sport: str,
    before_utc: str,
    *,
    entity_names: list[str] | None = None,
    page_size: int = 250,
    max_rows: int = 2000,
) -> list[dict[str, Any]]:
    """Read completed participant history with both event-time and capture-time guards.

    Imported historical results may be used as past outcomes for a future event
    only when they were already present in the database before that event.
    They cannot be backdated into a historical backtest whose target predates
    the database capture timestamp.
    """
    normalized_sport = _sport(sport)
    cutoff = _aware_utc(before_utc, "before_utc")
    cutoff_date = cutoff.date().isoformat()
    if not 1 <= page_size <= MAX_PAGE_SIZE:
        raise ValueError(f"page_size must be between 1 and {MAX_PAGE_SIZE}")
    if not 1 <= max_rows <= MAX_ROWS:
        raise ValueError(f"max_rows must be between 1 and {MAX_ROWS}")
    filters = {
        "sport": f"ilike.{normalized_sport}",
        "match_date": f"lt.{cutoff_date}",
        "collected_at_utc": f"lt.{cutoff.isoformat()}",
    }
    if entity_names is not None:
        selected = list(dict.fromkeys(str(value).strip() for value in entity_names))
        if not selected or any(not value for value in selected):
            raise ValueError("entity_names must contain non-empty values.")
        filters["entity_name"] = "in.(" + ",".join(selected) + ")"
    rows = _read_table(
        "entity_match_history", fields=HISTORY_FIELDS, filters=filters,
        page_size=page_size, max_rows=max_rows,
    )
    output = []
    for row in rows:
        try:
            event_date = date.fromisoformat(str(row.get("match_date"))[:10])
        except (TypeError, ValueError) as exc:
            raise ResearchDataError("History row has an invalid match_date.") from exc
        captured = _aware_utc(row.get("collected_at_utc"), "collected_at_utc")
        if event_date >= cutoff.date() or captured >= cutoff:
            raise ResearchDataError("Post-cutoff history row returned by Supabase.")
        if str(row.get("sport", "")).upper() != normalized_sport:
            raise ResearchDataError("Supabase returned history for another sport.")
        if not row.get("source_id") or not row.get("source_url"):
            raise ResearchDataError("History row lacks source provenance.")
        # Older imported rows can lack canonical keys; retain for research/QC only.
        output.append(_stamp_research_only(row, "entity_match_history"))
    return output


def load_research_evidence_bundle(
    sport: str,
    before_utc: str,
    *,
    fact_types: list[str] | None = None,
    entity_names: list[str] | None = None,
    page_size: int = 250,
    max_rows_per_table: int = 2000,
) -> dict[str, Any]:
    """Return a timestamp-bounded research bundle; never a betting recommendation."""
    normalized_sport = _sport(sport)
    cutoff = _aware_utc(before_utc, "before_utc")
    observations = load_research_observations(
        normalized_sport, cutoff.isoformat(), fact_types=fact_types,
        page_size=page_size, max_rows=max_rows_per_table,
    )
    history = load_entity_match_history(
        normalized_sport, cutoff.isoformat(), entity_names=entity_names,
        page_size=page_size, max_rows=max_rows_per_table,
    )
    return {
        "sport": normalized_sport,
        "before_utc": cutoff.isoformat(),
        "research_observations": observations,
        "entity_match_history": history,
        "prediction_eligible": False,
        "status": "research_only",
        "warning": (
            "This bundle preserves raw evidence and point-in-time cutoffs. "
            "It is not a verified prediction input and must not be sent to "
            "the betting decision engine."
        ),
    }
