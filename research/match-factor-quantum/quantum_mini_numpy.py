"""Memory-guarded NumPy statevector simulator for MFQ Quantum Lab.

This is a classical CPU simulator, not quantum hardware. Peak-memory estimates
are deliberately conservative and checked before allocating the statevector.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from typing import Sequence

try:
    import numpy as np
except ImportError as exc:  # pragma: no cover - depends on optional extra
    raise ImportError(
        "NumPy backend requires NumPy. Install requirements-quantum-mini-numpy.txt"
    ) from exc

DEFAULT_MAX_QUBITS = 20
DEFAULT_MEMORY_BUDGET_MB = 512
# Conservative allowance for state, indexed copies, index arrays and temporaries.
_ESTIMATED_BYTES_PER_AMPLITUDE = 96


def estimate_peak_memory_bytes(num_qubits: int) -> int:
    if not isinstance(num_qubits, int) or num_qubits < 1:
        raise ValueError("num_qubits must be a positive integer")
    return (1 << num_qubits) * _ESTIMATED_BYTES_PER_AMPLITUDE


def _check_qubit(q: int, n: int) -> None:
    if not isinstance(q, int) or q < 0 or q >= n:
        raise ValueError(f"qubit index must be in [0, {n - 1}]")


class Measurement:
    def __init__(self, counts: dict[str, int], shots: int):
        self.counts = counts
        self.shots = shots

    @property
    def probabilities(self) -> dict[str, float]:
        return {key: value / self.shots for key, value in self.counts.items()}

    def __eq__(self, other):
        return isinstance(other, Measurement) and self.counts == other.counts and self.shots == other.shots

    def __repr__(self):
        return f"Measurement(counts={self.counts!r}, shots={self.shots!r})"


class NumpyQuantumCircuit:
    """Vectorized exact statevector circuit with a pre-allocation RAM guard.

    Qubit 0 is the least-significant bit. statevector() returns a read-only
    NumPy view; do not mutate it. The internal state is cached until a gate
    is appended.
    """

    def __init__(
        self,
        num_qubits: int,
        *,
        max_qubits: int = DEFAULT_MAX_QUBITS,
        memory_budget_mb: int = DEFAULT_MEMORY_BUDGET_MB,
    ):
        if not isinstance(num_qubits, int) or num_qubits < 1:
            raise ValueError("num_qubits must be a positive integer")
        if not isinstance(max_qubits, int) or max_qubits < 1:
            raise ValueError("max_qubits must be a positive integer")
        if not isinstance(memory_budget_mb, int) or memory_budget_mb < 1:
            raise ValueError("memory_budget_mb must be a positive integer")
        if num_qubits > max_qubits:
            raise ValueError(f"{num_qubits} qubits exceeds configured limit {max_qubits}")
        estimate = estimate_peak_memory_bytes(num_qubits)
        budget = memory_budget_mb * 1024 * 1024
        if estimate > budget:
            needed = math.ceil(estimate / (1024 * 1024))
            raise MemoryError(
                f"{num_qubits} qubits needs an estimated {needed} MiB peak; "
                f"configured budget is {memory_budget_mb} MiB"
            )
        self.num_qubits = num_qubits
        self.memory_budget_mb = memory_budget_mb
        self.estimated_peak_memory_mb = math.ceil(estimate / (1024 * 1024))
        self.operations: list[tuple] = []
        self._state = None

    def _single(self, name: str, q: int, *params: float):
        _check_qubit(q, self.num_qubits)
        self.operations.append((name, q, *params))
        self._state = None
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

    def _two(self, name: str, a: int, b: int):
        _check_qubit(a, self.num_qubits)
        _check_qubit(b, self.num_qubits)
        if a == b:
            raise ValueError("two-qubit gate requires distinct qubits")
        self.operations.append((name, a, b))
        self._state = None

    def cx(self, control, target): self._two("cx", control, target); return self
    def cz(self, control, target): self._two("cz", control, target); return self
    def swap(self, a, b): self._two("swap", a, b); return self

    def _apply_single(self, state, name: str, q: int, params: Sequence[float]):
        if name == "x": matrix = ((0, 1), (1, 0))
        elif name == "y": matrix = ((0, -1j), (1j, 0))
        elif name == "z": matrix = ((1, 0), (0, -1))
        elif name == "h":
            r = 1 / math.sqrt(2); matrix = ((r, r), (r, -r))
        elif name == "s": matrix = ((1, 0), (0, 1j))
        elif name == "t": matrix = ((1, 0), (0, complex(math.cos(math.pi/4), math.sin(math.pi/4))))
        elif name in {"rx", "ry", "rz"}:
            theta = params[0]
            c, s = math.cos(theta / 2), math.sin(theta / 2)
            if name == "rx": matrix = ((c, -1j*s), (-1j*s, c))
            elif name == "ry": matrix = ((c, -s), (s, c))
            else: matrix = ((complex(math.cos(theta/2), -math.sin(theta/2)), 0),
                            (0, complex(math.cos(theta/2), math.sin(theta/2))))
        else:
            raise ValueError(f"unknown gate: {name}")
        bit = 1 << q
        zero = np.arange(state.size, dtype=np.intp)
        zero = zero[(zero & bit) == 0]
        one = zero | bit
        v0, v1 = state[zero].copy(), state[one].copy()
        state[zero] = matrix[0][0] * v0 + matrix[0][1] * v1
        state[one] = matrix[1][0] * v0 + matrix[1][1] * v1

    def _apply_two(self, state, name: str, a: int, b: int):
        ba, bb = 1 << a, 1 << b
        if name == "cz":
            mask = ((np.arange(state.size, dtype=np.intp) & ba) != 0) & (
                (np.arange(state.size, dtype=np.intp) & bb) != 0
            )
            state[mask] *= -1
            return
        if name == "cx":
            indices = np.arange(state.size, dtype=np.intp)
            indices = indices[((indices & ba) != 0) & ((indices & bb) == 0)]
            partners = indices | bb
        elif name == "swap":
            indices = np.arange(state.size, dtype=np.intp)
            indices = indices[((indices & ba) != 0) & ((indices & bb) == 0)]
            partners = indices ^ ba ^ bb
        else:
            raise ValueError(f"unknown two-qubit gate: {name}")
        tmp = state[indices].copy()
        state[indices] = state[partners]
        state[partners] = tmp

    def statevector(self):
        if self._state is None:
            state = np.zeros(1 << self.num_qubits, dtype=np.complex128)
            state[0] = 1.0 + 0.0j
            for op in self.operations:
                if op[0] in {"cx", "cz", "swap"}:
                    self._apply_two(state, op[0], op[1], op[2])
                else:
                    self._apply_single(state, op[0], op[1], op[2:])
            state.flags.writeable = False
            self._state = state
        return self._state

    def probabilities(self, *, max_states: int = 65536) -> dict[str, float]:
        \"\"\"Return sparse basis probabilities, refusing huge Python dictionaries.\"\"\"
        if not isinstance(max_states, int) or max_states < 1:
            raise ValueError(\"max_states must be a positive integer\")
        state = self.statevector()
        probs = np.abs(state) ** 2
        nonzero = np.flatnonzero(probs > 1e-15)
        if nonzero.size > max_states:
            raise ValueError(
                f\"{nonzero.size} non-zero basis states exceed max_states={max_states}; \"
                \"use measure() or inspect statevector() instead\"
            )
        return {
            format(int(i), f\"0{self.num_qubits}b\")[::-1]: float(probs[i])
            for i in nonzero
        }

    def measure(self, *, shots: int = 1024, seed: int | None = None) -> Measurement:
        if not isinstance(shots, int) or shots < 1:
            raise ValueError("shots must be positive")
        probs = np.abs(self.statevector()) ** 2
        rng = np.random.default_rng(seed)
        draws = rng.choice(probs.size, size=shots, p=probs)
        bitstrings = [format(int(i), f"0{self.num_qubits}b")[::-1] for i in draws]
        return Measurement(dict(sorted(Counter(bitstrings).items())), shots)

    def draw(self) -> str:
        labels = []
        for op in self.operations:
            if op[0] in {"cx", "cz", "swap"}:
                labels.append(f"{op[0].upper()} q{op[1]},q{op[2]}")
            elif len(op) > 2:
                labels.append(f"{op[0].upper()}({op[2]:.4g}) q{op[1]}")
            else:
                labels.append(f"{op[0].upper()} q{op[1]}")
        return " | ".join(labels) if labels else "(empty circuit)"
