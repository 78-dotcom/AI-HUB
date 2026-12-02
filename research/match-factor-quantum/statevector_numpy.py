"""Vectorized NumPy backend for the MFQ dense state-vector simulator.

This remains a classical CPU simulation. Qubit 0 is the least-significant bit.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from statevector import (
    MAX_GATES, MAX_SHOTS, MAX_AMPLITUDE_OPS, MAX_STATE_BYTES,
    memory_estimate_bytes, _matrix, _validate_qubit, _validate_state_index,
)


def simulate_circuit_numpy(
    qubits: int, gates: list[dict[str, Any]], shots: int = 1024, seed: int = 7802,
    include_full_probabilities: bool = False, include_full_amplitudes: bool = False
) -> dict[str, Any]:
    estimated = memory_estimate_bytes(qubits)
    if estimated > MAX_STATE_BYTES:
        raise ValueError("requested state exceeds the simulator memory budget")
    if not isinstance(gates, list) or len(gates) > MAX_GATES:
        raise ValueError(f"gates must be a list of at most {MAX_GATES} operations")
    if len(gates) * (1 << qubits) > MAX_AMPLITUDE_OPS:
        raise ValueError("circuit exceeds the per-request simulation work budget")
    if not isinstance(shots, int) or isinstance(shots, bool) or not 1 <= shots <= MAX_SHOTS:
        raise ValueError(f"shots must be an integer from 1 to {MAX_SHOTS}")
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be an integer in [0, 2**31 - 1]")

    size = 1 << qubits
    state = np.zeros(size, dtype=np.complex128)
    state[0] = 1.0 + 0.0j
    # Allocate the full index vector only for gates that need indexed masks.
    # Single-qubit, MCZ, ORACLE and DIFFUSION-only circuits avoid this extra
    # O(2**n) intp allocation entirely.
    indices = None
    applied = []

    for position, operation in enumerate(gates):
        if not isinstance(operation, dict):
            raise ValueError(f"gate {position + 1} must be an object")
        name = str(operation.get("gate", "")).upper()
        if name == "MCZ":
            controls = operation.get("controls")
            if not isinstance(controls, list) or len(controls) != qubits:
                raise ValueError("MCZ requires a controls list containing every qubit")
            validated = [_validate_qubit(q, qubits, "control") for q in controls]
            if len(set(validated)) != qubits:
                raise ValueError("MCZ controls must contain every qubit exactly once")
            state[-1] *= -1.0
        elif name == "ORACLE":
            marked_state = _validate_state_index(operation.get("marked_state"), qubits)
            state[marked_state] *= -1.0
        elif name == "DIFFUSION":
            state = 2.0 * state.mean() - state
        elif name == "CPHASE":
            control = _validate_qubit(operation.get("control"), qubits, "control")
            target = _validate_qubit(operation.get("target"), qubits, "target")
            if control == target:
                raise ValueError("CPHASE control and target must differ")
            try:
                theta = float(operation.get("theta"))
            except (TypeError, ValueError) as exc:
                raise ValueError("CPHASE requires a finite theta") from exc
            if not math.isfinite(theta):
                raise ValueError("CPHASE requires a finite theta")
            if indices is None:
                indices = np.arange(size, dtype=np.intp)
            mask = ((indices & (1 << control)) != 0) & ((indices & (1 << target)) != 0)
            state[mask] *= complex(math.cos(theta), math.sin(theta))
        else:
            target = _validate_qubit(operation.get("target"), qubits, "target")
        if name in {"MCZ", "ORACLE", "DIFFUSION", "CPHASE"}:
            pass  # High-level diagonal/reflection operators applied above.
        elif name in {"CNOT", "CX"}:
            control = _validate_qubit(operation.get("control"), qubits, "control")
            if control == target:
                raise ValueError("CNOT control and target must differ")
            cmask, tmask = 1 << control, 1 << target
            if indices is None:
                indices = np.arange(size, dtype=np.intp)
            left = indices[((indices & cmask) != 0) & ((indices & tmask) == 0)]
            right = left | tmask
            temp = state[left].copy()
            state[left] = state[right]
            state[right] = temp
        elif name == "CZ":
            control = _validate_qubit(operation.get("control"), qubits, "control")
            if control == target:
                raise ValueError("CZ control and target must differ")
            if indices is None:
                indices = np.arange(size, dtype=np.intp)
            mask = (indices & (1 << control) != 0) & (indices & (1 << target) != 0)
            state[mask] *= -1.0
        elif name == "SWAP":
            other = _validate_qubit(operation.get("other"), qubits, "other")
            if other == target:
                raise ValueError("SWAP qubits must differ")
            ma, mb = 1 << target, 1 << other
            if indices is None:
                indices = np.arange(size, dtype=np.intp)
            left = indices[((indices & ma) == 0) & ((indices & mb) != 0)]
            right = left ^ ma ^ mb
            temp = state[left].copy()
            state[left] = state[right]
            state[right] = temp
        else:
            matrix = _matrix(name, operation.get("theta"))
            view = state.reshape((1 << (qubits - target - 1), 2, 1 << target))
            a = view[:, 0, :].copy()
            b = view[:, 1, :].copy()
            m00, m01, m10, m11 = matrix
            view[:, 0, :] = m00 * a + m01 * b
            view[:, 1, :] = m10 * a + m11 * b
        applied.append({"gate": name, **{k: v for k, v in operation.items() if k != "gate"}})

    probabilities = np.abs(state) ** 2
    total = float(probabilities.sum(dtype=np.float64))
    if not math.isfinite(total) or abs(total - 1.0) > 1e-8:
        raise ArithmeticError(f"state normalization failed: norm={total}")
    probabilities /= total

    cumulative = np.cumsum(probabilities, dtype=np.float64)
    rng = np.random.default_rng(seed)
    sampled = np.searchsorted(cumulative, rng.random(shots), side="left")
    unique, frequencies = np.unique(sampled, return_counts=True)
    counts = {
        format(int(index), f"0{qubits}b"): int(count)
        for index, count in zip(unique, frequencies)
    }

    nonzero_indices = np.flatnonzero(probabilities > 1e-12)
    if nonzero_indices.size > 256:
        selected = np.argpartition(probabilities, -256)[-256:]
        selected = selected[np.argsort(probabilities[selected])[::-1]]
        truncated = True
    else:
        selected = nonzero_indices[np.argsort(probabilities[nonzero_indices])[::-1]]
        truncated = False
    top = [
        {"state": format(int(i), f"0{qubits}b"), "probability": round(float(probabilities[i]), 12)}
        for i in selected if probabilities[i] > 1e-12
    ]
    return {
        "simulator": "MFQ dense state-vector (classical simulation)",
        "backend": "numpy",
        "qubits": qubits,
        "gates_requested": len(gates),
        "gates_applied": applied,
        "shots": shots,
        "seed": seed,
        "memory_estimate_bytes": estimated,
        "state_norm": total,
        "counts": counts,
        "probabilities": top,
        "probabilities_truncated": truncated,
        "qubit_bit_order": "q0 is the least-significant bit (rightmost in bitstrings)",
        "hardware_qpu": False,
        **({"full_probabilities": probabilities.tolist()} if include_full_probabilities else {}),
        **({"full_amplitudes": [[float(a.real), float(a.imag)] for a in state]}
           if include_full_amplitudes else {}),
    }
