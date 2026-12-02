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


def effective_cardinality_penalty(candidates: list[dict],
                                  risk_aversion: float = 0.25,
                                  requested_penalty: float = 2.0) -> float:
    """Choose a penalty larger than the full possible base-objective range.

    This makes every global QUBO minimizer satisfy the exact-K constraint,
    rather than relying on an arbitrary fixed penalty that might be too small
    for unusually large EV/variance/covariance inputs.
    """
    base_range_bound = sum(
        abs(-float(c["ev"]) + risk_aversion * float(c.get("variance", 0.0)))
        for c in candidates
    )
    for i, current in enumerate(candidates):
        for other in candidates[i + 1:]:
            rho = (current.get("correlations", {}) or {}).get(
                str(other["id"]),
                (other.get("correlations", {}) or {}).get(str(current["id"]), 0.0)
            )
            covariance = float(rho) * math.sqrt(
                float(current.get("variance", 0.0)) *
                float(other.get("variance", 0.0))
            )
            base_range_bound += abs(2.0 * risk_aversion * covariance)
    return max(float(requested_penalty), base_range_bound + 1.0)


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
            other = str(other)
            value = float(value)
            if other not in ids or other == str(c["id"]):
                raise ValueError("Correlation references must name a different candidate in this portfolio")
            if not math.isfinite(value) or not -1 <= value <= 1:
                raise ValueError("Pairwise correlations must be in [-1, 1]")
            reverse = correlations.get((other, str(c["id"])))
            if reverse is not None and not math.isclose(reverse, value, rel_tol=1e-9, abs_tol=1e-9):
                raise ValueError("Conflicting reverse pairwise correlations were supplied")
            correlations[(str(c["id"]), other)] = value

    q = {}
    n = len(candidates)
    penalty = effective_cardinality_penalty(
        candidates, risk_aversion, cardinality_penalty
    )
    offset = penalty * max_picks * max_picks
    for i, c in enumerate(candidates):
        cid = str(c["id"])
        variance = float(c.get("variance", 0.0))
        q[(cid, cid)] = -float(c["ev"]) + risk_aversion * variance + penalty * (1 - 2 * max_picks)
        for j in range(i + 1, n):
            other = str(candidates[j]["id"])
            rho = correlations.get((cid, other), correlations.get((other, cid), 0.0))
            cov = rho * math.sqrt(variance * float(candidates[j].get("variance", 0.0)))
            q[(cid, other)] = 2 * risk_aversion * cov + 2 * penalty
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
            "feasible_sample_rate": round(len(feasible) / num_reads, 6),
            "solver_id": getattr(qpu_sampler.solver, "id", None),
            "problem_id": sampleset.info.get("problem_id"),
            "elapsed_seconds": round(elapsed, 3),
            "qpu_access_time": timing.get("qpu_access_time"),
            "optimality": "quantum annealer sample; not guaranteed globally optimal",
            "provider_timing": timing,
        }


def qubo_to_ising(qubo: dict, offset: float = 0.0) -> dict:
    """Convert x^T Q x (binary variables) to H = c + sum h_i Z_i + sum J_ij Z_i Z_j."""
    linear = {}
    quadratic = {}
    constant = float(offset)
    for (i, j), raw in qubo.items():
        value = float(raw)
        if i == j:
            constant += value / 2.0
            linear[i] = linear.get(i, 0.0) - value / 2.0
        else:
            constant += value / 4.0
            linear[i] = linear.get(i, 0.0) - value / 4.0
            linear[j] = linear.get(j, 0.0) - value / 4.0
            key = tuple(sorted((i, j)))
            quadratic[key] = quadratic.get(key, 0.0) + value / 4.0
    return {"constant": constant, "linear": linear, "quadratic": quadratic}


def qaoa_statevector_solve(qubo: dict, offset: float,
                            candidate_ids: list[str], max_picks: int,
                            shots: int = 1024, reps: int = 1,
                            maxiter: int = 20, seed: int = 42) -> dict:
    """Execute the same QAOA circuit on Qiskit's local statevector simulator.

    This is a classical simulation of a quantum circuit, not quantum hardware.
    It is useful for validating circuit construction and establishing a
    simulator baseline before any chargeable QPU submission.
    """
    try:
        import numpy as np
        from scipy.optimize import minimize
        from qiskit.circuit.library import QAOAAnsatz
        from qiskit.primitives import StatevectorSampler
        from qiskit.quantum_info import SparsePauliOp
    except ImportError as exc:
        raise RuntimeError(
            "Install requirements-qaoa-sim.txt to enable local QAOA simulation"
        ) from exc
    if len(candidate_ids) > 24:
        raise ValueError("Statevector QAOA is limited to 24 candidate qubits")
    if shots < 1 or reps < 1 or maxiter < 1:
        raise ValueError("shots, reps and maxiter must be positive")

    ising = qubo_to_ising(qubo, offset)
    n = len(candidate_ids)
    terms = []
    for cid, coefficient in ising["linear"].items():
        label = ["I"] * n
        label[n - 1 - candidate_ids.index(cid)] = "Z"
        terms.append(("".join(label), coefficient))
    for (left, right), coefficient in ising["quadratic"].items():
        label = ["I"] * n
        label[n - 1 - candidate_ids.index(left)] = "Z"
        label[n - 1 - candidate_ids.index(right)] = "Z"
        terms.append(("".join(label), coefficient))
    if not terms:
        raise ValueError("QUBO has no non-constant terms")
    circuit = QAOAAnsatz(cost_operator=SparsePauliOp.from_list(terms), reps=reps)
    circuit.measure_all()
    parameters = list(circuit.parameters)
    sampler = StatevectorSampler(
        default_shots=shots, seed=np.random.default_rng(seed)
    )
    rng = np.random.default_rng(seed)
    initial = rng.uniform(-np.pi, np.pi, len(parameters))

    def objective(values):
        result = sampler.run(
            [(circuit, np.asarray(values))], shots=shots
        ).result()[0]
        bitstrings = result.data.meas.get_bitstrings()
        if not bitstrings:
            raise RuntimeError("StatevectorSampler returned no bitstrings")
        energies = []
        for bitstring in bitstrings:
            sample = {cid: int(bit) for cid, bit in
                      zip(candidate_ids, bitstring[::-1])}
            energies.append(qubo_energy(sample, qubo, offset))
        return float(np.mean(energies))

    started = time.perf_counter()
    optimized = minimize(objective, initial, method="COBYLA",
                         options={"maxiter": maxiter, "rhobeg": 0.5})
    final = sampler.run(
        [(circuit, np.asarray(optimized.x))], shots=shots
    ).result()[0]
    feasible = []
    for bitstring in final.data.meas.get_bitstrings():
        sample = {cid: int(bit) for cid, bit in
                  zip(candidate_ids, bitstring[::-1])}
        if sum(sample.values()) == max_picks:
            feasible.append((qubo_energy(sample, qubo, offset), sample))
    elapsed = time.perf_counter() - started
    if not feasible:
        raise RuntimeError(
            "Statevector QAOA returned no feasible sample of the required size"
        )
    energy, best_sample = min(feasible, key=lambda row: row[0])
    selected = sorted(cid for cid in candidate_ids if best_sample[cid])
    return {
        "backend": "qaoa_statevector_simulator", "selected": selected,
        "feasible": True, "energy": float(energy), "shots": shots,
        "reps": reps, "maxiter": maxiter,
        "optimizer_success": bool(optimized.success),
        "feasible_samples": len(feasible),
        "feasible_sample_rate": round(len(feasible) / shots, 6),
        "elapsed_seconds": round(elapsed, 3),
        "optimality": "statevector-simulated QAOA sample; not guaranteed globally optimal",
        "hardware": False,
    }


def ibm_qaoa_solve(qubo: dict, offset: float, candidate_ids: list[str],
                   max_picks: int, shots: int = 1024, reps: int = 1,
                   maxiter: int = 20, seed: int = 42,
                   token: str | None = None,
                   backend_name: str | None = None) -> dict:
    """Run gate-model QAOA with IBM Quantum Runtime Sampler V2.

    Each COBYLA objective evaluation submits a hardware job. This is deliberately
    opt-in, can be slow/chargeable, and is intended for small QUBOs only.
    """
    try:
        import numpy as np
        from scipy.optimize import minimize
        from qiskit.circuit.library import QAOAAnsatz
        from qiskit.quantum_info import SparsePauliOp
        from qiskit.transpiler import generate_preset_pass_manager
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
    except ImportError as exc:
        raise RuntimeError(
            "Install requirements-ibm-quantum.txt to enable IBM QAOA"
        ) from exc
    if len(candidate_ids) > 20:
        raise ValueError("IBM QAOA prototype is limited to 20 candidate qubits")
    if shots < 1 or reps < 1 or maxiter < 1:
        raise ValueError("shots, reps and maxiter must be positive")

    token = token or os.getenv("IBM_QUANTUM_TOKEN")
    instance = os.getenv("IBM_QUANTUM_INSTANCE")
    service = (QiskitRuntimeService(token=token, instance=instance)
               if token else QiskitRuntimeService())
    backend = (service.backend(backend_name) if backend_name else
               service.least_busy(operational=True, simulator=False,
                                  min_num_qubits=len(candidate_ids)))
    ising = qubo_to_ising(qubo, offset)
    n = len(candidate_ids)
    terms = []
    for cid, coefficient in ising["linear"].items():
        label = ["I"] * n
        label[n - 1 - candidate_ids.index(cid)] = "Z"
        terms.append(("".join(label), coefficient))
    for (left, right), coefficient in ising["quadratic"].items():
        label = ["I"] * n
        label[n - 1 - candidate_ids.index(left)] = "Z"
        label[n - 1 - candidate_ids.index(right)] = "Z"
        terms.append(("".join(label), coefficient))
    if not terms:
        raise ValueError("QUBO has no non-constant terms")
    cost_operator = SparsePauliOp.from_list(terms)
    circuit = QAOAAnsatz(cost_operator=cost_operator, reps=reps)
    circuit.measure_all()
    pass_manager = generate_preset_pass_manager(optimization_level=2,
                                                 backend=backend)
    isa_circuit = pass_manager.run(circuit)
    parameters = list(isa_circuit.parameters)
    sampler = SamplerV2(mode=backend)
    rng = np.random.default_rng(seed)
    initial = rng.uniform(-np.pi, np.pi, len(parameters))
    job_ids = []

    def objective(values):
        job = sampler.run([(isa_circuit, np.asarray(values))], shots=shots)
        job_ids.append(job.job_id())
        pub = job.result()[0]
        bitstrings = pub.data.meas.get_bitstrings()
        if not bitstrings:
            raise RuntimeError("IBM Sampler returned no measurement bitstrings")
        energies = []
        for bitstring in bitstrings:
            sample = {cid: int(bit) for cid, bit in
                      zip(candidate_ids, bitstring[::-1])}
            energies.append(qubo_energy(sample, qubo, offset))
        return float(np.mean(energies))

    started = time.perf_counter()
    optimized = minimize(objective, initial, method="COBYLA",
                         options={"maxiter": maxiter, "rhobeg": 0.5})
    final_job = sampler.run(
        [(isa_circuit, np.asarray(optimized.x))], shots=shots
    )
    job_ids.append(final_job.job_id())
    final_pub = final_job.result()[0]
    bitstrings = final_pub.data.meas.get_bitstrings()
    feasible = []
    for bitstring in bitstrings:
        sample = {cid: int(bit) for cid, bit in
                  zip(candidate_ids, bitstring[::-1])}
        if sum(sample.values()) == max_picks:
            feasible.append((qubo_energy(sample, qubo, offset), sample))
    elapsed = time.perf_counter() - started
    if not feasible:
        raise RuntimeError(
            "IBM QAOA returned no feasible sample with the required portfolio size"
        )
    energy, best_sample = min(feasible, key=lambda row: row[0])
    selected = sorted(cid for cid in candidate_ids if best_sample[cid])
    return {
        "backend": "ibm_qaoa", "selected": selected, "feasible": True,
        "energy": float(energy), "shots": shots, "reps": reps,
        "maxiter": maxiter, "optimizer_success": bool(optimized.success),
        "optimizer_message": str(optimized.message),
        "feasible_samples": len(feasible),
        "feasible_sample_rate": round(len(feasible) / shots, 6),
        "job_ids": job_ids,
        "backend_name": getattr(backend, "name", str(backend)),
        "elapsed_seconds": round(elapsed, 3),
        "optimality": "QAOA sample; not guaranteed globally optimal",
    }


def optimize_portfolio(candidates: list[dict], max_picks: int,
                       risk_aversion: float = 0.25,
                       cardinality_penalty: float = 2.0,
                       include_exact: bool = True,
                       anneal_reads: int = 100,
                       anneal_sweeps: int = 2000,
                       seed: int = 42,
                       include_dwave: bool = False,
                       qpu_reads: int = 100,
                       include_ibm_qaoa: bool = False,
                       qaoa_shots: int = 1024,
                       qaoa_reps: int = 1,
                       qaoa_maxiter: int = 20,
                       include_qaoa_simulator: bool = False) -> dict:
    qubo, offset = build_qubo(candidates, max_picks, risk_aversion, cardinality_penalty)
    ids = [str(c["id"]) for c in candidates]
    results = []
    if include_exact:
        results.append(exact_solve(qubo, offset, ids, max_picks))
    results.append(simulated_annealing(qubo, offset, ids, max_picks,
                                       anneal_reads, anneal_sweeps, seed))
    if include_dwave:
        results.append(dwave_qpu_solve(qubo, ids, max_picks, qpu_reads))
    if include_ibm_qaoa:
        results.append(ibm_qaoa_solve(
            qubo, offset, ids, max_picks, shots=qaoa_shots,
            reps=qaoa_reps, maxiter=qaoa_maxiter
        ))
    if include_qaoa_simulator:
        results.append(qaoa_statevector_solve(
            qubo, offset, ids, max_picks, shots=qaoa_shots,
            reps=qaoa_reps, maxiter=qaoa_maxiter, seed=seed
        ))
    energy_by_backend = {r["backend"]: r["energy"] for r in results}
    return {"problem": "risk_adjusted_bet_portfolio_selection",
            "candidate_count": len(candidates), "max_picks": max_picks,
            "risk_aversion": risk_aversion,
            "cardinality_penalty_used": effective_cardinality_penalty(
                candidates, risk_aversion, cardinality_penalty
            ),
            "qubo_offset": offset,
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
                    if include_dwave else None,
                "exact_vs_ibm_qaoa_energy_gap":
                    round(energy_by_backend["ibm_qaoa"] - energy_by_backend["classical_exact"], 10)
                    if include_exact and include_ibm_qaoa else None,
                "exact_vs_qaoa_simulator_energy_gap":
                    round(energy_by_backend["qaoa_statevector_simulator"] - energy_by_backend["classical_exact"], 10)
                    if include_exact and include_qaoa_simulator else None
            },
            "warning": "QUBO optimizes supplied EV/risk/correlation inputs only. It does not improve or validate the underlying match probabilities."}


def benchmark_solvers(candidates: list[dict], max_picks: int,
                      repeats: int = 10, risk_aversion: float = 0.25,
                      anneal_reads: int = 100, anneal_sweeps: int = 2000,
                      seed: int = 42, include_dwave: bool = False,
                      qpu_reads: int = 100,
                      include_ibm_qaoa: bool = False,
                      qaoa_shots: int = 1024,
                      qaoa_reps: int = 1,
                      qaoa_maxiter: int = 20,
                      include_qaoa_simulator: bool = False) -> dict:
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
    if include_ibm_qaoa:
        trials["ibm_qaoa"] = []
        for index in range(repeats):
            started = time.perf_counter()
            result = ibm_qaoa_solve(
                qubo, offset, ids, max_picks, shots=qaoa_shots,
                reps=qaoa_reps, maxiter=qaoa_maxiter, seed=seed + index
            )
            result["wall_clock_seconds"] = round(time.perf_counter() - started, 6)
            trials["ibm_qaoa"].append(result)
    if include_qaoa_simulator:
        trials["qaoa_statevector_simulator"] = []
        for index in range(repeats):
            started = time.perf_counter()
            result = qaoa_statevector_solve(
                qubo, offset, ids, max_picks, shots=qaoa_shots,
                reps=qaoa_reps, maxiter=qaoa_maxiter, seed=seed + index
            )
            result["wall_clock_seconds"] = round(time.perf_counter() - started, 6)
            trials["qaoa_statevector_simulator"].append(result)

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
        "cardinality_penalty_used": effective_cardinality_penalty(
            candidates, risk_aversion, 2.0
        ),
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
    parser = argparse.ArgumentParser(description="Compare classical and quantum portfolio optimizers")
    parser.add_argument("--input", required=True, help="JSON with candidates and max_picks")
    parser.add_argument("--backend", choices=("compare", "dwave-qpu", "ibm-qaoa", "qaoa-simulator"), default="compare")
    parser.add_argument("--reads", type=int, default=100)
    parser.add_argument("--sweeps", type=int, default=2000)
    parser.add_argument("--benchmark-repeats", type=int, default=10,
                        help="Number of independent solver trials in benchmark mode")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--risk-aversion", type=float, default=0.25)
    parser.add_argument("--include-dwave", action="store_true",
                        help="Explicitly submit D-Wave QPU jobs; requires DWAVE_API_TOKEN and may incur charges")
    parser.add_argument("--include-ibm-qaoa", action="store_true",
                        help="Explicitly submit IBM QAOA hardware jobs; requires IBM Quantum access and may incur charges")
    parser.add_argument("--include-qaoa-simulator", action="store_true",
                        help="Run QAOA locally with a classical statevector simulator; no QPU or credentials")
    parser.add_argument("--qaoa-reps", type=int, default=1)
    parser.add_argument("--qaoa-maxiter", type=int, default=20)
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
            include_dwave=args.include_dwave, qpu_reads=args.reads,
            include_ibm_qaoa=args.include_ibm_qaoa,
            qaoa_shots=args.reads, qaoa_reps=args.qaoa_reps,
            qaoa_maxiter=args.qaoa_maxiter,
            include_qaoa_simulator=args.include_qaoa_simulator
        )
    elif args.backend == "compare":
        result = optimize_portfolio(candidates, k, args.risk_aversion,
                                    include_exact=not args.skip_exact,
                                    anneal_reads=args.reads, anneal_sweeps=args.sweeps,
                                    seed=args.seed, include_dwave=args.include_dwave,
                                    qpu_reads=args.reads,
                                    include_ibm_qaoa=args.include_ibm_qaoa,
                                    qaoa_shots=args.reads,
                                    qaoa_reps=args.qaoa_reps,
                                    qaoa_maxiter=args.qaoa_maxiter,
                                    include_qaoa_simulator=args.include_qaoa_simulator)
    elif args.backend == "dwave-qpu":
        if args.include_ibm_qaoa:
            parser.error("--include-ibm-qaoa is only valid with --backend compare")
        qubo, offset = build_qubo(candidates, k, args.risk_aversion)
        ids = [str(c["id"]) for c in candidates]
        result = {"problem": "risk_adjusted_bet_portfolio_selection",
                  "qubo_offset": offset,
                  "result": dwave_qpu_solve(qubo, ids, k, args.reads)}
    elif args.backend == "ibm-qaoa":
        if args.include_dwave:
            parser.error("--include-dwave is only valid with --backend compare")
        qubo, offset = build_qubo(candidates, k, args.risk_aversion)
        ids = [str(c["id"]) for c in candidates]
        result = {"problem": "risk_adjusted_bet_portfolio_selection",
                  "qubo_offset": offset,
                  "result": ibm_qaoa_solve(
                      qubo, offset, ids, k, shots=args.reads,
                      reps=args.qaoa_reps, maxiter=args.qaoa_maxiter
                  )}
    else:
        if args.include_dwave or args.include_ibm_qaoa:
            parser.error("Hardware flags are not valid with --backend qaoa-simulator")
        qubo, offset = build_qubo(candidates, k, args.risk_aversion)
        ids = [str(c["id"]) for c in candidates]
        result = {"problem": "risk_adjusted_bet_portfolio_selection",
                  "qubo_offset": offset,
                  "result": qaoa_statevector_solve(
                      qubo, offset, ids, k, shots=args.reads,
                      reps=args.qaoa_reps, maxiter=args.qaoa_maxiter,
                      seed=args.seed
                  )}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
