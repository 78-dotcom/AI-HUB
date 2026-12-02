"""Transparent single-bet value and conservative stake calculations.

This module ranks supplied, already-verified candidate probabilities and prices.
It never fetches odds, invents probabilities, recommends parlays or guarantees
profit. Default stake cap follows a flat 1% bankroll policy.
"""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path

def evaluate_candidate(probability: float, decimal_odds: float,
                       bankroll: float, stake_cap_fraction: float = 0.01,
                       probability_buffer: float = 0.0) -> dict:
    p=float(probability); odds=float(decimal_odds); cash=float(bankroll)
    cap=float(stake_cap_fraction); buffer=float(probability_buffer)
    if not math.isfinite(p) or not 0 < p < 1:
        raise ValueError("Probability must be strictly between 0 and 1")
    if not math.isfinite(odds) or odds <= 1:
        raise ValueError("Decimal odds must be greater than 1")
    if not math.isfinite(cash) or cash <= 0:
        raise ValueError("Bankroll must be positive and finite")
    if not math.isfinite(cap) or not 0 < cap <= 0.05:
        raise ValueError("Stake cap must be in (0, 0.05]")
    if not math.isfinite(buffer) or not 0 <= buffer < p:
        raise ValueError("Probability buffer must be non-negative and below probability")
    fair=1.0/p
    ev=p*odds-1.0
    kelly=max(0.0,(p*odds-1.0)/(odds-1.0))
    conservative_p=p-buffer
    conservative_ev=conservative_p*odds-1.0
    # Fixed cap only when conservative EV remains positive; no chasing or scaling.
    stake_fraction=cap if conservative_ev>0 else 0.0
    return {"probability":round(p,6),"conservative_probability":round(conservative_p,6),
      "decimal_odds":round(odds,4),"fair_odds":round(fair,4),
      "ev":round(ev,6),"conservative_ev":round(conservative_ev,6),
      "kelly_fraction_unclipped":round(kelly,6),
      "recommended_stake_fraction":round(stake_fraction,6),
      "recommended_stake":round(cash*stake_fraction,2),
      "decision":"VALUE_CANDIDATE" if stake_fraction>0 else "PASS",
      "warning":"Model probability and price must be timestamped and independently validated; EV is an estimate, not a guarantee."}

def rank_candidates(rows: list[dict], bankroll: float, stake_cap_fraction: float=0.01,
                    probability_buffer: float=0.0) -> list[dict]:
    results=[]
    for row in rows:
        result=evaluate_candidate(row["probability"],row["odds"],bankroll,
                                  stake_cap_fraction,probability_buffer)
        results.append({**row,**result})
    return sorted(results,key=lambda x:(x["conservative_ev"],x["ev"]),reverse=True)

def main():
    p=argparse.ArgumentParser(description="Rank verified single-bet candidates by conservative EV")
    p.add_argument("--csv",required=True,help="CSV columns: event_id,market,probability,odds")
    p.add_argument("--bankroll",type=float,required=True)
    p.add_argument("--stake-cap",type=float,default=.01)
    p.add_argument("--probability-buffer",type=float,default=0.0)
    a=p.parse_args()
    with open(a.csv,newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    print(json.dumps(rank_candidates(rows,a.bankroll,a.stake_cap,a.probability_buffer),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
