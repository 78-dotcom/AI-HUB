"""MLB run simulation using overdispersed starter/bullpen run components.

Inputs are pre-match expected runs over nine innings. This research prototype
does not fetch or infer pitchers, batting orders, bullpen availability, park or
weather effects. Calibrate all rates from verified, pre-game data.
"""
from __future__ import annotations

import math
import random


def _positive(value: float, name: str, allow_zero: bool = False) -> float:
    value = float(value)
    if not math.isfinite(value) or value < 0 or (not allow_zero and value == 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be finite and {qualifier}")
    return value


def _poisson(rate: float, rng: random.Random) -> int:
    if rate == 0:
        return 0
    limit = math.exp(-rate)
    product = 1.0
    count = 0
    while product > limit:
        count += 1
        product *= rng.random()
    return count - 1


def _negative_binomial_mean(mean: float, shape: float, rng: random.Random) -> int:
    """Gamma-Poisson mixture with E[X]=mean and Var[X]=mean+mean²/shape."""
    if mean == 0:
        return 0
    latent_rate = rng.gammavariate(shape, mean / shape)
    return _poisson(latent_rate, rng)


def _nine_inning_runs(starter_mean: float, bullpen_mean: float,
                      shape: float, rng: random.Random) -> int:
    return (
        _negative_binomial_mean(starter_mean, shape, rng)
        + _negative_binomial_mean(bullpen_mean, shape, rng)
    )


def _play_extra_inning(
    home: int, away: int, home_rate: float, away_rate: float,
    rng: random.Random,
) -> tuple[int, int, str | None]:
    """Play the top and bottom halves, including a walk-off cap."""
    away += _poisson(away_rate, rng)
    home_runs = _poisson(home_rate, rng)
    if home + home_runs > away:
        # The home team stops batting as soon as it takes the lead.
        home = away + 1
        return home, away, "home"
    home += home_runs
    if away > home:
        return home, away, "away"
    return home, away, None


def simulate_mlb(
    home_runs_vs_opponent_starter: float,
    home_runs_vs_opponent_bullpen: float,
    away_runs_vs_opponent_starter: float,
    away_runs_vs_opponent_bullpen: float,
    home_extra_inning_runs_per_inning: float = 0.55,
    away_extra_inning_runs_per_inning: float = 0.55,
    dispersion_shape: float = 4.0,
    iterations: int = 50000,
    seed: int = 42,
) -> dict:
    """Simulate nine-inning runs plus extra innings until a winner is decided.

    Starter/bullpen run inputs are the runs expected to be scored by each named
    batting team against the opposing starter and opposing bullpen across its
    nine-inning batting allowance. They must already account for opponent
    offense, pitcher quality and park context.
    """
    if iterations < 1:
        raise ValueError("iterations must be positive")
    hs = _positive(home_runs_vs_opponent_starter, "home_runs_vs_opponent_starter", allow_zero=True)
    hb = _positive(home_runs_vs_opponent_bullpen, "home_runs_vs_opponent_bullpen", allow_zero=True)
    aws = _positive(away_runs_vs_opponent_starter, "away_runs_vs_opponent_starter", allow_zero=True)
    awb = _positive(away_runs_vs_opponent_bullpen, "away_runs_vs_opponent_bullpen", allow_zero=True)
    he = _positive(home_extra_inning_runs_per_inning,
                   "home_extra_inning_runs_per_inning")
    ae = _positive(away_extra_inning_runs_per_inning,
                   "away_extra_inning_runs_per_inning")
    shape = _positive(dispersion_shape, "dispersion_shape")

    rng = random.Random(seed)
    home_wins = away_wins = extra_games = 0
    margins, totals, extra_innings = [], [], []

    for _ in range(iterations):
        home = _nine_inning_runs(hs, hb, shape, rng)
        away = _nine_inning_runs(aws, awb, shape, rng)
        innings = 0
        while home == away:
            innings += 1
            home, away, winner = _play_extra_inning(home, away, he, ae, rng)
            if winner is not None:
                break
            # Guard only against pathological RNG/input combinations.
            if innings >= 1000 and home == away:
                if rng.random() < 0.5:
                    home += 1
                else:
                    away += 1
        if innings:
            extra_games += 1
        extra_innings.append(innings)
        margins.append(home - away)
        totals.append(home + away)
        if home > away:
            home_wins += 1
        else:
            away_wins += 1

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
        "sport": "MLB",
        "innings_basis": 9,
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
        "extra_innings_rate": round(extra_games / iterations, 5),
        "extra_innings_count": summary(extra_innings),
        "run_margin_home_minus_away": summary(margins),
        "total_runs": summary(totals),
        "warning": (
            "Research prototype. Inputs must be calibrated from verified "
            "opponent-adjusted batting, starter and bullpen data with park/weather "
            "context. The aggregate nine-inning model does not yet represent the home "
            "team's possible 8.5-inning batting exposure or regulation "
            "half-inning walk-off timing. Validate pitcher workload, lineup "
            "and bullpen availability, extra-inning rules, and chronological "
            "out-of-sample calibration."
        ),
    }
