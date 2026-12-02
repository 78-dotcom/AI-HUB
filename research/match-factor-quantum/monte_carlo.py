"""Monte Carlo score simulation for low-scoring team sports.

Research prototype for football, NHL and KHL only. Requires pre-match
team features; does not fetch or invent missing data. NBA and tennis need
separate sport-specific distributions and are intentionally rejected.
"""
from __future__ import annotations
import argparse, json, math, random
from pathlib import Path

SUPPORTED = {"FOOTBALL", "NHL", "KHL"}

def poisson_sample(lam: float, rng: random.Random) -> int:
    if not math.isfinite(lam) or lam <= 0:
        raise ValueError("Poisson rate must be finite and positive")
    # Knuth algorithm is suitable for the modest scoring rates used here.
    limit = math.exp(-lam)
    product = 1.0
    k = 0
    while product > limit:
        k += 1
        product *= rng.random()
    return k - 1

def estimate_rates(home_features: dict, away_features: dict, baseline_total: float,
                   home_advantage: float = 1.06, prior_games: float = 5.0) -> tuple[float,float]:
    if baseline_total <= 0 or home_advantage <= 0 or prior_games < 0:
        raise ValueError("Invalid baseline, home advantage or prior strength")
    h_n, a_n = home_features.get("sample_size",0), away_features.get("sample_size",0)
    if h_n < 1 or a_n < 1:
        raise ValueError("Insufficient historical sample: both teams need at least one completed match")
    baseline = baseline_total / 2.0
    # Shrink team rates toward sport-wide baseline to reduce small-sample overreaction.
    h_attack_raw = home_features["goals_for_per_game"] / baseline
    h_def_raw = home_features["goals_against_per_game"] / baseline
    a_attack_raw = away_features["goals_for_per_game"] / baseline
    a_def_raw = away_features["goals_against_per_game"] / baseline
    h_weight = h_n / (h_n + prior_games)
    a_weight = a_n / (a_n + prior_games)
    h_attack = 1 + h_weight * (h_attack_raw - 1)
    h_def = 1 + h_weight * (h_def_raw - 1)
    a_attack = 1 + a_weight * (a_attack_raw - 1)
    a_def = 1 + a_weight * (a_def_raw - 1)
    home_rate = baseline * h_attack * a_def * home_advantage
    away_rate = baseline * a_attack * h_def / home_advantage
    return max(0.05, home_rate), max(0.05, away_rate)

def simulate(home_rate: float, away_rate: float, iterations: int = 100_000, seed: int = 42) -> dict:
    if iterations < 1: raise ValueError("iterations must be positive")
    rng = random.Random(seed)
    home_wins = draws = away_wins = 0
    totals = {}
    for _ in range(iterations):
        h, a = poisson_sample(home_rate,rng), poisson_sample(away_rate,rng)
        if h > a: home_wins += 1
        elif h == a: draws += 1
        else: away_wins += 1
        total = h + a
        totals[total] = totals.get(total,0) + 1
    p_home, p_draw, p_away = home_wins/iterations, draws/iterations, away_wins/iterations
    def fair(p): return round(1/p,3) if p > 0 else None
    return {"iterations":iterations,"seed":seed,
      "probabilities":{"home_win":round(p_home,5),"draw":round(p_draw,5),"away_win":round(p_away,5)},
      "fair_odds":{"home_win":fair(p_home),"draw":fair(p_draw),"away_win":fair(p_away)},
      "total_distribution":{str(k):round(v/iterations,5) for k,v in sorted(totals.items())},
      "warning":"Simulation uncertainty is not model uncertainty; rates and calibration require out-of-sample validation."}

def main():
    p=argparse.ArgumentParser(description="Monte Carlo score simulation for football/NHL/KHL")
    p.add_argument("--features",required=True,help="JSON from features.py")
    p.add_argument("--sport",required=True,choices=sorted(SUPPORTED))
    p.add_argument("--baseline-total",type=float,required=True,help="League average combined score per game")
    p.add_argument("--iterations",type=int,default=100000); p.add_argument("--seed",type=int,default=42)
    a=p.parse_args(); data=json.loads(Path(a.features).read_text(encoding="utf-8"))
    teams=data["teams"]; names=list(teams)
    home,away=teams[names[0]],teams[names[1]]
    hr,ar=estimate_rates(home,away,a.baseline_total)
    result=simulate(hr,ar,a.iterations,a.seed)
    result.update({"sport":a.sport,"home_rate":round(hr,4),"away_rate":round(ar,4),"event_id":data["event_id"]})
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()