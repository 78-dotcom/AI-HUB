"""Fail-closed orchestration gate between verified history and sport engines.

This module is deliberately not a predictor. It ensures a market engine is
never called unless every requested participant has 20 fresh, two-owner,
pre-event verified matches with the complete sport-specific statistics and
all required target-event checks have been independently confirmed.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Iterable

SUPPORTED_SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB",
}

REQUIRED_PRE_EVENT_CHECKS = {
    "NHL": ("confirmed_goalies", "lineups", "injuries"),
    "NBA": ("starting_lineups", "injuries"),
    "KHL": ("confirmed_goalies", "lineups", "injuries"),
    "FOOTBALL": ("lineups", "injuries", "suspensions"),
    "TENNIS": ("player_status", "surface"),
    "AMERICAN_FOOTBALL": ("starting_quarterbacks", "injuries", "inactive_players"),
    "NFL": ("starting_quarterbacks", "injuries", "inactive_players"),
    "NCAA_FOOTBALL": ("starting_quarterbacks", "injuries", "inactive_players"),
    "VOLLEYBALL": ("starting_lineups", "injuries"),
    "MLB": ("starting_pitchers", "batting_orders", "bullpen_status"),
}


class PredictionBlocked(RuntimeError):
    """Raised when a prediction is requested without a complete verified input set."""


def _validate_target_kickoff(value: str) -> datetime:
    try:
        kickoff = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Timestamp must be a valid ISO-8601 value.") from exc
    if kickoff.tzinfo is None:
        raise ValueError("Timestamp must include a timezone.")
    return kickoff.astimezone(timezone.utc)



def _game_has_verified_provenance(game: Any, entity_key: str) -> bool:
    if not isinstance(game, dict) or game.get("canonical_entity_key") != entity_key:
        return False
    try:
        owner_count = int(game.get("independent_owner_count", 0))
    except (TypeError, ValueError):
        return False
    sources = game.get("corroborating_sources")
    return (
        owner_count >= 2
        and isinstance(sources, list)
        and len({
            str(source).strip().casefold()
            for source in sources
            if str(source).strip()
        }) >= 2
    )

def _load_verified_histories(sport: str, cutoff_date: str, entity_keys: list[str]) -> dict[str, Any]:
    """Production-only loader: always use the server-side verified Supabase adapter."""
    from pathlib import Path
    import importlib.util
    module_path = Path(__file__).resolve().with_name("verified_history.py")
    spec = importlib.util.spec_from_file_location("mfq_verified_history_gate_adapter", module_path)
    if spec is None or spec.loader is None:
        raise PredictionBlocked("Verified history loader is unavailable; no fallback is permitted.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_verified_participant_histories(sport, cutoff_date, entity_keys, n=20)


def run_verified_prediction(
    *,
    sport: str,
    market: str,
    target_kickoff_utc: str,
    entity_keys: Iterable[str],
    pre_event_checks: dict[str, Any],
    engine: Callable[..., Any],
) -> dict[str, Any]:
    """Run an injected market engine only after every fail-closed gate passes."""
    normalized_sport = str(sport or "").upper().strip()
    if normalized_sport not in SUPPORTED_SPORTS:
        raise ValueError(f"Unsupported Match-Factor sport: {normalized_sport}")
    if not isinstance(market, str) or not market.strip():
        raise ValueError("A specific market is required.")
    if not callable(engine):
        raise TypeError("A callable sport/market engine is required.")

    kickoff = _validate_target_kickoff(target_kickoff_utc)
    cutoff_date = kickoff.date().isoformat()
    selected = list(dict.fromkeys(str(key or "").strip() for key in entity_keys))
    if not 2 <= len(selected) <= 4 or any(not key for key in selected):
        raise ValueError("Provide two to four non-empty canonical participant keys.")

    required_checks = REQUIRED_PRE_EVENT_CHECKS[normalized_sport]
    if not isinstance(pre_event_checks, dict):
        pre_event_checks = {}
    missing_checks = []
    for check in required_checks:
        evidence = pre_event_checks.get(check)
        if not isinstance(evidence, dict) or evidence.get("verified") is not True:
            missing_checks.append(check)
            continue
        owners = evidence.get("independent_owner_ids")
        source_ids = evidence.get("source_ids")
        if (
            not isinstance(owners, list)
            or len({str(owner).strip() for owner in owners if str(owner).strip()}) < 2
            or not isinstance(source_ids, list)
            or len({str(source).strip() for source in source_ids if str(source).strip()}) < 2
        ):
            missing_checks.append(check)
            continue
        try:
            checked_at = _validate_target_kickoff(evidence.get("checked_at_utc", ""))
        except ValueError:
            missing_checks.append(check)
            continue
        if checked_at >= kickoff or "value" not in evidence or evidence.get("value") is None:
            missing_checks.append(check)

    if missing_checks:
        return {
            "status": "blocked",
            "sport": normalized_sport,
            "market": market.strip(),
            "target_kickoff_utc": kickoff.isoformat(),
            "reason": "Target-event checks lack two-owner evidence or were collected at/after kickoff.",
            "missing_pre_event_checks": missing_checks,
            "engine_called": False,
        }

    try:
        histories = _load_verified_histories(normalized_sport, cutoff_date, selected)
    except Exception as exc:
        raise PredictionBlocked(
            "Verified Supabase history is unavailable or invalid; no raw-data fallback was used."
        ) from exc

    participants = histories.get("participants") if isinstance(histories, dict) else None
    if not isinstance(participants, dict):
        raise PredictionBlocked("Verified history returned no participant map.")

    blocked: dict[str, list[str]] = {}
    for key in selected:
        participant = participants.get(key)
        reasons: list[str] = []
        if not isinstance(participant, dict):
            reasons.append("participant history is missing")
        else:
            games = participant.get("last_games")
            if (
                participant.get("sample_size") != 20
                or not isinstance(games, list)
                or len(games) != 20
            ):
                reasons.append("fewer than 20 verified pre-event matches")
            elif any(not _game_has_verified_provenance(game, key) for game in games):
                reasons.append("one or more historical matches lack two-owner verified provenance")
            if participant.get("history_stale") is not False:
                reasons.append("history is stale or freshness is unknown")
            if participant.get("model_ready") is not True:
                reasons.append("sport-specific statistics are incomplete")
            if participant.get("ready_for_prediction") is not True:
                reasons.append("verified history is not prediction-ready")
            if participant.get("missing_model_stats") != []:
                reasons.append("required model statistics are missing")
        if reasons:
            blocked[key] = reasons

    if blocked:
        return {
            "status": "blocked",
            "sport": normalized_sport,
            "market": market.strip(),
            "target_kickoff_utc": kickoff.isoformat(),
            "reason": "One or more participants failed the verified-history gate.",
            "blocked_participants": blocked,
            "engine_called": False,
        }

    # The engine receives only the verified participant histories selected
    # above; it is never handed a raw-data or SQLite fallback handle.
    result = engine(
        sport=normalized_sport,
        market=market.strip(),
        target_kickoff_utc=kickoff.isoformat(),
        participants={key: participants[key] for key in selected},
    )
    return {
        "status": "engine_completed",
        "sport": normalized_sport,
        "market": market.strip(),
        "target_kickoff_utc": kickoff.isoformat(),
        "engine_called": True,
        "result": result,
        "input_contract": "20 fresh, two-owner verified pre-event matches per participant; sport-specific required statistics; target-event checks passed.",
    }
