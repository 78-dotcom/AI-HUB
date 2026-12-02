"""Deterministic GHZ, QFT and Grover benchmark circuit builders for MFQ."""
from __future__ import annotations

import math
from typing import Any


def _mcz(qubits: int) -> dict[str, Any]:
    return {"gate": "MCZ", "controls": list(range(qubits))}


def build_benchmark(algorithm: str, qubits: int, target: int = 0) -> dict[str, Any]:
    if not isinstance(qubits, int) or isinstance(qubits, bool) or not 4 <= qubits <= 10:
        raise ValueError("benchmark qubits must be 4, 6, 8 or 10")
    if algorithm not in {"ghz", "qft", "grover"}:
        raise ValueError("algorithm must be ghz, qft or grover")
    size = 1 << qubits
    if not isinstance(target, int) or isinstance(target, bool) or not 0 <= target < size:
        raise ValueError(f"target must be an integer from 0 to {size - 1}")

    gates: list[dict[str, Any]] = []
    if algorithm == "ghz":
        gates.append({"gate": "H", "target": 0})
        gates.extend({"gate": "CNOT", "control": 0, "target": q} for q in range(1, qubits))
        expected = {"type": "ghz", "support_states": 2, "each_probability": 0.5}
    elif algorithm == "qft":
        # Prepare |1>, then apply the standard QFT network.
        gates.append({"gate": "X", "target": 0})
        for j in reversed(range(qubits)):
            gates.append({"gate": "H", "target": j})
            for k in range(j):
                angle = math.pi / (2 ** (j - k))
                # Controlled phase decomposition, up to an irrelevant global phase.
                gates.extend([
                    {"gate": "RZ", "target": j, "theta": angle / 2},
                    {"gate": "CNOT", "control": k, "target": j},
                    {"gate": "RZ", "target": j, "theta": -angle / 2},
                    {"gate": "CNOT", "control": k, "target": j},
                    {"gate": "RZ", "target": k, "theta": angle / 2},
                ])
        for q in range(qubits // 2):
            gates.append({"gate": "SWAP", "target": q, "other": qubits - 1 - q})
        expected = {"type": "uniform", "probability_each": 1.0 / size}
    else:
        # Prepare the uniform superposition, then apply the Grover oracle and
        # inversion-about-the-mean reflection for each optimal iteration.
        gates.extend({"gate": "H", "target": q} for q in range(qubits))
        theta = math.asin(1.0 / math.sqrt(size))
        iterations = max(1, int(round(math.pi / (4.0 * theta) - 0.5)))
        for _ in range(iterations):
            gates.append({"gate": "ORACLE", "marked_state": target})
            gates.append({"gate": "DIFFUSION"})
        success_probability = math.sin((2 * iterations + 1) * theta) ** 2
        expected = {
            "type": "grover", "target_state": format(target, f"0{qubits}b"),
            "target_index": target, "iterations": iterations,
            "success_probability": success_probability,
        }

    if len(gates) > 1000:
        raise ValueError("benchmark circuit exceeds the 1000-gate service limit")
    return {"algorithm": algorithm, "qubits": qubits, "target": target, "gates": gates, "expected": expected}
