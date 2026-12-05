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

REQUIRED_PRE_EVENT_FACTS = {
    "NHL": ("confirmed_goalie", "lineup", "injury_status"),
    "NBA": ("starting_lineup", "injury_status"),
    "KHL": ("confirmed_goalie", "lineup", "injury_status"),
    "FOOTBALL": ("lineup", "injury_status", "suspension_status"),
    "TENNIS": ("player_status", "surface"),
    "AMERICAN_FOOTBALL": ("starting_quarterback", "injury_status", "inactive_list"),
    "NFL": ("starting_quarterback", "injury_status", "inactive_list"),
    "NCAA_FOOTBALL": ("starting_quarterback", "injury_status", "inactive_list"),
    "VOLLEYBALL": ("starting_lineup", "injury_status"),
    "MLB": ("starting_pitcher", "batting_order", "bullpen_availability"),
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



def _load_verified_target_facts(
    sport: str, canonical_event_key: str, before_utc: str, fact_types: list[str]
) -> list[dict[str, Any]]:
    """Production-only loader for two-owner, rights-cleared event facts."""
    from pathlib import Path
    import importlib.util
    module_path = Path(__file__).resolve().with_name("verified_data.py")
    spec = importlib.util.spec_from_file_location("mfq_verified_event_facts_adapter", module_path)
    if spec is None or spec.loader is None:
        raise PredictionBlocked("Verified event-facts adapter is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_verified_event_facts(
        sport, canonical_event_key, before_utc, fact_types=fact_types
    )


def run_verified_prediction(
    *,
    sport: str,
    market: str,
    target_kickoff_utc: str,
    entity_keys: Iterable[str],
    canonical_event_key: str,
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

    event_key = str(canonical_event_key or "").strip()
    if not event_key:
        raise ValueError("A canonical_event_key is required.")

    required_fact_types = list(REQUIRED_PRE_EVENT_FACTS[normalized_sport])

    try:
        histories = _load_verified_histories(normalized_sport, cutoff_date, selected)
        target_facts = _load_verified_target_facts(
            normalized_sport, event_key, kickoff.isoformat(), required_fact_types
        )
    except Exception as exc:
        raise PredictionBlocked(
            "Verified Supabase participant history or target-event facts are unavailable; no raw-data fallback was used."
        ) from exc

    facts_by_type: dict[str, list[dict[str, Any]]] = {}
    for fact in target_facts:
        if not isinstance(fact, dict):
            raise PredictionBlocked("Verified target-event facts contain a non-object row.")
        if fact.get("canonical_event_key") != event_key or str(fact.get("sport", "")).upper() != normalized_sport:
            raise PredictionBlocked("Verified target-event facts contain another sport or event.")
        try:
            owner_count = int(fact.get("independent_owner_count", 0))
        except (TypeError, ValueError):
            owner_count = 0
        sources = fact.get("corroborating_sources")
        source_ids = fact.get("corroborating_source_ids")
        if (
            owner_count < 2
            or not isinstance(sources, list)
            or len({str(item).strip().casefold() for item in sources if str(item).strip()}) < 2
            or not isinstance(source_ids, list)
            or len({str(item).strip() for item in source_ids if str(item).strip()}) < 2
        ):
            raise PredictionBlocked("A target-event fact lacks two independent source owners.")
        try:
            observed = _validate_target_kickoff(fact.get("latest_observed_at_utc", ""))
        except ValueError as exc:
            raise PredictionBlocked("A target-event fact has an invalid observation timestamp.") from exc
        if observed >= kickoff:
            raise PredictionBlocked("A target-event fact was observed at/after kickoff.")
        fact_type = str(fact.get("fact_type") or "").strip()
        if fact_type not in required_fact_types or fact.get("fact_value") is None:
            raise PredictionBlocked("A target-event fact has an unsupported type or empty value.")
        facts_by_type.setdefault(fact_type, []).append(fact)

    missing_fact_types = [fact_type for fact_type in required_fact_types if not facts_by_type.get(fact_type)]
    if missing_fact_types:
        return {
            "status": "blocked",
            "sport": normalized_sport,
            "market": market.strip(),
            "target_kickoff_utc": kickoff.isoformat(),
            "reason": "Target-event facts are not verified by two independent, rights-cleared owners.",
            "missing_target_facts": missing_fact_types,
            "engine_called": False,
        }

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
        target_facts=facts_by_type,
    )
    return {
        "status": "engine_completed",
        "sport": normalized_sport,
        "market": market.strip(),
        "target_kickoff_utc": kickoff.isoformat(),
        "engine_called": True,
        "result": result,
        "input_contract": "20 fresh, two-owner verified pre-event matches per participant; sport-specific required statistics; target-event facts read from the rights-filtered Supabase view with two independent owners and observed strictly before kickoff.",
    }
