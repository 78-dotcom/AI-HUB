"""MFQ dense state-vector simulator with optional NumPy acceleration.

Qubit 0 is the least-significant bit. State amplitudes are stored in a dense
2**n vector, so memory/time grow exponentially. This is a classical simulation
of quantum states, not quantum hardware.
"""
from __future__ import annotations

import heapq
import math
import random
from array import array
from typing import Any

MAX_QUBITS = 20
MAX_GATES = 1000
MAX_SHOTS = 10_000
MAX_STATE_BYTES = 64 * 1024 * 1024  # conservative state-vector budget
MAX_AMPLITUDE_OPS = 25_000_000  # bound CPU work on the small Render instance


def memory_estimate_bytes(qubits: int) -> int:
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 1 <= qubits <= MAX_QUBITS:
        raise ValueError(f"qubits must be an integer from 1 to {MAX_QUBITS}")
    # A Python complex plus list pointer/allocator overhead; deliberately
    # conservative versus the 16-byte raw complex128 state-vector estimate.
    return (1 << qubits) * 64


def _validate_qubit(q: Any, n: int, label: str) -> int:
    if not isinstance(q, int) or isinstance(q, bool) or not 0 <= q < n:
        raise ValueError(f"{label} must be an integer in [0, {n - 1}]")
    return q


def _single_gate(state: list[complex], n: int, target: int,
                 matrix: tuple[complex, complex, complex, complex]) -> None:
    step = 1 << target
    span = step << 1
    m00, m01, m10, m11 = matrix
    for base in range(0, len(state), span):
        for offset in range(step):
            i0 = base + offset
            i1 = i0 + step
            a, b = state[i0], state[i1]
            state[i0] = m00 * a + m01 * b
            state[i1] = m10 * a + m11 * b


def _validate_state_index(index: Any, n: int, label: str = "marked_state") -> int:
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < (1 << n):
        raise ValueError(f"{label} must be an integer in [0, {(1 << n) - 1}]")
    return index


def _matrix(name: str, theta: float | None = None):
    s = 1 / math.sqrt(2)
    matrices = {
        "I": (1, 0, 0, 1),
        "X": (0, 1, 1, 0),
        "Y": (0, -1j, 1j, 0),
        "Z": (1, 0, 0, -1),
        "H": (s, s, s, -s),
        "S": (1, 0, 0, 1j),
        "T": (1, 0, 0, complex(math.cos(math.pi / 4), math.sin(math.pi / 4))),
    }
    if name in matrices:
        return tuple(complex(v) for v in matrices[name])
    if name in {"RX", "RY", "RZ"}:
        try:
            theta = float(theta)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} requires a finite theta") from exc
        if not math.isfinite(theta):
            raise ValueError(f"{name} requires a finite theta")
        c, sn = math.cos(theta / 2), math.sin(theta / 2)
        if name == "RX":
            return (complex(c), -1j * sn, -1j * sn, complex(c))
        if name == "RY":
            return (complex(c), complex(-sn), complex(sn), complex(c))
        return (complex(c - 1j * sn), 0j, 0j, complex(c + 1j * sn))
    raise ValueError(f"unsupported gate: {name}")


def _simulate_circuit_python(qubits: int, gates: list[dict[str, Any]],
                     shots: int = 1024, seed: int = 7802,
                     include_full_probabilities: bool = False,
                     include_full_amplitudes: bool = False) -> dict[str, Any]:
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

    state = [0j] * (1 << qubits)
    state[0] = 1 + 0j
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
            mask = (1 << qubits) - 1
            state[mask] = -state[mask]
        elif name == "ORACLE":
            marked_state = _validate_state_index(operation.get("marked_state"), qubits)
            state[marked_state] = -state[marked_state]
        elif name == "DIFFUSION":
            mean_amplitude = sum(state) / len(state)
            state = [2 * mean_amplitude - amplitude for amplitude in state]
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
            phase = complex(math.cos(theta), math.sin(theta))
            cmask, tmask = 1 << control, 1 << target
            for index in range(len(state)):
                if index & cmask and index & tmask:
                    state[index] *= phase
        else:
            target = _validate_qubit(operation.get("target"), qubits, "target")
        if name in {"MCZ", "ORACLE", "DIFFUSION", "CPHASE"}:
            pass  # High-level diagonal/reflection operators applied above.
        elif name in {"CNOT", "CX"}:
            control = _validate_qubit(operation.get("control"), qubits, "control")
            if control == target:
                raise ValueError("CNOT control and target must differ")
            cmask, tmask = 1 << control, 1 << target
            for index in range(len(state)):
                if index & cmask and not index & tmask:
                    other = index | tmask
                    state[index], state[other] = state[other], state[index]
        elif name == "CZ":
            control = _validate_qubit(operation.get("control"), qubits, "control")
            if control == target:
                raise ValueError("CZ control and target must differ")
            cmask, tmask = 1 << control, 1 << target
            for index in range(len(state)):
                if index & cmask and index & tmask:
                    state[index] = -state[index]
        elif name == "SWAP":
            other = _validate_qubit(operation.get("other"), qubits, "other")
            if other == target:
                raise ValueError("SWAP qubits must differ")
            mask_a, mask_b = 1 << target, 1 << other
            for index in range(len(state)):
                if not index & mask_a and index & mask_b:
                    partner = index ^ mask_a ^ mask_b
                    state[index], state[partner] = state[partner], state[index]
        else:
            theta = operation.get("theta")
            matrix = _matrix(name, theta)
            _single_gate(state, qubits, target, matrix)
        applied.append({"gate": name, **{k: v for k, v in operation.items() if k != "gate"}})

    probabilities = array("d", (abs(amplitude) ** 2 for amplitude in state))
    total = sum(probabilities)
    if not math.isfinite(total) or abs(total - 1.0) > 1e-8:
        raise ArithmeticError(f"state normalization failed: norm={total}")
    probabilities = array("d", (p / total for p in probabilities))

    rng = random.Random(seed)
    cumulative = array("d")
    running = 0.0
    for probability in probabilities:
        running += probability
        cumulative.append(running)
    counts: dict[str, int] = {}
    for _ in range(shots):
        draw = rng.random()
        lo, hi = 0, len(cumulative)
        while lo < hi:
            mid = (lo + hi) // 2
            if cumulative[mid] < draw:
                lo = mid + 1
            else:
                hi = mid
        bitstring = format(min(lo, len(state) - 1), f"0{qubits}b")
        counts[bitstring] = counts.get(bitstring, 0) + 1

    top_states = heapq.nlargest(
        257, enumerate(probabilities), key=lambda item: item[1]
    )
    nonzero = [
        {"state": format(i, f"0{qubits}b"), "probability": round(p, 12)}
        for i, p in top_states if p > 1e-12
    ][:256]
    nonzero_count = sum(1 for p in probabilities if p > 1e-12)
    return {
        "simulator": "MFQ dense state-vector (classical simulation)",
        "qubits": qubits,
        "gates_requested": len(gates),
        "gates_applied": applied,
        "shots": shots,
        "seed": seed,
        "memory_estimate_bytes": estimated,
        "state_norm": total,
        "counts": counts,
        "probabilities": nonzero[:256],
        "probabilities_truncated": nonzero_count > 256,
        "qubit_bit_order": "q0 is the least-significant bit (rightmost in bitstrings)",
        "hardware_qpu": False,
        **({"full_probabilities": list(probabilities)} if include_full_probabilities else {}),
        **({"full_amplitudes": [[float(a.real), float(a.imag)] for a in state]}
           if include_full_amplitudes else {}),
    }


def simulate_circuit(
    qubits: int,
    gates: list[dict[str, Any]],
    shots: int = 1024,
    seed: int = 7802,
    backend: str = "auto",
    include_full_probabilities: bool = False,
    include_full_amplitudes: bool = False,
) -> dict[str, Any]:
    """Run using NumPy when available; retain an explicit pure-Python fallback."""
    if backend not in {"auto", "numpy", "python"}:
        raise ValueError("backend must be 'auto', 'numpy' or 'python'")
    if backend != "python":
        try:
            from statevector_numpy import simulate_circuit_numpy
        except ImportError:
            if backend == "numpy":
                raise ValueError("NumPy backend requested but NumPy is not installed")
        else:
            return simulate_circuit_numpy(
                qubits, gates, shots, seed, include_full_probabilities, include_full_amplitudes
            )
    result = _simulate_circuit_python(
        qubits, gates, shots, seed, include_full_probabilities, include_full_amplitudes
    )
    result["backend"] = "python"
    return result
