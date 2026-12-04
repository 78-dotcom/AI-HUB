"""Participant histories built exclusively from Match-Factor verified Supabase rows.

This layer deliberately does not read SQLite or raw research tables. It accepts
canonical entity keys selected by the caller and reports sample shortfalls
instead of silently substituting unverified or pooled history.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone
from functools import lru_cache
import importlib.util
from pathlib import Path
from typing import Any, Iterable

SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}

# A complete count can still be stale. These are conservative operational
# freshness warnings, separate from the strict point-in-time leakage cutoff.
STALE_AFTER_DAYS = {
    "NHL": 90, "NBA": 90, "KHL": 90, "FOOTBALL": 120, "TENNIS": 45,
    "AMERICAN_FOOTBALL": 210, "NFL": 210, "NCAA_FOOTBALL": 210,
    "VOLLEYBALL": 120, "MLB": 90,
}


class VerifiedHistoryError(RuntimeError):
    """Raised when verified participant history violates its data contract."""


def build_verified_participant_histories(
    rows: Iterable[dict[str, Any]],
    sport: str,
    before_date: str,
    entity_keys: Iterable[str],
    *,
    n: int = 20,
) -> dict[str, Any]:
    """Build a separate last-N history for each canonical participant key."""
    sport = sport.upper().strip()
    if sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {sport}")
    cutoff = date.fromisoformat(before_date)
    if n < 1:
        raise ValueError("n must be >= 1")
    requested = list(dict.fromkeys(str(key).strip() for key in entity_keys))
    if not requested or any(not key for key in requested):
        raise ValueError("At least one non-empty canonical entity key is required.")

    grouped: dict[str, dict[str, dict[str, Any]]] = {key: {} for key in requested}
    for row in rows:
        if not isinstance(row, dict):
            raise VerifiedHistoryError("Verified history contains a non-object row.")
        required_fields = {
            "sport", "competition", "match_date", "match_id", "entity_type", "entity_name",
            "opponent_name", "result", "score", "stats", "lineup_context",
            "latest_collected_at_utc", "canonical_event_key",
            "canonical_entity_key", "independent_owner_count",
            "corroborating_sources",
        }
        missing = required_fields - set(row)
        if missing:
            raise VerifiedHistoryError(f"Verified history row is missing fields: {sorted(missing)}")
        if str(row.get("sport", "")).upper() != sport:
            raise VerifiedHistoryError("Verified history contains a row for another sport.")
        try:
            event_date = date.fromisoformat(str(row["match_date"])[:10])
        except (KeyError, TypeError, ValueError) as exc:
            raise VerifiedHistoryError("Verified history contains an invalid match_date.") from exc
        if event_date >= cutoff:
            raise VerifiedHistoryError("Post-cutoff match found in verified history.")
        entity_key = str(row.get("canonical_entity_key") or "").strip()
        event_key = str(row.get("canonical_event_key") or "").strip()
        if not entity_key or not event_key:
            raise VerifiedHistoryError("Canonical event/entity keys are mandatory.")
        try:
            owner_count = int(row.get("independent_owner_count", 0))
        except (TypeError, ValueError) as exc:
            raise VerifiedHistoryError("Invalid independent_owner_count.") from exc
        sources = row.get("corroborating_sources")
        if (
            owner_count < 3
            or not isinstance(sources, list)
            or any(not isinstance(source, str) or not source.strip() for source in sources)
            or len({source.strip().casefold() for source in sources}) < 3
        ):
            raise VerifiedHistoryError("History row lacks three independent corroborating sources.")
        if row.get("entity_type") not in {"team", "player"}:
            raise VerifiedHistoryError("Verified history has an unsupported entity_type.")
        if any(not str(row.get(field) or "").strip() for field in ("entity_name", "opponent_name", "result", "score")):
            raise VerifiedHistoryError("Verified history is missing participant or completed-result data.")
        if not isinstance(row.get("stats"), dict) or not isinstance(row.get("lineup_context"), dict):
            raise VerifiedHistoryError("Verified history stats and lineup_context must be JSON objects.")
        try:
            collected = datetime.fromisoformat(
                str(row.get("latest_collected_at_utc") or "").replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise VerifiedHistoryError("Verified history has an invalid collection timestamp.") from exc
        if collected.tzinfo is None:
            raise VerifiedHistoryError("Collection timestamps must include a timezone.")
        cutoff_utc = datetime.combine(cutoff, time.min, tzinfo=timezone.utc)
        if collected.astimezone(timezone.utc) >= cutoff_utc:
            raise VerifiedHistoryError("Verified data was collected on/after the target date.")
        if entity_key not in grouped:
            continue

        normalized = dict(row)
        normalized["match_date"] = event_date.isoformat()
        prior = grouped[entity_key].get(event_key)
        if prior is not None:
            compare_fields = ("match_date", "match_id", "entity_name", "opponent_name",
                              "result", "score", "stats", "lineup_context")
            if any(prior.get(field) != normalized.get(field) for field in compare_fields):
                raise VerifiedHistoryError(
                    f"Conflicting duplicate verified event for {entity_key}: {event_key}"
                )
            continue
        grouped[entity_key][event_key] = normalized

    participants: dict[str, Any] = {}
    for key in requested:
        ordered = sorted(
            grouped[key].values(),
            key=lambda row: (row["match_date"], row["canonical_event_key"]),
        )
        selected = ordered[-n:]
        count = len(selected)
        latest_match_date = date.fromisoformat(selected[-1]["match_date"]) if selected else None
        age_days = (cutoff - latest_match_date).days if latest_match_date else None
        stale_after_days = STALE_AFTER_DAYS[sport]
        history_stale = age_days is None or age_days > stale_after_days
        warnings = []
        if count < n:
            warnings.append(f"Only {count} of {n} required verified pre-event matches are available.")
        if history_stale:
            warnings.append(
                f"Latest verified match is {age_days if age_days is not None else 'unknown'} "
                f"days before the target date; freshness threshold is {stale_after_days} days."
            )
        participants[key] = {
            "sample_size": count,
            "required_sample_size": n,
            "history_complete": count >= n,
            "missing_games": max(0, n - count),
            "latest_match_date": latest_match_date.isoformat() if latest_match_date else None,
            "age_days": age_days,
            "stale_after_days": stale_after_days,
            "history_stale": history_stale,
            "ready_for_prediction": count >= n and not history_stale,
            "last_games": selected,
            "data_warning": " ".join(warnings) if warnings else None,
        }

    return {
        "sport": sport,
        "before_date": cutoff.isoformat(),
        "lookback": n,
        "participants": participants,
        "source_policy": "Three independent upstream owner groups; verified Supabase facts only.",
        "leakage_guard": "Only completed verified rows strictly earlier than before_date and collected before the target date are accepted.",
        "model_scope": "Verified final-score history only; lineups, xG, shots and player metrics are excluded.",
    }


@lru_cache(maxsize=1)
def _load_verified_data_adapter():
    """Load the sibling adapter reliably despite this directory's hyphenated name."""
    module_path = Path(__file__).resolve().with_name("verified_data.py")
    spec = importlib.util.spec_from_file_location("mfq_verified_data_adapter", module_path)
    if spec is None or spec.loader is None:
        raise VerifiedHistoryError("verified_data adapter is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_verified_participant_histories(
    sport: str,
    before_date: str,
    entity_keys: Iterable[str],
    *,
    n: int = 20,
) -> dict[str, Any]:
    """Load verified Supabase rows and build independent participant samples."""
    selected_keys = list(dict.fromkeys(str(key).strip() for key in entity_keys))
    if not 1 <= len(selected_keys) <= 4 or any(not key for key in selected_keys):
        raise ValueError("entity_keys must contain between one and four non-empty canonical keys.")
    adapter = _load_verified_data_adapter()
    rows = adapter.load_verified_history(sport, before_date, entity_keys=selected_keys)
    return build_verified_participant_histories(rows, sport, before_date, selected_keys, n=n)
