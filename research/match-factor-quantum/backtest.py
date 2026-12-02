"""Chronological, out-of-sample evaluation utilities for Match-Factor.

This module evaluates archived pre-match predictions. It deliberately does not
create historical odds or predictions that were never captured. Each row must
contain a prediction timestamp earlier than kickoff and a realized outcome.
"""
from __future__ import annotations
import argparse, csv, json, math
from datetime import datetime, timezone
from pathlib import Path

OUTCOMES = ("home", "draw", "away")

def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamps must include timezone")
    return dt.astimezone(timezone.utc)

def normalize_probabilities(row: dict) -> dict:
    probs = {k: float(row[f"p_{k}"]) for k in OUTCOMES}
    if any(not math.isfinite(v) or v < 0 or v > 1 for v in probs.values()):
        raise ValueError("Probabilities must be finite values in [0, 1]")
    total = sum(probs.values())
    if total <= 0:
        raise ValueError("Probability sum must be positive")
    return {k: v / total for k, v in probs.items()}

def validate_prediction_rows(rows: list[dict]) -> list[dict]:
    checked = []
    for row in rows:
        kickoff = parse_dt(row["kickoff_utc"])
        predicted = parse_dt(row["prediction_time_utc"])
        if predicted >= kickoff:
            raise ValueError(f"Data leakage: prediction timestamp is not before kickoff for {row.get('event_id')}")
        actual = row["actual"].lower()
        if actual not in OUTCOMES:
            raise ValueError(f"Unsupported actual outcome: {actual}")
        checked.append({**row, "actual": actual, "kickoff": kickoff,
                        "probabilities": normalize_probabilities(row)})
    checked.sort(key=lambda r: (r["kickoff"], str(r.get("event_id", ""))))
    return checked

def evaluate(rows: list[dict], bins: int = 10) -> dict:
    if bins < 1:
        raise ValueError("bins must be >= 1")
    data = validate_prediction_rows(rows)
    if not data:
        raise ValueError("No valid prediction rows")
    eps = 1e-15
    logloss = 0.0
    brier = 0.0
    correct = 0
    calibration = [[] for _ in range(bins)]
    for row in data:
        probs, actual = row["probabilities"], row["actual"]
        logloss -= math.log(max(eps, probs[actual]))
        brier += sum((probs[k] - (1.0 if k == actual else 0.0)) ** 2 for k in OUTCOMES)
        predicted = max(OUTCOMES, key=lambda k: probs[k])
        correct += predicted == actual
        confidence = probs[predicted]
        idx = min(bins - 1, int(confidence * bins))
        calibration[idx].append((confidence, float(predicted == actual)))
    n = len(data)
    cal = []
    for i, bucket in enumerate(calibration):
        if bucket:
            cal.append({"bin_low": i / bins, "bin_high": (i + 1) / bins,
                        "count": len(bucket),
                        "mean_confidence": round(sum(x[0] for x in bucket)/len(bucket), 5),
                        "observed_accuracy": round(sum(x[1] for x in bucket)/len(bucket), 5)})
    return {"n": n, "log_loss": round(logloss/n, 6),
            "multiclass_brier": round(brier/n, 6),
            "accuracy": round(correct/n, 6),
            "uniform_baseline_log_loss": round(math.log(3), 6),
            "uniform_baseline_brier": round(2/3, 6),
            "calibration_top_class": cal,
            "period_utc": {"from": data[0]["kickoff"].isoformat(),
                           "to": data[-1]["kickoff"].isoformat()},
            "warning": "Metrics are meaningful only for genuinely archived pre-match predictions; no missing odds or predictions are fabricated."}

def remove_overround(decimal_odds: dict) -> dict:
    """Proportional margin removal for a complete mutually-exclusive market."""
    if not decimal_odds:
        raise ValueError("At least one outcome price is required")
    implied = {}
    for outcome, price in decimal_odds.items():
        price = float(price)
        if not math.isfinite(price) or price <= 1:
            raise ValueError("Decimal odds must be finite and greater than 1")
        implied[outcome] = 1.0 / price
    total = sum(implied.values())
    return {"overround": round(total - 1.0, 6),
            "raw_implied": implied,
            "no_vig_probability": {k: v / total for k, v in implied.items()}}

def load_csv(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def main():
    p = argparse.ArgumentParser(description="Evaluate archived pre-match predictions")
    p.add_argument("--csv", required=True, help="CSV with event_id,kickoff_utc,prediction_time_utc,p_home,p_draw,p_away,actual")
    p.add_argument("--bins", type=int, default=10)
    a = p.parse_args()
    print(json.dumps(evaluate(load_csv(a.csv), a.bins), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
