"""MFQ Quantum Mini: dependency-free statevector simulator for small ideal circuits.
Qubit 0 is the least-significant bit. This is classical simulation, not quantum hardware.
"""
from __future__ import annotations
import cmath, math, random
from collections import Counter
from typing import Sequence

MAX_QUBITS_DEFAULT = 12

def _check_qubit(q: int, n: int) -> None:
    if not isinstance(q, int) or q < 0 or q >= n:
        raise ValueError(f"qubit index must be in [0, {n - 1}]")

class Measurement:
    def __init__(self, counts: dict[str, int], shots: int):
        self.counts = counts
        self.shots = shots

    @property
    def probabilities(self) -> dict[str, float]:
        return {k: v / self.shots for k, v in self.counts.items()}

    def __eq__(self, other):
        return isinstance(other, Measurement) and self.counts == other.counts and self.shots == other.shots

    def __repr__(self):
        return f"Measurement(counts={self.counts!r}, shots={self.shots!r})"

class QuantumCircuit:
    """Small exact statevector circuit builder."""
    def __init__(self, num_qubits: int, *, max_qubits: int = MAX_QUBITS_DEFAULT):
        if not isinstance(num_qubits, int) or num_qubits < 1:
            raise ValueError("num_qubits must be a positive integer")
        if num_qubits > max_qubits:
            raise ValueError(f"{num_qubits} qubits exceeds configured limit {max_qubits}")
        self.num_qubits = num_qubits
        self.operations: list[tuple] = []
        self._state: list[complex] | None = None

    def _single(self, name: str, q: int, *params: float):
        _check_qubit(q, self.num_qubits)
        self.operations.append((name, q, *params)); self._state = None
        return self
    def x(self, q): return self._single("x", q)
    def y(self, q): return self._single("y", q)
    def z(self, q): return self._single("z", q)
    def h(self, q): return self._single("h", q)
    def s(self, q): return self._single("s", q)
    def t(self, q): return self._single("t", q)
    def rx(self, q, theta): return self._single("rx", q, float(theta))
    def ry(self, q, theta): return self._single("ry", q, float(theta))
    def rz(self, q, theta): return self._single("rz", q, float(theta))

    def _two(self, name, a, b):
        _check_qubit(a, self.num_qubits); _check_qubit(b, self.num_qubits)
        if a == b: raise ValueError("two-qubit gate requires distinct qubits")
        self.operations.append((name, a, b)); self._state = None
    def cx(self, control, target): self._two("cx", control, target); return self
    def cz(self, control, target): self._two("cz", control, target); return self
    def swap(self, a, b): self._two("swap", a, b); return self

    def statevector(self) -> tuple[complex, ...]:
        if self._state is not None: return tuple(self._state)
        state = [0j] * (1 << self.num_qubits); state[0] = 1 + 0j
        for op in self.operations:
            if op[0] in {"cx", "cz", "swap"}: self._apply_two(state, op[0], op[1], op[2])
            else: self._apply_single(state, op[0], op[1], op[2:])
        self._state = state
        return tuple(state)

    def _apply_single(self, state, name, q, params: Sequence[float]):
        if name == "x": m = (0, 1, 1, 0)
        elif name == "y": m = (0, -1j, 1j, 0)
        elif name == "z": m = (1, 0, 0, -1)
        elif name == "h":
            r = 1 / math.sqrt(2); m = (r, r, r, -r)
        elif name == "s": m = (1, 0, 0, 1j)
        elif name == "t": m = (1, 0, 0, cmath.exp(1j * math.pi / 4))
        elif name in {"rx", "ry", "rz"}:
            theta = params[0]; c, s = math.cos(theta/2), math.sin(theta/2)
            if name == "rx": m = (c, -1j*s, -1j*s, c)
            elif name == "ry": m = (c, -s, s, c)
            else: m = (cmath.exp(-1j*theta/2), 0, 0, cmath.exp(1j*theta/2))
        else: raise ValueError(f"unknown gate: {name}")
        a, b, c, d = m; bit = 1 << q
        for i in range(len(state)):
            if not (i & bit):
                j = i | bit; v0, v1 = state[i], state[j]
                state[i], state[j] = a*v0+b*v1, c*v0+d*v1

    def _apply_two(self, state, name, a, b):
        ba, bb = 1 << a, 1 << b
        for i in range(len(state)):
            abit, bbit = bool(i & ba), bool(i & bb)
            if name == "cx" and abit and not bbit:
                j = i ^ ba ^ bb; state[i], state[j] = state[j], state[i]
            elif name == "cz" and abit and bbit: state[i] = -state[i]
            elif name == "swap" and abit and not bbit:
                j = i ^ ba ^ bb; state[i], state[j] = state[j], state[i]

    def probabilities(self) -> dict[str, float]:
        result = {}
        for i, amp in enumerate(self.statevector()):
            p = abs(amp) ** 2
            if p > 1e-15: result[format(i, f"0{self.num_qubits}b")[::-1]] = p
        return result

    def measure(self, *, shots: int = 1024, seed: int | None = None) -> Measurement:
        if not isinstance(shots, int) or shots < 1: raise ValueError("shots must be positive")
        probs = self.probabilities(); states = list(probs)
        rng = random.Random(seed)
        draws = rng.choices(states, weights=[probs[s] for s in states], k=shots)
        return Measurement(dict(sorted(Counter(draws).items())), shots)

    def draw(self) -> str:
        labels = []
        for op in self.operations:
            if op[0] in {"cx", "cz", "swap"}: labels.append(f"{op[0].upper()} q{op[1]},q{op[2]}")
            elif len(op) > 2: labels.append(f"{op[0].upper()}({op[2]:.4g}) q{op[1]}")
            else: labels.append(f"{op[0].upper()} q{op[1]}")
        return " | ".join(labels) if labels else "(empty circuit)"
