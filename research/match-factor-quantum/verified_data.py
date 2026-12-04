"""Fail-closed reader for three-owner verified Match-Factor score history.

The server-only RPC reads mfq.verified_score_history, backed by final-score
facts corroborated by independent owner groups. Single-source stats, xG,
shots and lineups are excluded. This module never reads raw tables or falls
back to SQLite, raw observations, or provider-specific IDs.
The caller must supply server-side service-role credentials; never ship these
credentials to a browser, mobile client, CSV, or source-control repository.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import date, datetime, time, timezone
from typing import Any

SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}
RPC = "mfq_verified_history"
PAGE_SIZE = 500
REQUIRED_FIELDS = {
    "sport", "competition", "season", "match_id", "match_date",
    "entity_type", "entity_name", "opponent_name", "result", "score",
    "stats", "lineup_context", "latest_collected_at_utc",
    "independent_owner_count", "corroborating_sources",
    "canonical_event_key", "canonical_entity_key",
}


class VerifiedDataError(RuntimeError):
    """Raised when verified data cannot be retrieved or fails its contract."""


def _credentials() -> tuple[str, str]:
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        raise VerifiedDataError(
            "Verified data unavailable: SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY must be configured server-side."
        )
    if not url.startswith("https://"):
        raise VerifiedDataError("SUPABASE_URL must use HTTPS.")
    return url, key


def _validate_row(row: Any, sport: str, before_date: str | None = None) -> dict:
    if not isinstance(row, dict):
        raise VerifiedDataError("Verified view returned a non-object row.")
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        raise VerifiedDataError(
            f"Verified view row is missing required fields: {sorted(missing)}"
        )
    if str(row["sport"]).upper() != sport:
        raise VerifiedDataError("Verified view returned a row for another sport.")
    try:
        owner_count = int(row["independent_owner_count"])
    except (TypeError, ValueError) as exc:
        raise VerifiedDataError("Invalid independent_owner_count.") from exc
    if owner_count < 3:
        raise VerifiedDataError("Row does not have three independent owners.")
    sources = row["corroborating_sources"]
    if (
        not isinstance(sources, list)
        or any(not isinstance(source, str) or not source.strip() for source in sources)
        or len({source.strip().casefold() for source in sources}) < 3
    ):
        raise VerifiedDataError("Row lacks three distinct corroborating source names.")
    if not str(row["canonical_event_key"] or "").strip():
        raise VerifiedDataError("Missing canonical_event_key.")
    if not str(row["canonical_entity_key"] or "").strip():
        raise VerifiedDataError("Missing canonical_entity_key.")
    if row["entity_type"] not in {"team", "player"}:
        raise VerifiedDataError("Verified row has an unsupported entity_type.")
    if any(not str(row[field] or "").strip() for field in (
        "competition", "match_id", "entity_name", "opponent_name", "result", "score",
        "canonical_event_key", "canonical_entity_key",
    )):
        raise VerifiedDataError("Verified row lacks required event, participant or result data.")
    if not isinstance(row["stats"], dict) or not isinstance(row["lineup_context"], dict):
        raise VerifiedDataError("Verified row stats and lineup_context must be JSON objects.")
    try:
        event_date = date.fromisoformat(str(row["match_date"])[:10])
    except (TypeError, ValueError) as exc:
        raise VerifiedDataError("Verified row has an invalid match_date.") from exc
    if before_date is not None:
        cutoff = date.fromisoformat(before_date)
        if event_date >= cutoff:
            raise VerifiedDataError("Verified row is not strictly before the target date.")
        try:
            collected = datetime.fromisoformat(
                str(row["latest_collected_at_utc"]).replace("Z", "+00:00")
            )
        except (TypeError, ValueError) as exc:
            raise VerifiedDataError("Verified row has an invalid collection timestamp.") from exc
        if collected.tzinfo is None:
            raise VerifiedDataError("Collection timestamps must include a timezone.")
        cutoff_utc = datetime.combine(cutoff, time.min, tzinfo=timezone.utc)
        if collected.astimezone(timezone.utc) >= cutoff_utc:
            raise VerifiedDataError("Verified data was collected on/after the target date.")
    return row


def load_verified_history(
    sport: str,
    before_date: str,
    *,
    page_size: int = PAGE_SIZE,
    entity_keys: list[str] | None = None,
) -> list[dict]:
    """Fetch verified participant-history rows strictly before target match date.

    Missing credentials, an unavailable RPC, an HTTP error, malformed response, or
    invalid row raises VerifiedDataError. No unverified fallback is attempted.
    """
    sport = sport.upper().strip()
    if sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {sport}")
    cutoff = date.fromisoformat(before_date).isoformat()
    if not 1 <= page_size <= 1000:
        raise ValueError("page_size must be between 1 and 1000")

    base_url, key = _credentials()
    endpoint = f"{base_url}/rest/v1/rpc/{RPC}"
    body_payload = {"p_sport": sport, "p_before_date": cutoff}
    if entity_keys is not None:
        selected_keys = list(dict.fromkeys(str(key).strip() for key in entity_keys))
        if not 1 <= len(selected_keys) <= 4 or any(not key for key in selected_keys):
            raise ValueError("entity_keys must contain between one and four non-empty canonical keys.")
        body_payload["p_entity_keys"] = selected_keys
    body = json.dumps(body_payload).encode("utf-8")
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Range-Unit": "items",
    }

    output: list[dict] = []
    offset = 0
    while True:
        request = urllib.request.Request(
            endpoint,
            data=body,
            headers={**headers, "Range": f"{offset}-{offset + page_size - 1}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read(500).decode("utf-8", errors="replace")
            raise VerifiedDataError(
                f"Verified Supabase view request failed (HTTP {exc.code}). "
                "Check that the public RPC exists and service_role EXECUTE "
                f"access is configured. Details: {detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise VerifiedDataError("Verified Supabase view is unreachable.") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VerifiedDataError("Verified Supabase view returned invalid JSON.") from exc

        if not isinstance(payload, list):
            raise VerifiedDataError("Verified Supabase view did not return a JSON array.")
        checked = [_validate_row(row, sport, cutoff) for row in payload]
        output.extend(checked)
        if len(payload) < page_size:
            break
        offset += page_size

    return output
