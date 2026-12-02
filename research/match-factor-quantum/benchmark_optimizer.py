"""Bounded exact-vs-annealing benchmark on deterministic synthetic portfolios."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from quantum_optimizer import benchmark_solvers


def make_candidates(count: int) -> list[dict]:
    rows = []
    for index in range(count):
        variance = 0.01 + (index % 7) * 0.004
        correlations = {}
        for other in range(index + 1, count):
            rho = ((index + 1) * 17 + (other + 1) * 13) % 9
            correlations[f"candidate-{other:02d}"] = (rho - 4) / 5
        rows.append({
            "id": f"candidate-{index:02d}",
            "ev": 0.04 + ((index * 19) % 13) * 0.006,
            "variance": variance,
            "correlations": correlations,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", default="4,8,12,16,18")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--reads", type=int, default=12)
    parser.add_argument("--sweeps", type=int, default=80)
    args = parser.parse_args()
    if args.repeats < 1 or args.reads < 1 or args.sweeps < 1:
        raise ValueError("repeats, reads and sweeps must be positive")

    report = []
    for count in (int(value) for value in args.sizes.split(",")):
        if not 2 <= count <= 24:
            raise ValueError("Benchmark sizes must be between 2 and 24")
        candidates = make_candidates(count)
        picks = max(1, count // 3)
        started = time.perf_counter()
        result = benchmark_solvers(
            candidates, picks, repeats=args.repeats,
            anneal_reads=args.reads, anneal_sweeps=args.sweeps,
            seed=7802 + count,
        )
        summary = result["summary"]["classical_simulated_annealing"]
        report.append({
            "candidates": count,
            "max_picks": picks,
            "exact_seconds": result["exact"]["wall_clock_seconds"],
            "anneal_median_seconds": summary["median_wall_clock_seconds"],
            "anneal_best_gap": summary["best_energy_gap_to_exact"],
            "anneal_feasible_runs": summary["feasible_runs"],
            "anneal_runs": args.repeats,
            "total_seconds": round(time.perf_counter() - started, 6),
        })
    print(json.dumps({
        "benchmark": "synthetic_portfolio_exact_vs_annealing",
        "qpu_calls": 0,
        "settings": {"repeats": args.repeats, "reads": args.reads, "sweeps": args.sweeps},
        "results": report,
        "warning": "Synthetic inputs measure solver behavior only; they are not betting predictions.",
    }, indent=2))


if __name__ == "__main__":
    main()
