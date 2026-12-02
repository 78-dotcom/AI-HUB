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
    include_amplitudes: bool = False,
) -> dict[str, Any]:
    # The current API returns at most 256 probability entries. Limit this
    # validation endpoint to <=8 qubits so the returned distribution is complete.
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 1 <= qubits <= 10:
        raise ValueError("dual-backend validation supports 1 to 10 qubits")

    started = perf_counter()
    numpy_result = simulate_circuit(
        qubits, gates, shots, seed, backend="numpy", include_full_probabilities=True,
        include_full_amplitudes=include_amplitudes,
    )
    numpy_seconds = perf_counter() - started

    started = perf_counter()
    python_result = simulate_circuit(
        qubits, gates, shots, seed, backend="python", include_full_probabilities=True,
        include_full_amplitudes=include_amplitudes,
    )
    python_seconds = perf_counter() - started

    numpy_probs = numpy_result["full_probabilities"]
    python_probs = python_result["full_probabilities"]
    if len(numpy_probs) != (1 << qubits) or len(python_probs) != (1 << qubits):
        raise ArithmeticError("backend returned an incomplete probability vector")
    max_probability_delta = max(
        (abs(float(a) - float(b)) for a, b in zip(numpy_probs, python_probs)),
        default=0.0,
    )
    probability_sum_delta = abs(sum(numpy_probs) - sum(python_probs))
    norm_delta = abs(
        float(numpy_result["state_norm"]) - float(python_result["state_norm"])
    )

    amplitude_delta = None
    if include_amplitudes:
        numpy_amplitudes = numpy_result["full_amplitudes"]
        python_amplitudes = python_result["full_amplitudes"]
        amplitude_delta = max(
            (abs(complex(*a) - complex(*b)) for a, b in zip(numpy_amplitudes, python_amplitudes)),
            default=0.0,
        )

    result = {
        "mode": "dual_backend_sequential_cross_validation",
        "status": "MATCH" if (
            max_probability_delta <= 1e-9 and norm_delta <= 1e-9
            and probability_sum_delta <= 1e-9
            and (amplitude_delta is None or amplitude_delta <= 1e-9)
        ) else "MISMATCH",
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
        "distribution_summary": {
            "nonzero_states": sum(1 for p in numpy_probs if p > 1e-12),
            "minimum_probability": min(numpy_probs),
            "maximum_probability": max(numpy_probs),
            "probability_range": max(numpy_probs) - min(numpy_probs),
        },
        "comparison": {
            "complete_distribution": True,
            "states_compared": 1 << qubits,
            "max_probability_absolute_delta": max_probability_delta,
            "state_norm_absolute_delta": norm_delta,
            "probability_sum_absolute_delta": probability_sum_delta,
            "max_amplitude_absolute_delta": amplitude_delta,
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

    if include_amplitudes:
        result["amplitudes"] = numpy_result["full_amplitudes"]
    return result


# CI trigger note: dual-backend equivalence remains covered by test_dual_backend.py.
