"""Sport-specific Monte Carlo prototypes for NBA and tennis.

These are deliberately separate from the Poisson goals model. Inputs are
pre-match estimates supplied by the caller; this module does not fetch or infer
lineups, injuries, player statistics, surface or serve data.
"""
from __future__ import annotations
import argparse, json, math, random
from pathlib import Path

def _prob(x):
    x=float(x)
    if not math.isfinite(x) or not 0 < x < 1:
        raise ValueError("Probability must be strictly between 0 and 1")
    return x

def simulate_nba(home_mean, away_mean, home_sd=12.0, away_sd=12.0,
                 iterations=100000, seed=42):
    vals=(home_mean,away_mean,home_sd,away_sd)
    if any(not math.isfinite(float(x)) for x in vals) or home_mean <= 0 or away_mean <= 0 or home_sd <= 0 or away_sd <= 0:
        raise ValueError("NBA means and standard deviations must be finite and positive")
    if iterations < 1: raise ValueError("iterations must be positive")
    rng=random.Random(seed); hw=aw=0; margins=[]; totals=[]
    for _ in range(iterations):
        h=max(0,round(rng.gauss(home_mean,home_sd)))
        a=max(0,round(rng.gauss(away_mean,away_sd)))
        # A tie at the end of regulation is resolved as a 50/50 OT approximation.
        if h>a: hw+=1
        elif a>h: aw+=1
        elif rng.random()<0.5: hw+=1
        else: aw+=1
        margins.append(h-a); totals.append(h+a)
    def summary(xs):
        xs=sorted(xs); n=len(xs)
        return {"mean":round(sum(xs)/n,3),"p10":xs[int(.10*(n-1))],"median":xs[n//2],"p90":xs[int(.90*(n-1))]}
    return {"sport":"NBA","iterations":iterations,"seed":seed,
      "probabilities":{"home_win":round(hw/iterations,5),"away_win":round(aw/iterations,5)},
      "fair_odds":{"home_win":round(iterations/hw,3) if hw else None,"away_win":round(iterations/aw,3) if aw else None},
      "margin_home_minus_away":summary(margins),"total_points":summary(totals),
      "warning":"Normal score approximation; use possession-level data, pace, opponent-adjusted efficiency, player availability and overtime calibration before betting."}

def game_probability(point_win):
    p=_prob(point_win); q=1-p
    # Probability server wins a standard game, including deuce advantage cycles.
    return p*p*p*(1+3*q+6*q*q) + 20*p**3*q**3/(p**2+q**2)

def _play_game(server_p, rng):
    a=b=0
    while True:
        if rng.random()<server_p: a+=1
        else: b+=1
        if max(a,b)>=4 and abs(a-b)>=2: return a>b

def _play_tiebreak(p1, p2, first_server, rng):
    a=b=0; point=0
    while True:
        # First player serves point 1, then alternating two-point service blocks.
        if point==0: server=first_server
        else:
            block=(point-1)//2
            server=3-first_server if block%2==0 else first_server
        # Inputs are each player's probability of winning a point on their
        # own serve. On player 2's serve, player 1 wins with 1 - p2.
        player1_point_win=p1 if server==1 else 1-p2
        if rng.random()<player1_point_win: a+=1
        else: b+=1
        point+=1
        if max(a,b)>=7 and abs(a-b)>=2: return a>b

def _play_set(p1,p2,first_server,rng):
    """Return (set_winner_is_player1, first_server_of_next_set).

    Service alternates game by game. After a normal set the next set starts
    with the player due to serve next. After a 6-6 tiebreak, the next set
    starts with the player who received the first tiebreak point.
    """
    games=[0,0]; server=first_server
    while True:
        if games[0]==6 and games[1]==6:
            won_by_player1=_play_tiebreak(p1,p2,server,rng)
            return won_by_player1, 3-server
        win=_play_game(p1 if server==1 else p2,rng)
        games[0 if (win and server==1) or (not win and server==2) else 1]+=1
        server=3-server
        if max(games)>=6 and abs(games[0]-games[1])>=2:
            return games[0]>games[1], server

def simulate_tennis(p1_serve_point, p2_serve_point, best_of=3,
                    iterations=50000, seed=42, first_server=None):
    p1=_prob(p1_serve_point); p2=_prob(p2_serve_point)
    if best_of not in (3,5): raise ValueError("best_of must be 3 or 5")
    if iterations<1: raise ValueError("iterations must be positive")
    if first_server not in (None, 1, 2):
        raise ValueError("first_server must be 1, 2, or None")
    rng=random.Random(seed); wins=[0,0]; set_counts={}
    needed=best_of//2+1
    for _ in range(iterations):
        sets=[0,0]
        # If the opening server is unknown, average over the fair pre-match
        # serve choice instead of systematically giving player 1 the first serve.
        first=first_server if first_server is not None else rng.choice((1, 2))
        while max(sets)<needed:
            won, first=_play_set(p1,p2,first,rng)
            sets[0 if won else 1]+=1
        wins[0 if sets[0]>sets[1] else 1]+=1
        key=f"{sets[0]}-{sets[1]}"
        set_counts[key]=set_counts.get(key,0)+1
    return {"sport":"TENNIS","best_of":best_of,"iterations":iterations,"seed":seed,
      "inputs":{"player1_serve_point_win":p1,"player2_serve_point_win":p2,
                "first_server":first_server if first_server is not None else "randomized"},
      "probabilities":{"player1_win":round(wins[0]/iterations,5),"player2_win":round(wins[1]/iterations,5)},
      "fair_odds":{"player1_win":round(iterations/wins[0],3) if wins[0] else None,"player2_win":round(iterations/wins[1],3) if wins[1] else None},
      "set_score_distribution":{k:round(v/iterations,5) for k,v in sorted(set_counts.items())},
      "warning":"Point-level prototype; assumes constant serve-point probabilities and alternating service. Surface, return strength, fatigue, injury and tiebreak format must be modeled from verified inputs."}

def main():
    p=argparse.ArgumentParser(description="NBA or tennis Monte Carlo")
    sub=p.add_subparsers(dest="sport",required=True)
    n=sub.add_parser("nba")
    for name in ("home_mean","away_mean"): n.add_argument("--"+name.replace("_","-"),type=float,required=True)
    n.add_argument("--home-sd",type=float,default=12); n.add_argument("--away-sd",type=float,default=12)
    t=sub.add_parser("tennis")
    t.add_argument("--p1-serve-point",type=float,required=True); t.add_argument("--p2-serve-point",type=float,required=True)
    t.add_argument("--best-of",type=int,choices=(3,5),default=3)
    t.add_argument("--first-server",type=int,choices=(1,2),default=None)
    for s in (n,t):
        s.add_argument("--iterations",type=int,default=50000); s.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    if a.sport=="nba": result=simulate_nba(a.home_mean,a.away_mean,a.home_sd,a.away_sd,a.iterations,a.seed)
    else: result=simulate_tennis(a.p1_serve_point,a.p2_serve_point,a.best_of,a.iterations,a.seed,a.first_server)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
