"""Market-agnostic, leakage-safe Match-Factor backtesting.

One CSV row represents one event + market + model version. Supports multiple
models on the same event/market so baseline and hybrid forecasts can be
compared on identical settled events.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import datetime, timezone


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamps must include timezone")
    return dt.astimezone(timezone.utc)


def _mapping(value: str, label: str) -> dict:
    try:
        result = json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} must be a JSON object") from exc
    if not isinstance(result, dict) or not result:
        raise ValueError(f"{label} must be a non-empty JSON object")
    if any(not isinstance(k, str) or not k for k in result):
        raise ValueError(f"{label} keys must be non-empty strings")
    return result


def _probabilities(raw: dict) -> dict[str, float]:
    probs = {k: float(v) for k, v in raw.items()}
    if any(not math.isfinite(v) or v < 0 or v > 1 for v in probs.values()):
        raise ValueError("Probabilities must be finite values in [0, 1]")
    total = sum(probs.values())
    if not math.isclose(total, 1.0, rel_tol=0, abs_tol=1e-6):
        raise ValueError("Probabilities must sum to 1 (tolerance 1e-6)")
    return probs


def _no_vig(raw: dict, outcomes: set[str]) -> dict[str, float]:
    odds = {k: float(v) for k, v in raw.items()}
    if set(odds) != outcomes:
        raise ValueError("Market odds must contain exactly the model outcome keys")
    if any(not math.isfinite(v) or v <= 1 for v in odds.values()):
        raise ValueError("Decimal odds must be finite and greater than 1")
    implied = {k: 1.0 / v for k, v in odds.items()}
    total = sum(implied.values())
    return {k: v / total for k, v in implied.items()}


def validate_rows(rows: list[dict]) -> list[dict]:
    checked, seen = [], set()
    for row in rows:
        event_id = str(row.get("event_id", "")).strip()
        sport = str(row.get("sport", "")).strip().upper()
        market = str(row.get("market", "")).strip()
        model_name = str(row.get("model_name", "") or "unspecified").strip()
        model_version = str(row.get("model_version", "") or "unspecified").strip()
        if not event_id or not sport or not market or not model_name or not model_version:
            raise ValueError("event_id, sport, market and model identity are required")
        key = (event_id, market, model_name, model_version)
        if key in seen:
            raise ValueError(f"Duplicate event_id + market + model: {key}")
        seen.add(key)
        kickoff = parse_dt(row["kickoff_utc"])
        predicted = parse_dt(row["prediction_time_utc"])
        if predicted >= kickoff:
            raise ValueError(f"Data leakage: prediction is not before kickoff for {event_id}")
        probs = _probabilities(_mapping(row["probabilities_json"], "probabilities_json"))
        actual = str(row["actual"]).strip()
        if actual not in probs:
            raise ValueError(f"Actual outcome {actual!r} is absent from probabilities for {event_id}")
        odds_text = str(row.get("odds_json", "") or "").strip()
        market_probs = _no_vig(_mapping(odds_text, "odds_json"), set(probs)) if odds_text else None
        checked.append({
            **row, "event_id": event_id, "sport": sport, "market": market,
            "model_name": model_name, "model_version": model_version,
            "kickoff": kickoff, "probabilities": probs, "actual": actual,
            "market_probabilities": market_probs,
        })
    checked.sort(key=lambda r: (r["kickoff"], r["event_id"], r["market"],
                                r["model_name"], r["model_version"]))
    if not checked:
        raise ValueError("No valid prediction rows")
    return checked


def _score(rows: list[dict], bins: int) -> dict:
    eps, n = 1e-15, len(rows)
    logloss = brier = accuracy = 0.0
    market_logloss = market_brier = 0.0
    market_n = 0
    calibration = [[] for _ in range(bins)]
    for row in rows:
        probs, actual = row["probabilities"], row["actual"]
        logloss -= math.log(max(eps, probs[actual]))
        brier += sum((p - (1.0 if outcome == actual else 0.0)) ** 2
                     for outcome, p in probs.items())
        top = max(probs, key=probs.get)
        hit = float(top == actual)
        accuracy += hit
        confidence = probs[top]
        calibration[min(bins - 1, int(confidence * bins))].append((confidence, hit))
        market = row["market_probabilities"]
        if market is not None:
            market_logloss -= math.log(max(eps, market[actual]))
            market_brier += sum((p - (1.0 if outcome == actual else 0.0)) ** 2
                                for outcome, p in market.items())
            market_n += 1
    cal = [
        {"bin_low": i / bins, "bin_high": (i + 1) / bins, "count": len(bucket),
         "mean_confidence": round(sum(x[0] for x in bucket) / len(bucket), 5),
         "observed_accuracy": round(sum(x[1] for x in bucket) / len(bucket), 5)}
        for i, bucket in enumerate(calibration) if bucket
    ]
    return {
        "n": n, "log_loss": round(logloss / n, 6),
        "multiclass_brier": round(brier / n, 6),
        "accuracy": round(accuracy / n, 6),
        "market_comparison_n": market_n,
        "market_no_vig_log_loss": round(market_logloss / market_n, 6) if market_n else None,
        "market_no_vig_brier": round(market_brier / market_n, 6) if market_n else None,
        "calibration_top_class": cal,
    }


def evaluate(rows: list[dict], bins: int = 10) -> dict:
    if bins < 1:
        raise ValueError("bins must be >= 1")
    data = validate_rows(rows)
    groups = defaultdict(list)
    for row in data:
        groups[(row["sport"], row["market"], row["model_name"], row["model_version"])].append(row)
    by_model_market = {
        f"{sport}::{market}::{model}@{version}": _score(group, bins)
        for (sport, market, model, version), group in sorted(groups.items())
    }
    return {
        "n": len(data), "overall": _score(data, bins),
        "by_sport_market_model": by_model_market,
        "period_utc": {"from": data[0]["kickoff"].isoformat(),
                       "to": data[-1]["kickoff"].isoformat()},
        "warning": (
            "Use only genuinely archived pre-match probabilities and prices. "
            "Compare models only on identical event/market samples. Market metrics "
            "include rows with complete mutually-exclusive odds. This evaluator "
            "does not estimate ROI or fabricate missing history."
        ),
    }


def load_csv(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate archived sport-market predictions")
    parser.add_argument("--csv", required=True)
    parser.add_argument("--bins", type=int, default=10)
    args = parser.parse_args()
    print(json.dumps(evaluate(load_csv(args.csv), args.bins), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
