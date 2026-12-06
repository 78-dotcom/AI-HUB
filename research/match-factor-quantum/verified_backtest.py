"""Chronological walk-forward evaluation using only the verified prediction gate.

The evaluator never loads SQLite/raw event history. It runs each prediction
engine before retrieving the post-kickoff outcome label, so the actual result
cannot leak into engine execution. Blocked fixtures are reported separately
and are not silently dropped from coverage reporting.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

try:
    from prediction_gate import PredictionBlocked, run_verified_prediction
except ImportError:  # package-style import
    from .prediction_gate import PredictionBlocked, run_verified_prediction


def _utc(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("kickoff_utc must be an ISO-8601 timestamp.") from exc
    if result.tzinfo is None:
        raise ValueError("kickoff_utc must include a timezone.")
    return result


def _strictly_after(observed_utc: Any, kickoff_utc: str) -> bool:
    """Require a timezone-aware observation strictly later than kickoff."""
    try:
        observed = _utc(str(observed_utc)).astimezone(timezone.utc)
        kickoff = _utc(kickoff_utc).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return False
    return observed > kickoff


def _probabilities(value: Any) -> dict[str, float]:
    if not isinstance(value, dict) or len(value) < 2:
        raise ValueError("Engine output must contain at least two outcome probabilities.")
    probabilities: dict[str, float] = {}
    for outcome, raw in value.items():
        if not isinstance(outcome, str) or not outcome.strip():
            raise ValueError("Probability outcome labels must be non-empty strings.")
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError("Outcome probabilities must be numeric.")
        probability = float(raw)
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("Outcome probabilities must be finite and in [0, 1].")
        probabilities[outcome] = probability
    if not math.isclose(sum(probabilities.values()), 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Outcome probabilities must sum to 1.")
    return probabilities


def _load_verified_settlement(
    sport: str, canonical_event_key: str, kickoff_utc: str
) -> dict[str, Any] | None:
    """Load one rights-cleared primary final-result fact with traceable provenance and QC."""
    from pathlib import Path
    import importlib.util
    module_path = Path(__file__).resolve().with_name("verified_data.py")
    spec = importlib.util.spec_from_file_location("mfq_verified_settlement_adapter", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Verified settlement adapter is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = module.load_verified_event_facts(
        sport,
        canonical_event_key,
        datetime.now(timezone.utc).isoformat(),
        after_utc=kickoff_utc,
        fact_types=["final_result"],
    )
    if len(rows) != 1:
        return None
    row = rows[0]
    if not isinstance(row, dict) or not _strictly_after(row.get("latest_observed_at_utc"), kickoff_utc):
        return None
    value = row.get("fact_value")
    if not isinstance(value, dict) or not isinstance(value.get("outcome"), str):
        return None
    if row.get("fact_type") != "final_result" or row.get("canonical_event_key") != canonical_event_key:
        return None
    return {"actual": value["outcome"], "evidence": row}


def evaluate_verified_walk_forward(
    fixtures: Iterable[dict[str, Any]],
    *,
    engine: Callable[..., Any],
) -> dict[str, Any]:
    """Evaluate fixtures in kickoff order; load predictions and labels from verified sources.

    Each fixture requires a canonical event_id, sport, market, kickoff_utc,
    canonical_event_key and participant entity_keys. Target facts are read
    before kickoff; the final_result label is independently loaded from the
    same rights-filtered Supabase view strictly after kickoff and after the
    prediction engine has completed. Actual results never enter the engine.
    """
    ordered = list(fixtures)
    normalized = []
    seen = set()
    for fixture in ordered:
        if not isinstance(fixture, dict):
            raise ValueError("Every walk-forward fixture must be an object.")
        required = {"event_id", "sport", "market", "kickoff_utc", "canonical_event_key", "entity_keys"}
        missing = required - set(fixture)
        if missing:
            raise ValueError(f"Fixture is missing required fields: {sorted(missing)}")
        kickoff = _utc(fixture["kickoff_utc"])
        if not isinstance(fixture["event_id"], str) or not fixture["event_id"].strip():
            raise ValueError("event_id must be a non-empty canonical event identifier.")
        if not isinstance(fixture["canonical_event_key"], str) or not fixture["canonical_event_key"].strip():
            raise ValueError("canonical_event_key must be non-empty.")
        event_key = (fixture["event_id"], str(fixture["sport"]).upper(),
                     str(fixture["market"]), kickoff.isoformat(), tuple(fixture["entity_keys"]))
        if event_key in seen:
            raise ValueError("Duplicate walk-forward fixture identity.")
        seen.add(event_key)
        normalized.append((kickoff, fixture))
    normalized.sort(key=lambda item: item[0])

    scored = []
    blocked = []
    for kickoff, fixture in normalized:
        try:
            gated = run_verified_prediction(
                sport=fixture["sport"],
                market=fixture["market"],
                target_kickoff_utc=kickoff.isoformat(),
                entity_keys=fixture["entity_keys"],
                canonical_event_key=fixture["canonical_event_key"],
                engine=engine,
            )
        except PredictionBlocked as exc:
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": str(exc),
            })
            continue

        if gated["status"] != "engine_completed":
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": gated.get("reason", "Prediction gate blocked this fixture."),
                "details": gated,
            })
            continue

        prediction = gated["result"]
        if not isinstance(prediction, dict) or "probabilities" not in prediction:
            raise ValueError("Market engine must return a probabilities object.")
        probabilities = _probabilities(prediction["probabilities"])

        try:
            settlement = _load_verified_settlement(
                fixture["sport"], fixture["canonical_event_key"], kickoff.isoformat()
            )
        except Exception as exc:
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": f"Verified settlement lookup failed: {exc}",
            })
            continue
        if not isinstance(settlement, dict) or not isinstance(settlement.get("actual"), str):
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": "No unique rights-cleared primary final_result fact with valid QC is available after kickoff.",
            })
            continue

        actual = settlement["actual"]
        if actual not in probabilities:
            raise ValueError("Verified final_result outcome does not match engine probability labels.")
        brier = sum(
            (probability - (1.0 if outcome == actual else 0.0)) ** 2
            for outcome, probability in probabilities.items()
        )
        log_loss = -math.log(max(1e-15, probabilities[actual]))
        scored.append({
            "event_id": fixture["event_id"],
            "kickoff_utc": kickoff.isoformat(),
            "sport": fixture["sport"],
            "market": fixture["market"],
            "actual": actual,
            "probabilities": probabilities,
            "predicted": max(probabilities, key=probabilities.get),
            "brier_score": brier,
            "log_loss": log_loss,
        })

    count = len(scored)
    return {
        "status": "evaluated" if count else "no_verified_predictions",
        "fixtures_total": len(normalized),
        "fixtures_scored": count,
        "fixtures_blocked": len(blocked),
        "coverage": count / len(normalized) if normalized else 0.0,
        "mean_brier_score": sum(row["brier_score"] for row in scored) / count if count else None,
        "mean_log_loss": sum(row["log_loss"] for row in scored) / count if count else None,
        "accuracy": sum(row["predicted"] == row["actual"] for row in scored) / count if count else None,
        "predictions": scored,
        "blocked": blocked,
        "protocol": "Chronological kickoff order; 20 fresh primary-source participant matches with current independent QC; rights-filtered primary target facts observed before kickoff; prediction engine completes before final_result labels are fetched from the same rights-filtered view strictly after kickoff; actual outcome never enters engine execution; blocked fixtures excluded from accuracy and retained in coverage.",
        "limitations": "No ROI, EV or closing-line value is reported because archived bookmaker prices and settlement rules are not part of this verified walk-forward input.",
    }
