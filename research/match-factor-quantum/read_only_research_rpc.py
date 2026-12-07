"""Server-side, credential-gated reader for MFQ research evidence.

Calls one narrow Supabase RPC. The archive credential is sent only in a
private header from Render to Supabase; it is never returned to callers.
Every row remains research-only and prediction-ineligible.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import urlparse

from source_roles import exact_primary_control, source_metadata, source_role

RPC_NAME = "mfq_read_research_bundle"
MAX_PAGE_SIZE = 500
MAX_ROWS = 5000
SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL",
    "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}
SPORT_LABELS = {
    "AMERICAN_FOOTBALL": {"AMERICAN_FOOTBALL", "AMERICAN_FOOTBALL_NFL_NCAA", "NFL", "NCAA_FOOTBALL"},
    "FOOTBALL": {"FOOTBALL", "MAJOR_FOOTBALL"},
}


class ResearchDataError(RuntimeError):
    """Raised when the research-only data contract cannot be met."""


def _credentials() -> tuple[str, str, str]:
    base = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    publishable = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()
    archive_key = os.environ.get("MFQ_ARCHIVE_KEY", "").strip()
    if not base.startswith("https://") or not publishable or not archive_key:
        raise ResearchDataError("Supabase research credentials are not configured server-side.")
    return base, publishable, archive_key


def _utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ResearchDataError("before_utc must be a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ResearchDataError("before_utc must include an explicit timezone.")
    parsed = parsed.astimezone(timezone.utc)
    if parsed > datetime.now(timezone.utc):
        raise ResearchDataError("before_utc cannot be in the future.")
    return parsed


def _source_url_matches_base_url(row: dict[str, Any]) -> bool:
    try:
        source = urlparse(str(row.get("source_url") or ""))
        base = urlparse(str(row.get("base_url") or ""))
    except ValueError:
        return False
    if source.scheme != "https" or not source.hostname or base.scheme not in {"https", "http"} or not base.hostname:
        return False
    source_host = source.hostname.lower().removeprefix("www.")
    base_host = base.hostname.lower().removeprefix("www.")
    return (
        source_host == base_host
        or source_host.endswith("." + base_host)
        or (base_host == "github.com" and source_host == "raw.githubusercontent.com")
    )


def _rpc(
    sport: str, cutoff: datetime, limit: int, offset: int,
    fact_types: list[str] | None, entity_names: list[str] | None,
) -> dict[str, Any]:
    base, publishable, archive_key = _credentials()
    body = json.dumps({
        "p_sport": sport,
        "p_cutoff_utc": cutoff.isoformat(),
        "p_limit": limit,
        "p_offset": offset,
        "p_fact_types": fact_types,
        "p_entity_names": entity_names,
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{base}/rest/v1/rpc/{RPC_NAME}",
        data=body,
        headers={
            "apikey": publishable,
            "Authorization": f"Bearer {publishable}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Content-Profile": "public",
            "X-MFQ-Archive-Key": archive_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise ResearchDataError(
            f"Supabase research RPC failed (HTTP {exc.code}): {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ResearchDataError("Supabase research RPC is unreachable.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ResearchDataError("Supabase research RPC returned invalid JSON.") from exc
    if not isinstance(payload, dict) or payload.get("prediction_eligible") is not False:
        raise ResearchDataError("Supabase returned an invalid or unsafe research bundle.")
    return payload


def load_research_evidence_bundle(
    sport: str,
    before_utc: str,
    *,
    fact_types: list[str] | None = None,
    entity_names: list[str] | None = None,
    page_size: int = 250,
    max_rows_per_table: int = 2000,
) -> dict[str, Any]:
    normalized = str(sport or "").strip().upper()
    if normalized not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized}")
    if not 1 <= page_size <= MAX_PAGE_SIZE:
        raise ValueError(f"page_size must be between 1 and {MAX_PAGE_SIZE}")
    if not 1 <= max_rows_per_table <= MAX_ROWS:
        raise ValueError(f"max_rows_per_table must be between 1 and {MAX_ROWS}")
    if fact_types is not None and (not fact_types or any(not str(x).strip() for x in fact_types)):
        raise ValueError("fact_types must contain non-empty values.")
    if entity_names is not None and (not entity_names or any(not str(x).strip() for x in entity_names)):
        raise ValueError("entity_names must contain non-empty values.")

    cutoff = _utc(before_utc)
    observations: list[dict[str, Any]] = []
    history: list[dict[str, Any]] = []
    verified_scores: list[dict[str, Any]] = []
    verified_entity_history: list[dict[str, Any]] = []
    totals = {
        "research_observations": 0,
        "entity_match_history": 0,
        "verified_score_history": 0,
        "verified_entity_match_history": 0,
    }
    offset = 0

    while offset < max_rows_per_table:
        size = min(page_size, max_rows_per_table - offset)
        bundle = _rpc(normalized, cutoff, size, offset, fact_types, entity_names)
        if bundle.get("sport_filter") != normalized:
            raise ResearchDataError("Supabase returned a different sport filter.")
        if _utc(str(bundle.get("cutoff_utc"))) != cutoff:
            raise ResearchDataError("Supabase returned a different point-in-time cutoff.")

        for key, target, time_field in (
            ("research_observations", observations, "observed_at_utc"),
            ("entity_match_history", history, "collected_at_utc"),
            ("verified_score_history", verified_scores, "latest_collected_at_utc"),
            ("verified_entity_match_history", verified_entity_history, "latest_collected_at_utc"),
        ):
            section = bundle.get(key)
            if not isinstance(section, dict) or not isinstance(section.get("rows"), list):
                raise ResearchDataError(f"Supabase returned malformed {key}.")
            totals[key] = int(section.get("total", 0))
            for row in section["rows"]:
                if not isinstance(row, dict) or row.get("prediction_eligible") is not False:
                    raise ResearchDataError(f"{key} contains an unsafe row.")
                captured = _utc(str(row.get(time_field)))
                if captured >= cutoff:
                    raise ResearchDataError(f"{key} contains post-cutoff evidence.")
                if str(row.get("sport", "")).upper() not in SPORT_LABELS.get(normalized, {normalized}):
                    raise ResearchDataError(f"{key} contains a row for another sport.")
                if key in {"entity_match_history", "verified_score_history", "verified_entity_match_history"}:
                    try:
                        event_date = date.fromisoformat(str(row.get("match_date"))[:10])
                    except (TypeError, ValueError) as exc:
                        raise ResearchDataError(f"{key} contains an invalid match_date.") from exc
                    if event_date >= cutoff.date():
                        raise ResearchDataError(f"{key} contains an event on/after cutoff date.")
                if key in {"verified_score_history", "verified_entity_match_history"}:
                    owner_ids = row.get("corroborating_upstream_owner_ids")
                    owner_count = int(row.get("independent_owner_count") or 0)
                    unique_owner_ids = (
                        {str(x).strip() for x in owner_ids if str(x).strip()}
                        if isinstance(owner_ids, list) else set()
                    )
                    source_ids = row.get("corroborating_source_ids")
                    unique_source_ids = (
                        {str(x).strip() for x in source_ids if str(x).strip()}
                        if isinstance(source_ids, list) else set()
                    )
                    owner_keys = row.get("corroborating_owner_keys")
                    unique_owner_keys = (
                        {str(x).strip() for x in owner_keys if str(x).strip()}
                        if isinstance(owner_keys, list) else set()
                    )
                    source_names = row.get("corroborating_sources")
                    unique_source_names = (
                        {str(x).strip() for x in source_names if str(x).strip()}
                        if isinstance(source_names, list) else set()
                    )
                    allowed_entity_types = {"player", "athlete", "individual"} if normalized == "TENNIS" else {"team"}
                    if (
                        not all(isinstance(value, list) for value in (owner_ids, source_ids, owner_keys, source_names))
                        or owner_count != len(unique_owner_ids)
                        or len(owner_ids) != len(unique_owner_ids)
                        or len(source_ids) != len(unique_source_ids)
                        or len(owner_keys) != len(unique_owner_keys)
                        or len(source_names) != len(unique_source_names)
                        or len(unique_owner_ids) != 2
                        or len(unique_source_ids) != 2
                        or len(unique_owner_keys) != 2
                        or len(unique_source_names) != 2
                    ):
                        raise ResearchDataError(f"{key} contains malformed or duplicate provenance arrays.")
                    reviewed = {
                        source_id: source_metadata(source_id, normalized)
                        for source_id in unique_source_ids
                    }
                    primary_ids = [
                        source_id for source_id, meta in reviewed.items()
                        if meta and meta["role"] == "primary"
                    ]
                    control_ids = [
                        source_id for source_id, meta in reviewed.items()
                        if meta and meta["role"] == "control"
                    ]
                    if len(primary_ids) != 1 or len(control_ids) != 1:
                        raise ResearchDataError(f"{key} does not contain exactly one reviewed primary and one reviewed control.")
                    pair_source_ids = sorted((primary_ids[0], control_ids[0]))
                    pair_metadata = [reviewed[source_id] for source_id in pair_source_ids]
                    pair_owner_ids = sorted({meta["upstream_owner_id"] for meta in pair_metadata})
                    pair_owner_keys = sorted({meta["owner_key"] for meta in pair_metadata})
                    pair_source_names = sorted({meta["source_name"] for meta in pair_metadata})
                    if (
                        len(pair_owner_ids) != 2
                        or len(pair_owner_keys) != 2
                        or not set(pair_owner_ids).issubset(unique_owner_ids)
                        or not set(pair_owner_keys).issubset(unique_owner_keys)
                        or not exact_primary_control(
                            pair_source_ids, normalized,
                            owner_ids=pair_owner_ids, owner_keys=pair_owner_keys,
                        )
                        or not row.get("canonical_event_key")
                        or not row.get("canonical_entity_key")
                        or str(row.get("entity_type", "")).strip().lower() not in allowed_entity_types
                        or not row.get("result")
                        or not row.get("score")
                    ):
                        raise ResearchDataError(f"{key} failed its exact-1+1-independent-upstream-owner provenance gate.")
                    item = dict(row)
                    # Normalize to the designated pair only. Any other source
                    # candidates are intentionally excluded from the evidence.
                    item["independent_owner_count"] = 2
                    item["corroborating_source_ids"] = pair_source_ids
                    item["corroborating_upstream_owner_ids"] = pair_owner_ids
                    item["corroborating_owner_keys"] = pair_owner_keys
                    item["corroborating_sources"] = pair_source_names
                    item["corroborating_source_roles"] = [
                        reviewed[source_id]["role"] for source_id in pair_source_ids
                    ]
                    eligibility_status = "verified_1plus1_research_only"
                else:
                    if (
                        row.get("source_enabled") is not True
                        or row.get("source_rights_cleared") is not True
                        or not row.get("rights_reviewed_at_utc")
                        or not str(row.get("rights_notes") or "").strip()
                        or not row.get("source_id")
                        or not row.get("source_url")
                        or not row.get("base_url")
                        or not row.get("owner_key")
                        or not row.get("upstream_owner_id")
                        or not row.get("verification_basis")
                        or not _source_url_matches_base_url(row)
                    ):
                        raise ResearchDataError(f"{key} contains a disabled, unlicensed or incomplete source record.")
                    eligibility_status = "research_only_unverified"
                if key == "entity_match_history":
                    item = dict(row)
                    item["source_role"] = source_role(
                        row.get("source_id"), normalized, row.get("upstream_owner_id")
                    )
                elif key not in {"verified_score_history", "verified_entity_match_history"}:
                    item = dict(row)
                item["_mfq_table"] = key
                item["eligibility_status"] = eligibility_status
                target.append(item)

        offset += size
        if offset >= min(totals.values()) and all(
            len(bundle[key]["rows"]) < size for key in totals
        ):
            break
        if all(offset >= totals[key] for key in totals):
            break

    return {
        "sport": normalized,
        "before_utc": cutoff.isoformat(),
        "research_observations": observations,
        "entity_match_history": history,
        "verified_score_history": verified_scores,
        "verified_entity_match_history": verified_entity_history,
        "counts": totals,
        "prediction_eligible": False,
        "status": "research_only",
        "warning": "Only verified_score_history and verified_entity_match_history rows have passed the exact-1+1-independent-upstream-owner and documented-rights gate. Raw research is rights-cleared and owner-mapped but remains unverified until 1+1 agreement. All returned rows remain prediction-ineligible; verified score rows contain no xG, shots or verified lineups.",
    }
