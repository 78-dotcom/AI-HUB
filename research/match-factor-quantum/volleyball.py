"""Rally-level volleyball match Monte Carlo prototype.

Inputs are pre-match estimates for a team's rally-win probability while serving
and while receiving. No rotations, lineups, player availability or competition
feeds are fetched or inferred by this module.
"""
from __future__ import annotations

import math
import random


def _probability(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value) or not 0 < value < 1:
        raise ValueError(f"{name} must be finite and strictly between 0 and 1")
    return value


def _play_set(team1_serve: float, team1_receive: float, target: int,
              first_server: int, rng: random.Random) -> tuple[int, int]:
    points = [0, 0]
    server = first_server
    while True:
        p_team1 = team1_serve if server == 1 else team1_receive
        team1_wins_rally = rng.random() < p_team1
        winner = 0 if team1_wins_rally else 1
        points[winner] += 1
        server = winner + 1
        if max(points) >= target and abs(points[0] - points[1]) >= 2:
            return points[0], points[1]


def simulate_volleyball(
    team1_serve_rally_win: float,
    team1_receive_rally_win: float,
    best_of: int = 5,
    iterations: int = 30000,
    seed: int = 42,
) -> dict:
    """Simulate rally-scoring sets (25 points, deciding set 15, win by two).

    The first server alternates between teams across sets as a transparent
    neutral approximation. Competition-specific formats must be supplied
    separately before this prototype can be used for a real fixture.
    """
    p_serve = _probability(team1_serve_rally_win, "team1_serve_rally_win")
    p_receive = _probability(team1_receive_rally_win, "team1_receive_rally_win")
    if best_of not in (3, 5):
        raise ValueError("best_of must be 3 or 5")
    if iterations < 1:
        raise ValueError("iterations must be positive")

    rng = random.Random(seed)
    wins = [0, 0]
    set_scores: dict[str, int] = {}
    sets_won = [0, 0]
    required = best_of // 2 + 1
    for _ in range(iterations):
        sets = [0, 0]
        set_index = 0
        while max(sets) < required:
            target = 15 if best_of == 5 and set_index == 4 else 25
            first_server = 1 if set_index % 2 == 0 else 2
            score1, score2 = _play_set(
                p_serve, p_receive, target, first_server, rng
            )
            if score1 > score2:
                sets[0] += 1
            else:
                sets[1] += 1
            set_index += 1
        winner = 0 if sets[0] > sets[1] else 1
        wins[winner] += 1
        sets_won[winner] += 1
        key = f"{sets[0]}-{sets[1]}"
        set_scores[key] = set_scores.get(key, 0) + 1

    return {
        "sport": "VOLLEYBALL",
        "best_of": best_of,
        "iterations": iterations,
        "seed": seed,
        "inputs": {
            "team1_serve_rally_win": p_serve,
            "team1_receive_rally_win": p_receive,
        },
        "probabilities": {
            "team1_win": round(wins[0] / iterations, 5),
            "team2_win": round(wins[1] / iterations, 5),
        },
        "fair_odds": {
            "team1_win": round(iterations / wins[0], 3) if wins[0] else None,
            "team2_win": round(iterations / wins[1], 3) if wins[1] else None,
        },
        "average_sets_won": {
            "team1": round(sets_won[0] / iterations, 3),
            "team2": round(sets_won[1] / iterations, 3),
        },
        "set_score_distribution": {
            key: round(value / iterations, 5)
            for key, value in sorted(set_scores.items())
        },
        "warning": (
            "Rally-level prototype. Validate competition format, serve order, "
            "rotation/lineup availability, side-out and break-point strength, "
            "opponent quality and chronological out-of-sample calibration."
        ),
    }
