"""Coordinated dual-backend validation for MFQ's classical state-vector engines.

Runs NumPy and pure-Python implementations sequentially on identical circuits,
then compares their full output distributions. This is cross-validation, not
parallel quantum hardware and not a quantum speedup.
"""
from __future__ import annotations

from time import perf_counter
from typing import Any

from statevector import simulate_circuit


def simulate_dual_backend(
    qubits: int,
    gates: list[dict[str, Any]],
    shots: int = 1024,
    seed: int = 7802,
) -> dict[str, Any]:
    # The current API returns at most 256 probability entries. Limit this
    # validation endpoint to <=8 qubits so the returned distribution is complete.
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 1 <= qubits <= 8:
        raise ValueError("dual-backend validation supports 1 to 8 qubits")

    started = perf_counter()
    numpy_result = simulate_circuit(qubits, gates, shots, seed, backend="numpy")
    numpy_seconds = perf_counter() - started

    started = perf_counter()
    python_result = simulate_circuit(qubits, gates, shots, seed, backend="python")
    python_seconds = perf_counter() - started

    def distribution(result: dict[str, Any]) -> dict[str, float]:
        return {
            row["state"]: float(row["probability"])
            for row in result["probabilities"]
        }

    numpy_probs = distribution(numpy_result)
    python_probs = distribution(python_result)
    all_states = set(numpy_probs) | set(python_probs)
    max_probability_delta = max(
        (abs(numpy_probs.get(state, 0.0) - python_probs.get(state, 0.0))
         for state in all_states),
        default=0.0,
    )
    norm_delta = abs(
        float(numpy_result["state_norm"]) - float(python_result["state_norm"])
    )

    return {
        "mode": "dual_backend_sequential_cross_validation",
        "status": "MATCH" if max_probability_delta <= 1e-9 and norm_delta <= 1e-9 else "MISMATCH",
        "qubits": qubits,
        "gates": len(gates),
        "backends": {
            "numpy": {
                "seconds": round(numpy_seconds, 6),
                "state_norm": numpy_result["state_norm"],
                "counts": numpy_result["counts"],
            },
            "python": {
                "seconds": round(python_seconds, 6),
                "state_norm": python_result["state_norm"],
                "counts": python_result["counts"],
            },
        },
        "comparison": {
            "complete_distribution": True,
            "states_compared": 1 << qubits,
            "max_probability_absolute_delta": max_probability_delta,
            "state_norm_absolute_delta": norm_delta,
            "tolerance": 1e-9,
        },
        "probabilities": numpy_result["probabilities"],
        "hardware_qpu": False,
        "quantum_advantage_claimed": False,
        "note": (
            "Both classical implementations execute sequentially on the same CPU. "
            "Sampling counts may differ because the backends use different random "
            "number generators; the underlying probability distributions are compared."
        ),
    }
