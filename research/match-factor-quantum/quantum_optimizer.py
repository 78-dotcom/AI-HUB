"""Quantum-annealing portfolio optimizer for Match-Factor.

The QUBO selects exactly K positive-edge candidates while penalizing
standalone variance and pairwise correlated exposure. Classical exact and
simulated-annealing solvers are included as baselines. D-Wave QPU access is
optional and requires dwave-system plus DWAVE_API_TOKEN and QPU access.
This optimizes a supplied portfolio; it does not predict match outcomes.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import random
import statistics
import time
from pathlib import Path


def build_qubo(candidates: list[dict], max_picks: int,
               risk_aversion: float = 0.25,
               cardinality_penalty: float = 2.0) -> tuple[dict, float]:
    if not candidates:
        raise ValueError("At least one candidate is required")
    if len(candidates) > 60:
        raise ValueError("At most 60 candidates are supported by this QUBO prototype")
    if not 1 <= max_picks <= len(candidates):
        raise ValueError("max_picks must be between 1 and candidate count")
    if not math.isfinite(risk_aversion) or risk_aversion < 0:
        raise ValueError("risk_aversion must be finite and non-negative")
    if not math.isfinite(cardinality_penalty) or cardinality_penalty <= 0:
        raise ValueError("cardinality_penalty must be finite and positive")

    ids = []
    for c in candidates:
        cid = str(c.get("id", ""))
        ev = float(c.get("ev", float("nan")))
        variance = float(c.get("variance", 0.0))
        if not cid or cid in ids:
            raise ValueError("Candidate IDs must be non-empty and unique")
        if not math.isfinite(ev) or ev <= 0:
            raise ValueError("Only candidates with positive conservative EV may enter the optimizer")
        if not math.isfinite(variance) or variance < 0:
            raise ValueError("Candidate variance must be finite and non-negative")
        ids.append(cid)

    correlations = {}
    for c in candidates:
        row = c.get("correlations", {}) or {}
        for other, value in row.items():
            value = float(value)
            if not math.isfinite(value) or not -1 <= value <= 1:
                raise ValueError("Pairwise correlations must be in [-1, 1]")
            correlations[(str(c["id"]), str(other))] = value

    q = {}
    n = len(candidates)
    offset = cardinality_penalty * max_picks * max_picks
    for i, c in enumerate(candidates):
        cid = str(c["id"])
        variance = float(c.get("variance", 0.0))
        q[(cid, cid)] = -float(c["ev"]) + risk_aversion * variance + cardinality_penalty * (1 - 2 * max_picks)
        for j in range(i + 1, n):
            other = str(candidates[j]["id"])
            rho = correlations.get((cid, other), correlations.get((other, cid), 0.0))
            cov = rho * math.sqrt(variance * float(candidates[j].get("variance", 0.0)))
            q[(cid, other)] = 2 * risk_aversion * cov + 2 * cardinality_penalty
    return q, offset


def qubo_energy(sample: dict, qubo: dict, offset: float = 0.0) -> float:
    return offset + sum(float(value) * int(sample.get(i, 0)) * int(sample.get(j, 0))
                        for (i, j), value in qubo.items())


def exact_solve(qubo: dict, offset: float, candidate_ids: list[str],
                max_picks: int) -> dict:
    if len(candidate_ids) > 24:
        raise ValueError("Exact enumeration is limited to 24 candidates")
    best = None
    for selected in itertools.combinations(candidate_ids, max_picks):
        sample = {cid: int(cid in selected) for cid in candidate_ids}
        energy = qubo_energy(sample, qubo, offset)
        if best is None or energy < best["energy"]:
            best = {"selected": list(selected), "energy": energy}
    return {"backend": "classical_exact", **best, "optimality": "global optimum by enumeration"}


def simulated_annealing(qubo: dict, offset: float, candidate_ids: list[str],
                        max_picks: int, reads: int = 100, sweeps: int = 2000,
                        seed: int = 42) -> dict:
    if reads < 1 or sweeps < 1:
        raise ValueError("reads and sweeps must be positive")
    rng = random.Random(seed)
    best = None
    n = len(candidate_ids)
    for _ in range(reads):
        selected = set(rng.sample(candidate_ids, max_picks))
        current = {cid: int(cid in selected) for cid in candidate_ids}
        energy = qubo_energy(current, qubo, offset)
        for step in range(sweeps):
            if max_picks == n:
                break
            out_id = rng.choice(tuple(selected))
            in_pool = [cid for cid in candidate_ids if cid not in selected]
            in_id = rng.choice(in_pool)
            proposal = dict(current)
            proposal[out_id] = 0
            proposal[in_id] = 1
            new_energy = qubo_energy(proposal, qubo, offset)
            fraction = step / max(1, sweeps - 1)
            temperature = max(1e-5, 2.0 * (1.0 - fraction))
            delta = new_energy - energy
            if delta <= 0 or rng.random() < math.exp(-delta / temperature):
                current, energy = proposal, new_energy
                selected.remove(out_id)
                selected.add(in_id)
        if best is None or energy < best["energy"]:
            best = {"selected": sorted(selected), "energy": energy}
    return {"backend": "classical_simulated_annealing", **best,
            "reads": reads, "sweeps": sweeps, "seed": seed,
            "optimality": "heuristic; not guaranteed globally optimal"}


def dwave_qpu_solve(qubo: dict, candidate_ids: list[str], max_picks: int,
                    num_reads: int = 100, token: str | None = None,
                    solver: str | None = None) -> dict:
    try:
        from dwave.system import DWaveSampler, EmbeddingComposite
    except ImportError as exc:
        raise RuntimeError("Install requirements-quantum.txt to enable the D-Wave QPU backend") from exc
    token = token or os.getenv("DWAVE_API_TOKEN")
    if not token:
        raise RuntimeError("DWAVE_API_TOKEN is required; no quantum hardware call was made")
    sampler_args = {"token": token}
    if solver:
        sampler_args["solver"] = solver
    started = time.perf_counter()
    with DWaveSampler(**sampler_args) as qpu_sampler:
        sampler = EmbeddingComposite(qpu_sampler)
        sampleset = sampler.sample_qubo(
            qubo, num_reads=num_reads,
            label="AI-HUB Match-Factor portfolio QUBO"
        )
        # Resolve the asynchronous result before closing the QPU client.
        sampleset.resolve()
        elapsed = time.perf_counter() - started
        feasible = sampleset.filter(
            lambda row: sum(int(v) for v in row.sample.values()) == max_picks
        )
        if len(feasible) == 0:
            raise RuntimeError(
                "D-Wave returned no feasible sample with the required portfolio size"
            )
        best = feasible.first
        selected = sorted(
            cid for cid in candidate_ids if int(best.sample.get(cid, 0)) == 1
        )
        timing = sampleset.info.get("timing", {})
        return {
            "backend": "dwave_qpu", "selected": selected, "feasible": True,
            "energy": float(best.energy), "num_reads": num_reads,
            "feasible_samples": len(feasible),
            "solver_id": getattr(qpu_sampler.solver, "id", None),
            "problem_id": sampleset.info.get("problem_id"),
            "elapsed_seconds": round(elapsed, 3),
            "qpu_access_time": timing.get("qpu_access_time"),
            "optimality": "quantum annealer sample; not guaranteed globally optimal",
            "provider_timing": timing,
        }


def optimize_portfolio(candidates: list[dict], max_picks: int,
                       risk_aversion: float = 0.25,
                       cardinality_penalty: float = 2.0,
                       include_exact: bool = True,
                       anneal_reads: int = 100,
                       anneal_sweeps: int = 2000,
                       seed: int = 42,
                       include_dwave: bool = False,
                       qpu_reads: int = 100) -> dict:
    qubo, offset = build_qubo(candidates, max_picks, risk_aversion, cardinality_penalty)
    ids = [str(c["id"]) for c in candidates]
    results = []
    if include_exact:
        results.append(exact_solve(qubo, offset, ids, max_picks))
    results.append(simulated_annealing(qubo, offset, ids, max_picks,
                                       anneal_reads, anneal_sweeps, seed))
    if include_dwave:
        results.append(dwave_qpu_solve(qubo, ids, max_picks, qpu_reads))
    energy_by_backend = {r["backend"]: r["energy"] for r in results}
    return {"problem": "risk_adjusted_bet_portfolio_selection",
            "candidate_count": len(candidates), "max_picks": max_picks,
            "risk_aversion": risk_aversion, "qubo_offset": offset,
            "results": results,
            "comparison": {
                "exact_vs_annealing_energy_gap":
                    round(energy_by_backend["classical_simulated_annealing"] - energy_by_backend["classical_exact"], 10)
                    if include_exact else None,
                "exact_vs_dwave_energy_gap":
                    round(energy_by_backend["dwave_qpu"] - energy_by_backend["classical_exact"], 10)
                    if include_exact and include_dwave else None,
                "annealing_vs_dwave_energy_gap":
                    round(energy_by_backend["dwave_qpu"] - energy_by_backend["classical_simulated_annealing"], 10)
                    if include_dwave else None
            },
            "warning": "QUBO optimizes supplied EV/risk/correlation inputs only. It does not improve or validate the underlying match probabilities."}


def benchmark_solvers(candidates: list[dict], max_picks: int,
                      repeats: int = 10, risk_aversion: float = 0.25,
                      anneal_reads: int = 100, anneal_sweeps: int = 2000,
                      seed: int = 42, include_dwave: bool = False,
                      qpu_reads: int = 100) -> dict:
    """Repeat identical QUBO trials and report quality, feasibility and runtime.

    Exact enumeration is run once as the small-instance optimum. Classical
    annealing is repeated with deterministic, distinct seeds. QPU submissions
    are never made unless include_dwave=True; each requested repeat is a
    separate hardware submission and may incur provider charges.
    """
    if repeats < 1:
        raise ValueError("repeats must be positive")
    qubo, offset = build_qubo(candidates, max_picks, risk_aversion)
    ids = [str(c["id"]) for c in candidates]
    exact_started = time.perf_counter()
    exact = exact_solve(qubo, offset, ids, max_picks)
    exact_wall = time.perf_counter() - exact_started

    trials = {"classical_simulated_annealing": []}
    for index in range(repeats):
        started = time.perf_counter()
        result = simulated_annealing(
            qubo, offset, ids, max_picks,
            reads=anneal_reads, sweeps=anneal_sweeps, seed=seed + index
        )
        result["wall_clock_seconds"] = round(time.perf_counter() - started, 6)
        trials["classical_simulated_annealing"].append(result)

    if include_dwave:
        trials["dwave_qpu"] = []
        for _ in range(repeats):
            started = time.perf_counter()
            result = dwave_qpu_solve(qubo, ids, max_picks, num_reads=qpu_reads)
            result["wall_clock_seconds"] = round(time.perf_counter() - started, 6)
            trials["dwave_qpu"].append(result)

    summary = {}
    for backend, rows in trials.items():
        energies = [float(row["energy"]) for row in rows]
        wall_times = [float(row["wall_clock_seconds"]) for row in rows]
        frequencies = {}
        for row in rows:
            key = tuple(row["selected"])
            frequencies[key] = frequencies.get(key, 0) + 1
        summary[backend] = {
            "runs": len(rows),
            "feasible_runs": sum(len(row["selected"]) == max_picks for row in rows),
            "best_energy": min(energies),
            "median_energy": statistics.median(energies),
            "mean_energy": statistics.fmean(energies),
            "worst_energy": max(energies),
            "median_wall_clock_seconds": round(statistics.median(wall_times), 6),
            "mean_wall_clock_seconds": round(statistics.fmean(wall_times), 6),
            "best_energy_gap_to_exact": round(min(energies) - exact["energy"], 10),
            "most_frequent_selection": [
                {"selected": list(selection), "count": count}
                for selection, count in sorted(frequencies.items(),
                    key=lambda item: (-item[1], item[0]))[:5]
            ],
        }
    return {
        "benchmark": "repeated_identical_qubo_solver_comparison",
        "candidate_count": len(candidates),
        "max_picks": max_picks,
        "repeats": repeats,
        "exact": {**exact, "wall_clock_seconds": round(exact_wall, 6)},
        "summary": summary,
        "trials": trials,
        "warning": (
            "Wall-clock timings are environment- and queue-dependent. "
            "Compare QPU provider timing and total cost separately; repeated "
            "hardware runs may incur charges. This optimizes supplied portfolio "
            "inputs and does not validate match probabilities."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="Compare classical and quantum-annealing portfolio optimizers")
    parser.add_argument("--input", required=True, help="JSON with candidates and max_picks")
    parser.add_argument("--backend", choices=("compare", "dwave-qpu"), default="compare")
    parser.add_argument("--reads", type=int, default=100)
    parser.add_argument("--sweeps", type=int, default=2000)
    parser.add_argument("--benchmark-repeats", type=int, default=10,
                        help="Number of independent solver trials in benchmark mode")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--risk-aversion", type=float, default=0.25)
    parser.add_argument("--include-dwave", action="store_true",
                        help="Explicitly submit QPU jobs; requires DWAVE_API_TOKEN and may incur charges")
    parser.add_argument("--benchmark", action="store_true",
                        help="Repeat solvers on the same QUBO and report energy, feasibility and timing")
    parser.add_argument("--skip-exact", action="store_true",
                        help="Skip exact enumeration for instances larger than 24 candidates")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    candidates = payload["candidates"]
    k = int(payload["max_picks"])
    if args.benchmark:
        if args.backend != "compare":
            parser.error("--benchmark requires --backend compare")
        if args.skip_exact:
            parser.error("benchmark mode requires exact enumeration as the reference")
        result = benchmark_solvers(
            candidates, k, repeats=args.benchmark_repeats,
            risk_aversion=args.risk_aversion, anneal_reads=args.reads,
            anneal_sweeps=args.sweeps, seed=args.seed,
            include_dwave=args.include_dwave, qpu_reads=args.reads
        )
    elif args.backend == "compare":
        result = optimize_portfolio(candidates, k, args.risk_aversion,
                                    include_exact=not args.skip_exact,
                                    anneal_reads=args.reads, anneal_sweeps=args.sweeps,
                                    seed=args.seed, include_dwave=args.include_dwave,
                                    qpu_reads=args.reads)
    else:
        qubo, offset = build_qubo(candidates, k, args.risk_aversion)
        ids = [str(c["id"]) for c in candidates]
        result = {"problem": "risk_adjusted_bet_portfolio_selection",
                  "qubo_offset": offset,
                  "result": dwave_qpu_solve(qubo, ids, k, args.reads)}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
