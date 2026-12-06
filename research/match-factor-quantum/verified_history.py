"""Participant histories built exclusively from Match-Factor verified Supabase rows.

This layer deliberately does not read SQLite or raw research tables. It accepts
canonical entity keys selected by the caller and reports sample shortfalls
instead of silently substituting unverified or pooled history.
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone
from functools import lru_cache
import importlib.util
import math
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

# Canonical, sport-specific statistics required before a complete history can
# be considered prediction-ready. Score-only rows never satisfy this contract.
MODEL_REQUIRED_STATS = {
    "NHL": ("shots_for", "shots_against", "power_play_goals",
            "power_play_opportunities", "penalty_kill_rate", "goalie_save_pct"),
    "KHL": ("shots_for", "shots_against", "power_play_goals",
            "power_play_opportunities", "penalty_kill_rate", "goalie_save_pct"),
    "NBA": ("pace", "possessions", "offensive_rating", "defensive_rating",
            "turnover_rate", "rebound_rate"),
    "FOOTBALL": ("xg_for", "xg_against", "shots_for", "shots_against"),
    "TENNIS": ("first_serve_points_won", "first_serve_points_played",
               "second_serve_points_won", "second_serve_points_played",
               "return_points_won", "return_points_played", "surface"),
    "AMERICAN_FOOTBALL": ("epa_per_play", "success_rate", "points_per_drive",
                          "turnover_rate", "red_zone_efficiency"),
    "NFL": ("epa_per_play", "success_rate", "points_per_drive",
            "turnover_rate", "red_zone_efficiency"),
    "NCAA_FOOTBALL": ("epa_per_play", "success_rate", "points_per_drive",
                      "turnover_rate", "red_zone_efficiency"),
    "VOLLEYBALL": ("serve_rally_win_rate", "receive_rally_win_rate",
                   "attack_efficiency", "block_points_per_set"),
    "MLB": ("starter_era", "starter_fip", "bullpen_era",
            "batting_order_strength", "park_factor"),
}

MODEL_TEXT_STATS = {"TENNIS": {"surface"}}


def _valid_model_stat(sport: str, field: str, value: Any) -> bool:
    if field in MODEL_TEXT_STATS.get(sport, set()):
        return isinstance(value, str) and bool(value.strip())
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


class VerifiedHistoryError(RuntimeError):
    """Raised when verified participant history violates its data contract."""



def _verified_field_paths_for_history(row: dict[str, Any], sport: str, as_of_utc: str | None) -> tuple[set[str], str | None]:
    """Validate every model statistic against its own Primary/Control field pair."""
    required_paths = ["/result", "/score", "/opponent_name", *[f"/stats/{field}" for field in MODEL_REQUIRED_STATS[sport]]]
    if as_of_utc is None:
        return set(), "an explicit as-of timestamp is required for per-field evidence"
    history_id = row.get("history_id")
    evidence = row.get("field_lineage")
    if not history_id or not isinstance(evidence, list):
        return set(), "history_id and a list of per-field evidence rows are required"
    module_path = Path(__file__).resolve().with_name("participant_field_provenance.py")
    spec = importlib.util.spec_from_file_location("mfq_participant_field_provenance_history", module_path)
    if spec is None or spec.loader is None:
        return set(), "participant field-lineage validator is unavailable"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        validated = module.validate_participant_field_lineage(
            {"stats": row.get("stats", {}), "lineup_context": row.get("lineup_context", {})},
            evidence,
            history_id=str(history_id),
            required_paths=required_paths,
            as_of_utc=as_of_utc,
        )
    except module.ParticipantFieldProvenanceError as exc:
        return set(), str(exc)
    return set(validated), None


def build_verified_participant_histories(
    rows: Iterable[dict[str, Any]],
    sport: str,
    before_date: str,
    entity_keys: Iterable[str],
    *,
    n: int = 20,
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    """Build separate last-N histories and optionally recheck QC at prediction time."""
    sport = sport.upper().strip()
    if sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {sport}")
    cutoff = date.fromisoformat(before_date)
    if not 1 <= n <= 20:
        raise ValueError("n must be between 1 and 20")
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
            "canonical_entity_key", "primary_source_id", "primary_upstream_owner_id",
            "primary_rights_approved", "control_source_id", "control_upstream_owner_id",
            "control_rights_approved", "qc_audit_id", "qc_status", "qc_checked_at_utc",
            "qc_expires_at_utc", "qc_policy_version", "qc_threshold_policy", "qc_sample_size", "qc_match_count",
            "qc_discrepancy_count", "qc_unresolved_material_discrepancies",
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
            _load_verified_data_adapter()._validate_primary_control(row, as_of_utc=as_of_utc)
        except Exception as exc:
            raise VerifiedHistoryError(
                "History row lacks rights-cleared primary provenance or valid independent QC."
            ) from exc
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
        verified_paths, lineage_error = _verified_field_paths_for_history(
            normalized, sport, as_of_utc
        )
        normalized["verified_field_paths"] = sorted(verified_paths)
        normalized["field_lineage_error"] = lineage_error
        normalized.pop("field_lineage", None)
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
        required_stats = MODEL_REQUIRED_STATS[sport]
        missing_stats = sorted({
            field
            for row in selected
            for field in required_stats
            if (
                not _valid_model_stat(sport, field, row["stats"].get(field))
                or f"/stats/{field}" not in row.get("verified_field_paths", [])
            )
        })
        prediction_sample_complete = n == 20 and count >= 20
        history_ready = prediction_sample_complete and not history_stale
        model_ready = history_ready and not missing_stats
        warnings = []
        if count < n:
            warnings.append(f"Only {count} of {n} requested verified pre-event matches are available.")
        if n < 20:
            warnings.append("Prediction readiness requires the full 20-match sample.")
        if history_stale:
            warnings.append(
                f"Latest verified match is {age_days if age_days is not None else 'unknown'} "
                f"days before the target date; freshness threshold is {stale_after_days} days."
            )
        if missing_stats:
            warnings.append(
                "Sport-specific model fields are missing or invalid across the selected sample: "
                + ", ".join(missing_stats)
                + "."
            )
        participants[key] = {
            "sample_size": count,
            "requested_sample_size": n,
            "required_sample_size": 20,
            "history_complete": count >= n,
            "prediction_sample_complete": prediction_sample_complete,
            "history_ready": history_ready,
            "missing_games": max(0, 20 - count),
            "latest_match_date": latest_match_date.isoformat() if latest_match_date else None,
            "age_days": age_days,
            "stale_after_days": stale_after_days,
            "history_stale": history_stale,
            "required_model_stats": list(required_stats),
            "missing_model_stats": missing_stats,
            "model_ready": model_ready,
            "ready_for_prediction": model_ready,
            "last_games": selected,
            "data_warning": " ".join(warnings) if warnings else None,
        }

    return {
        "sport": sport,
        "before_date": cutoff.isoformat(),
        "lookback": n,
        "participants": participants,
        "source_policy": "Rights-approved primary-source facts with current independent QC; verified Supabase facts only.",
        "leakage_guard": "Only completed verified rows strictly earlier than before_date and collected before the target date are accepted.",
        "model_scope": "Prediction readiness requires 20 fresh matches and an exact valid Primary/Control evidence pair for every sport-specific model statistic in every row. Parent-row provenance alone is insufficient; score-only rows are never substituted.",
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
    as_of_utc: str | None = None,
) -> dict[str, Any]:
    """Load primary-source rows with an as-of QC audit and build participant samples."""
    if as_of_utc is None:
        raise ValueError("as_of_utc is required for point-in-time participant histories.")
    selected_keys = list(dict.fromkeys(str(key).strip() for key in entity_keys))
    if not 1 <= len(selected_keys) <= 4 or any(not key for key in selected_keys):
        raise ValueError("entity_keys must contain between one and four non-empty canonical keys.")
    normalized_sport = sport.upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    if not 1 <= n <= 20:
        raise ValueError("n must be between 1 and 20")
    required_paths = [
        "/result",
        "/score",
        "/opponent_name",
        *[f"/stats/{field}" for field in MODEL_REQUIRED_STATS[normalized_sport]],
    ]
    adapter = _load_verified_data_adapter()
    rows = adapter.load_verified_participant_history_rows(
        normalized_sport,
        before_date,
        selected_keys,
        required_paths,
        as_of_utc,
        limit_per_entity=n,
    )
    return build_verified_participant_histories(
        rows, normalized_sport, before_date, selected_keys, n=n, as_of_utc=as_of_utc
    )
