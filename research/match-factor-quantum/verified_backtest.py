"""Chronological walk-forward evaluation using only the verified prediction gate.

The evaluator never loads SQLite/raw event history and never passes the actual
outcome to the prediction engine. Blocked fixtures are reported separately
and are not silently dropped from coverage reporting.
"""
from __future__ import annotations

import math
from datetime import datetime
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


def evaluate_verified_walk_forward(
    fixtures: Iterable[dict[str, Any]],
    *,
    engine: Callable[..., Any],
) -> dict[str, Any]:
    """Evaluate fixtures in kickoff order; score only predictions passing the gate.

    Each fixture requires a canonical event_id, sport, market, kickoff_utc,
    entity_keys, two-owner pre_event_checks, actual, and two-owner
    actual_evidence timestamped at or after kickoff. The actual result is held
    outside the gate and is never passed to the prediction engine.
    """
    ordered = list(fixtures)
    normalized = []
    seen = set()
    for fixture in ordered:
        if not isinstance(fixture, dict):
            raise ValueError("Every walk-forward fixture must be an object.")
        required = {"event_id", "sport", "market", "kickoff_utc", "entity_keys", "pre_event_checks", "actual", "actual_evidence"}
        missing = required - set(fixture)
        if missing:
            raise ValueError(f"Fixture is missing required fields: {sorted(missing)}")
        kickoff = _utc(fixture["kickoff_utc"])
        if not isinstance(fixture["event_id"], str) or not fixture["event_id"].strip():
            raise ValueError("event_id must be a non-empty canonical event identifier.")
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
        evidence = fixture["actual_evidence"]
        if not isinstance(evidence, dict) or evidence.get("verified") is not True:
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": "Actual result lacks verified settlement evidence.",
            })
            continue
        owners = evidence.get("independent_owner_ids")
        source_ids = evidence.get("source_ids")
        if (
            not isinstance(owners, list)
            or len({str(owner).strip() for owner in owners if str(owner).strip()}) < 2
            or not isinstance(source_ids, list)
            or len({str(source).strip() for source in source_ids if str(source).strip()}) < 2
            or evidence.get("value") != fixture["actual"]
        ):
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": "Actual result lacks two-owner agreement or does not match settlement evidence.",
            })
            continue
        try:
            settled_at = _utc(evidence.get("checked_at_utc", ""))
        except (TypeError, ValueError):
            settled_at = None
        if settled_at is None or settled_at < kickoff:
            blocked.append({
                "event_id": fixture["event_id"],
                "kickoff_utc": kickoff.isoformat(),
                "sport": fixture["sport"],
                "market": fixture["market"],
                "reason": "Settlement evidence must be timestamped at or after kickoff.",
            })
            continue

        try:
            gated = run_verified_prediction(
                sport=fixture["sport"],
                market=fixture["market"],
                target_kickoff_utc=kickoff.isoformat(),
                entity_keys=fixture["entity_keys"],
                pre_event_checks=fixture["pre_event_checks"],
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
        actual = fixture["actual"]
        if not isinstance(actual, str) or actual not in probabilities:
            raise ValueError("Actual outcome must match one of the engine probability labels.")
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
        "protocol": "Chronological kickoff order; 20 fresh two-owner verified participant matches; two-owner pre-kickoff target checks; two-owner post-kickoff settlement evidence; actual outcome never enters the engine; blocked fixtures excluded from accuracy and retained in coverage.",
        "limitations": "No ROI, EV or closing-line value is reported because archived bookmaker odds and settlement rules are not part of this verified walk-forward input.",
    }
