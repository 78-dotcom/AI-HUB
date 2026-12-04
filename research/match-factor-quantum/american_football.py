"""American-football score simulation from explicit scoring-event rates.

NFL and NCAA callers must calibrate their own inputs separately. This prototype
does not fetch or infer drives, rosters, injuries, weather, or team rates.
"""
from __future__ import annotations

import math
import random


def _rate(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return value


def _probability(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return value


def _poisson(rate: float, rng: random.Random) -> int:
    """Knuth sampler; suitable for the modest scoring-event rates here."""
    if rate == 0:
        return 0
    limit = math.exp(-rate)
    product = 1.0
    count = 0
    while product > limit:
        count += 1
        product *= rng.random()
    return count - 1


def _team_score(safeties: float, field_goals: float, touchdowns: float,
                pat_success: float, rng: random.Random) -> int:
    score = 2 * _poisson(safeties, rng)
    score += 3 * _poisson(field_goals, rng)
    td_count = _poisson(touchdowns, rng)
    score += 6 * td_count
    score += sum(1 for _ in range(td_count) if rng.random() < pat_success)
    return score


def simulate_american_football(
    home_safeties: float,
    home_field_goals: float,
    home_touchdowns: float,
    away_safeties: float,
    away_field_goals: float,
    away_touchdowns: float,
    home_pat_success: float = 0.94,
    away_pat_success: float = 0.94,
    iterations: int = 50000,
    seed: int = 42,
    league: str = "UNSPECIFIED",
) -> dict:
    """Simulate scores from expected counts of safeties, FGs and TDs.

    NFL and NCAA should be calibrated and backtested independently. Regulation
    ties are currently resolved with a 50/50 overtime proxy, not OT rules.
    """
    if iterations < 1:
        raise ValueError("iterations must be positive")
    league = str(league).upper()
    if league not in {"NFL", "NCAA", "UNSPECIFIED"}:
        raise ValueError("league must be NFL, NCAA, or UNSPECIFIED")

    hs = _rate(home_safeties, "home_safeties")
    hf = _rate(home_field_goals, "home_field_goals")
    ht = _rate(home_touchdowns, "home_touchdowns")
    aws = _rate(away_safeties, "away_safeties")
    awf = _rate(away_field_goals, "away_field_goals")
    awt = _rate(away_touchdowns, "away_touchdowns")
    hpat = _probability(home_pat_success, "home_pat_success")
    apat = _probability(away_pat_success, "away_pat_success")

    rng = random.Random(seed)
    home_wins = away_wins = ties = 0
    margins, totals = [], []
    for _ in range(iterations):
        home = _team_score(hs, hf, ht, hpat, rng)
        away = _team_score(aws, awf, awt, apat, rng)
        if home > away:
            home_wins += 1
        elif away > home:
            away_wins += 1
        else:
            ties += 1
            if rng.random() < 0.5:
                home_wins += 1
            else:
                away_wins += 1
        margins.append(home - away)
        totals.append(home + away)

    def summary(values):
        ordered = sorted(values)
        n = len(ordered)
        return {
            "mean": round(sum(ordered) / n, 3),
            "p10": ordered[int(0.10 * (n - 1))],
            "median": ordered[n // 2],
            "p90": ordered[int(0.90 * (n - 1))],
        }

    return {
        "sport": "AMERICAN_FOOTBALL",
        "league": league,
        "iterations": iterations,
        "seed": seed,
        "probabilities": {
            "home_win": round(home_wins / iterations, 5),
            "away_win": round(away_wins / iterations, 5),
        },
        "fair_odds": {
            "home_win": round(iterations / home_wins, 3) if home_wins else None,
            "away_win": round(iterations / away_wins, 3) if away_wins else None,
        },
        "regulation_tie_rate": round(ties / iterations, 5),
        "margin_home_minus_away": summary(margins),
        "total_points": summary(totals),
        "warning": (
            "Scoring-event prototype only. Calibrate NFL and NCAA separately; "
            "requires opponent-adjusted drive/event rates, verified availability, "
            "weather and chronological out-of-sample validation. Regulation ties "
            "use a 50/50 overtime proxy, not league-specific overtime rules."
        ),
    }
