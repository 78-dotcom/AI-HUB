"""Monte-Carlo quantum trajectory simulator with local noise channels.

This is a classical simulation of noisy quantum circuits, not quantum hardware.
Noise is applied independently to every qubit after each ideal gate.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from typing import Any

from statevector import _matrix, _single_gate, _validate_qubit, MAX_GATES


def _apply_pauli(state: list[complex], n: int, target: int, gate: str) -> None:
    step = 1 << target
    if gate == "X":
        for base in range(0, len(state), step << 1):
            for off in range(step):
                a, b = base + off, base + off + step
                state[a], state[b] = state[b], state[a]
    elif gate == "Z":
        for index in range(len(state)):
            if index & step:
                state[index] = -state[index]
    elif gate == "Y":
        for base in range(0, len(state), step << 1):
            for off in range(step):
                a, b = base + off, base + off + step
                va, vb = state[a], state[b]
                state[a], state[b] = -1j * vb, 1j * va


def _amplitude_damping(state: list[complex], n: int, target: int,
                       gamma: float, rng: random.Random) -> None:
    if gamma == 0:
        return
    mask = 1 << target
    p_one = sum(abs(state[i]) ** 2 for i in range(len(state)) if i & mask)
    jump_probability = gamma * p_one
    if rng.random() < jump_probability and p_one > 0:
        scale = 1.0 / math.sqrt(p_one)
        for i in range(len(state)):
            if i & mask:
                state[i ^ mask] = state[i] * scale
                state[i] = 0j
    else:
        norm = 1.0 - jump_probability
        scale_one = math.sqrt(1.0 - gamma)
        for i in range(len(state)):
            if i & mask:
                state[i] *= scale_one
        if norm > 0:
            scale = 1.0 / math.sqrt(norm)
            for i in range(len(state)):
                state[i] *= scale


def simulate_noisy_circuit(qubits: int, gates: list[dict[str, Any]],
                           shots: int = 256, seed: int = 7802,
                           depolarizing: float = 0.0,
                           amplitude_damping: float = 0.0) -> dict[str, Any]:
    """Sample noisy circuit outcomes using independent quantum trajectories."""
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 1 <= qubits <= 8:
        raise ValueError("noisy simulation supports 1–8 qubits")
    if not isinstance(gates, list) or len(gates) > min(MAX_GATES, 100):
        raise ValueError("gates must be a list of at most 100 operations")
    if not isinstance(shots, int) or isinstance(shots, bool) or not 1 <= shots <= 512:
        raise ValueError("shots must be an integer from 1 to 512")
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be an integer in [0, 2**31 - 1]")
    for name, value in (("depolarizing", depolarizing), ("amplitude_damping", amplitude_damping)):
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"{name} must be finite and in [0, 1]")

    rng = random.Random(seed)
    counts: Counter[str] = Counter()
    for _ in range(shots):
        state = [0j] * (1 << qubits)
        state[0] = 1 + 0j
        for position, operation in enumerate(gates):
            if not isinstance(operation, dict):
                raise ValueError(f"gate {position + 1} must be an object")
            name = str(operation.get("gate", "")).upper()
            target = _validate_qubit(operation.get("target"), qubits, "target")
            if name in {"CNOT", "CX"}:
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
                ma, mb = 1 << target, 1 << other
                for index in range(len(state)):
                    if not index & ma and index & mb:
                        partner = index ^ ma ^ mb
                        state[index], state[partner] = state[partner], state[index]
            else:
                _single_gate(state, qubits, target, _matrix(name, operation.get("theta")))

            # Local channels after every gate, on every physical qubit.
            for q in range(qubits):
                if depolarizing and rng.random() < depolarizing:
                    _apply_pauli(state, qubits, q, rng.choice(("X", "Y", "Z")))
                if amplitude_damping:
                    _amplitude_damping(state, qubits, q, amplitude_damping, rng)

        probabilities = [abs(a) ** 2 for a in state]
        total = sum(probabilities)
        if not math.isfinite(total) or abs(total - 1.0) > 1e-8:
            raise ArithmeticError(f"noisy trajectory normalization failed: norm={total}")
        draw = rng.random() * total
        cumulative = 0.0
        outcome = len(state) - 1
        for index, probability in enumerate(probabilities):
            cumulative += probability
            if draw <= cumulative:
                outcome = index
                break
        counts[format(outcome, f"0{qubits}b")] += 1

    return {
        "simulator": "MFQ noisy quantum trajectories (classical simulation)",
        "qubits": qubits,
        "gates_requested": len(gates),
        "shots": shots,
        "seed": seed,
        "noise": {
            "channel_application": "independent local channels on every qubit after each gate",
            "depolarizing_probability": float(depolarizing),
            "amplitude_damping_gamma": float(amplitude_damping),
        },
        "counts": dict(sorted(counts.items())),
        "frequencies": {key: round(value / shots, 6) for key, value in sorted(counts.items())},
        "hardware_qpu": False,
        "method": "Monte-Carlo quantum trajectories; finite-shot statistical uncertainty applies",
    }
