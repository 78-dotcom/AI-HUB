"""Match-Factor Quantum research engine.

Classical probability evaluation + QUBO-inspired simulated annealing.
This is NOT a quantum-computer implementation.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class Candidate:
    event_id: str
    event_time: str
    captured_at: str
    sport: str
    market: str
    selection: str
    bookmaker: str
    odds: float
    probability: float
    uncertainty: float = 0.0
    outcome: int | None = None
    closing_odds: float | None = None
    correlation_group: str | None = None

    def validate(self) -> None:
        start = datetime.fromisoformat(self.event_time.replace("Z", "+00:00"))
        captured = datetime.fromisoformat(self.captured_at.replace("Z", "+00:00"))
        if captured >= start:
            raise ValueError(f"{self.event_id}: snapshot must be strictly before event start")
        if not self.event_id or not self.sport or not self.market:
            raise ValueError("event_id, sport and market are required")
        if not math.isfinite(self.odds) or self.odds <= 1:
            raise ValueError("odds must be finite and > 1")
        if not 0 < self.probability < 1:
            raise ValueError("probability must be between 0 and 1")
        if not 0 <= self.uncertainty < 0.5:
            raise ValueError("uncertainty must be in [0, 0.5)")
        if self.outcome not in (None, 0, 1):
            raise ValueError("outcome must be 0, 1 or blank")
        if self.closing_odds is not None and self.closing_odds <= 1:
            raise ValueError("closing_odds must be > 1")

    @property
    def fair_odds(self) -> float:
        return 1.0 / self.probability

    @property
    def ev(self) -> float:
        return self.probability * self.odds - 1.0

    @property
    def conservative_probability(self) -> float:
        return max(0.001, self.probability - self.uncertainty)

    @property
    def conservative_ev(self) -> float:
        return self.conservative_probability * self.odds - 1.0


def load_csv(path: str | Path) -> list[Candidate]:
    rows = []
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            c = Candidate(
                event_id=row["event_id"].strip(),
                event_time=row["event_time"].strip(),
                captured_at=row["captured_at"].strip(),
                sport=row["sport"].strip().upper(),
                market=row["market"].strip(),
                selection=row["selection"].strip(),
                bookmaker=(row.get("bookmaker") or "unknown").strip(),
                odds=float(row["odds"]),
                probability=float(row["probability"]),
                uncertainty=float(row.get("uncertainty") or 0),
                outcome=int(row["outcome"]) if row.get("outcome", "").strip() else None,
                closing_odds=float(row["closing_odds"]) if row.get("closing_odds", "").strip() else None,
                correlation_group=(row.get("correlation_group") or "").strip() or None,
            )
            c.validate()
            rows.append(c)
    return rows


def metrics(rows: list[Candidate]) -> dict:
    settled = [p for p in rows if p.outcome is not None]
    if not settled:
        raise ValueError("No settled outcomes: cannot report accuracy or ROI")
    eps = 1e-12
    brier = sum((p.probability - p.outcome) ** 2 for p in settled) / len(settled)
    logloss = sum(
        -(p.outcome * math.log(max(eps, min(1-eps, p.probability)))
          + (1-p.outcome) * math.log(max(eps, min(1-eps, 1-p.probability))))
        for p in settled
    ) / len(settled)
    profit = sum(p.odds - 1 if p.outcome else -1 for p in settled)
    clv = [
        (p.closing_odds / p.odds) - 1
        for p in settled if p.closing_odds is not None
    ]
    return {
        "settled": len(settled),
        "hit_rate": sum(p.outcome for p in settled) / len(settled),
        "brier_score": brier,
        "log_loss": logloss,
        "flat_stake_roi": profit / len(settled),
        "profit_units": profit,
        "mean_clv": sum(clv) / len(clv) if clv else None,
    }


def quarter_kelly(probability: float, odds: float, per_pick_cap: float = 0.01) -> float:
    b = odds - 1.0
    full = max(0.0, (b * probability - (1.0 - probability)) / b)
    return min(per_pick_cap, 0.25 * full)


def objective(indices: list[int], picks: list[Candidate], overlap_penalty: float = 0.15) -> float:
    # Binary quadratic objective: edge reward minus same-event concentration.
    score = sum(max(-0.2, min(0.2, picks[i].conservative_ev)) for i in indices)
    for pos, i in enumerate(indices):
        gi = picks[i].correlation_group or picks[i].event_id
        for j in indices[pos + 1:]:
            gj = picks[j].correlation_group or picks[j].event_id
            if gi == gj:
                score -= overlap_penalty
    return score


def simulated_annealing(picks: list[Candidate], max_picks: int = 5,
                        steps: int = 20000, seed: int = 7802) -> list[int]:
    """Classical simulated annealing heuristic; not quantum annealing."""
    eligible = [i for i, p in enumerate(picks) if p.conservative_ev > 0]
    if not eligible:
        return []
    rng = random.Random(seed)
    current: list[int] = []
    best: list[int] = []
    best_score = float("-inf")
    for step in range(steps):
        temperature = max(0.001, 0.08 * (1 - step / steps))
        proposal = current.copy()
        idx = rng.choice(eligible)
        if idx in proposal:
            proposal.remove(idx)
        elif len(proposal) < max_picks:
            proposal.append(idx)
        else:
            proposal[rng.randrange(len(proposal))] = idx
        old, new = objective(current, picks), objective(proposal, picks)
        if new > old or rng.random() < math.exp((new - old) / temperature):
            current = proposal
        score = objective(current, picks)
        if score > best_score:
            best, best_score = current.copy(), score
    return sorted(best, key=lambda i: picks[i].conservative_ev, reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Match-Factor Quantum research engine")
    parser.add_argument("csv")
    parser.add_argument("--bankroll", type=float, default=1000)
    parser.add_argument("--portfolio-cap", type=float, default=0.03)
    args = parser.parse_args()
    if args.bankroll <= 0 or not 0 < args.portfolio_cap <= 0.10:
        parser.error("bankroll must be positive and portfolio-cap in (0, 0.10]")
    picks = load_csv(args.csv)
    print("MATCH-FACTOR QUANTUM — EXPERIMENTAL / PAPER ONLY")
    print("No live data is fetched. Probabilities are supplied inputs.")
    print("\nCandidate evaluation:")
    for p in sorted(picks, key=lambda x: x.conservative_ev, reverse=True):
        print(f"{p.sport:8} {p.event_id:22} {p.market:14} {p.selection:12} "
              f"odds={p.odds:.2f} p={p.probability:.1%} fair={p.fair_odds:.2f} "
              f"EV={p.ev:+.1%} conservative_EV={p.conservative_ev:+.1%}")
    chosen = simulated_annealing(picks)
    print("\nQUBO-inspired shortlist (classical simulated annealing):")
    remaining = args.portfolio_cap
    if not chosen:
        print("NO BET — no positive conservative EV candidates")
    for i in chosen:
        p = picks[i]
        fraction = min(quarter_kelly(p.conservative_probability, p.odds), remaining)
        if fraction <= 0:
            continue
        remaining -= fraction
        print(f"{p.sport} | {p.event_id} | {p.market} {p.selection} | "
              f"stake={fraction:.2%} ({args.bankroll*fraction:.2f})")
    settled = [p for p in picks if p.outcome is not None]
    if settled:
        print("\nHistorical evaluation:")
        print(json.dumps(metrics(picks), ensure_ascii=False, indent=2))
    else:
        print("\nHistorical metrics unavailable: no settled outcomes supplied.")


if __name__ == "__main__":
    main()
