# MFQ Quantum Mini

A compact classical statevector simulator for ideal quantum circuits. It has two engines:
- **Pure Python**: dependency-free fallback, conservative 12-qubit default.
- **NumPy**: vectorized CPU backend with a pre-allocation memory guard.

Neither engine is quantum hardware; both simulate quantum states on an ordinary classical CPU.

## Pure-Python quick start
~~~python
import sys
sys.path.insert(0, "research/match-factor-quantum")
from quantum_mini import QuantumCircuit

qc = QuantumCircuit(2).h(0).cx(0, 1)
print(qc.draw())
print(qc.probabilities())
print(qc.measure(shots=2000, seed=42).counts)
~~~

## NumPy engine: more capacity
Install the optional dependency:
~~~bash
python -m pip install -r requirements-quantum-mini-numpy.txt
~~~

Example:
~~~python
import sys
sys.path.insert(0, "research/match-factor-quantum")
from quantum_mini_numpy import NumpyQuantumCircuit

# Default profile: up to 20 qubits, with a 512 MiB estimated peak-memory budget.
qc = NumpyQuantumCircuit(20)
print(qc.estimated_peak_memory_mb)
print(qc.probabilities())
~~~

The NumPy engine uses complex128 amplitudes and vectorized gate operations.
statevector() returns a read-only NumPy view to avoid an unnecessary full-size copy. The probabilities() helper refuses to materialize more than 65,536 non-zero outcomes by default, because a large Python dictionary can consume far more RAM than the raw statevector; use measure() for sampled output or statevector() for direct array access.

## Power profiles and memory guard

The guard uses a deliberately conservative estimate of 96 bytes per basis state
(amplitude plus temporary/indexing headroom). This is an estimate, not a guarantee
of available system RAM; other processes and the Python runtime also need memory.

| Qubits | Statevector alone | Estimated peak |
|---:|---:|---:|
| 20 | 16 MiB | 96 MiB |
| 21 | 32 MiB | 192 MiB |
| 22 | 64 MiB | 384 MiB |
| 23 | 128 MiB | 768 MiB |
| 24 | 256 MiB | 1,536 MiB |
| 26 | 1 GiB | 6 GiB |
| 28 | 4 GiB | 24 GiB |
| 30 | 16 GiB | 96 GiB |

Recommended starting point is 20 qubits. The default 512 MiB guard allows 22 qubits
if requested with max_qubits=24. For example, NumpyQuantumCircuit(22, max_qubits=24). A 24-qubit circuit requires an explicitly larger memory
budget (at least 1.5 GiB by this estimate); do not use that setting on a server
unless its RAM and other workloads have been checked. 26+ qubits are not a
sensible full-statevector target for a small web service.

Example of an explicit larger profile:
~~~python
qc = NumpyQuantumCircuit(24, max_qubits=24, memory_budget_mb=2048)
~~~

The memory budget is a user-configured ceiling for the simulator's estimate, not
an automatic reading of host RAM. The simulator rejects requests whose estimate
exceeds that ceiling before allocating the statevector. Even a passing estimate
cannot prevent an OS-level out-of-memory condition if the host is already busy.

## Gates and behavior
- Single-qubit: X, Y, Z, H, S, T, RX, RY, RZ.
- Two-qubit: CX/CNOT, CZ, SWAP.
- Exact statevector amplitudes and basis probabilities.
- Reproducible shot-based measurements with a seed.
- Qubit 0 is the least-significant bit; displayed bitstrings put q0 first.

## Tests
~~~bash
python -m unittest tests.test_mfq_quantum_mini -v
python -m unittest tests.test_mfq_quantum_mini_numpy -v
~~~

The NumPy-specific workflow installs the optional dependency and runs its tests on
GitHub Actions. The pure-Python fallback remains usable without NumPy.

## Scope and limitations
Statevector size grows exponentially as 2^n. More qubits do not automatically
make sports predictions more accurate or provide quantum advantage. This is a
classical circuit simulator for algorithm research and reproducible experiments,
not a physical quantum computer or a match-prediction model.
