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
    full_distribution: bool = True,
) -> dict[str, Any]:
    # Full probability vectors are capped at 18 qubits. At 19–20 qubits,
    # only sparse-output validation is permitted for known low-support circuits.
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 1 <= qubits <= 20:
        raise ValueError("dual-backend validation supports 1 to 20 qubits")
    if qubits > 18 and (full_distribution or include_amplitudes):
        raise ValueError("19–20 qubit dual-backend validation requires sparse-output mode without full amplitudes")

    started = perf_counter()
    numpy_result = simulate_circuit(
        qubits, gates, shots, seed, backend="numpy", include_full_probabilities=full_distribution,
        include_full_amplitudes=include_amplitudes,
    )
    numpy_seconds = perf_counter() - started

    started = perf_counter()
    python_result = simulate_circuit(
        qubits, gates, shots, seed, backend="python", include_full_probabilities=True,
        include_full_amplitudes=include_amplitudes,
    )
    python_seconds = perf_counter() - started

    if full_distribution:
        numpy_probs = numpy_result["full_probabilities"]
        python_probs = python_result["full_probabilities"]
        if len(numpy_probs) != (1 << qubits) or len(python_probs) != (1 << qubits):
            raise ArithmeticError("backend returned an incomplete probability vector")
        max_probability_delta = max(
            (abs(float(a) - float(b)) for a, b in zip(numpy_probs, python_probs)),
            default=0.0,
        )
        probability_sum_delta = abs(sum(numpy_probs) - sum(python_probs))
        compared_states = 1 << qubits
        distribution_summary = {
            "nonzero_states": distribution_summary["nonzero_states"],
            "minimum_probability": distribution_summary["minimum_probability"],
            "maximum_probability": distribution_summary["maximum_probability"],
            "probability_range": distribution_summary["probability_range"],
        }
    else:
        numpy_probs = {row["state"]: float(row["probability"]) for row in numpy_result["probabilities"]}
        python_probs = {row["state"]: float(row["probability"]) for row in python_result["probabilities"]}
        if not numpy_probs or not python_probs:
            raise ArithmeticError("sparse backend output contains no probability rows")
        states = sorted(set(numpy_probs) | set(python_probs))
        max_probability_delta = max(
            abs(numpy_probs.get(state, 0.0) - python_probs.get(state, 0.0))
            for state in states
        )
        probability_sum_delta = abs(sum(numpy_probs.values()) - sum(python_probs.values()))
        compared_states = len(states)
        distribution_summary = {
            "nonzero_states": sum(1 for p in numpy_probs.values() if p > 1e-12),
            "minimum_probability": min(numpy_probs.values()),
            "maximum_probability": max(numpy_probs.values()),
            "probability_range": max(numpy_probs.values()) - min(numpy_probs.values()),
        }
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
            "complete_distribution": full_distribution,
            "states_compared": compared_states,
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
            + ("Complete probability vectors are compared." if full_distribution else
               "Sparse mode compares the returned top-probability rows only; use it for known low-support circuits such as GHZ.")
        ),
    }

    if include_amplitudes:
        result["amplitudes"] = numpy_result["full_amplitudes"]
    return result


# CI trigger note: dual-backend equivalence remains covered by test_dual_backend.py.
