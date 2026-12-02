# MFQ Quantum Mini

A compact, dependency-free **classical statevector simulator** for small ideal quantum circuits, built as the local quantum sandbox for Match-Factor Quantum.

## Features
- Configurable small registers (default maximum: 12 qubits).
- Single-qubit gates: X, Y, Z, H, S, T, RX, RY, RZ.
- Two-qubit gates: CNOT/CX, CZ, SWAP.
- Exact statevector amplitudes and basis probabilities.
- Reproducible shot-based measurements with a seed.
- Circuit text rendering; Python standard library only.

## Quick start
~~~python
from research.match_factor_quantum.quantum_mini import QuantumCircuit

# Bell pair: (|00> + |11>) / sqrt(2)
qc = QuantumCircuit(2).h(0).cx(0, 1)
print(qc.draw())
print(qc.probabilities())
print(qc.measure(shots=2000, seed=42).counts)
~~~

Qubit 0 is the least-significant bit. Returned bitstrings display q0 first.

## Tests
~~~bash
python -m unittest tests.test_mfq_quantum_mini -v
~~~

## Resource limits and scope
A statevector stores 2^n complex amplitudes, so memory and runtime grow exponentially. The default cap is 12 qubits; callers may raise max_qubits deliberately after considering available RAM.

This runs on ordinary classical CPU/RAM. It does not create physical qubits, access a QPU, or provide quantum advantage. It is a local environment for building and testing circuits before comparing them with classical algorithms.
