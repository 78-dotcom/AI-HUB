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

## Automatic backend selection

Use the Quantum Lab factory to select the best available engine:
~~~python
import sys
sys.path.insert(0, "research/match-factor-quantum")
from quantum_lab import create_circuit

qc = create_circuit(20, backend="auto")
print(type(qc).__name__)
~~~

Auto prefers NumPy when installed. If NumPy is unavailable, it falls back to pure
Python only for circuits of at most 12 qubits; larger requests fail clearly rather
than silently running a slower or unsafe backend. You can force backend="python"
or backend="numpy".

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

# Default profile: up to 20 qubits, with a 256 MiB estimated peak-memory budget.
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

Recommended starting point is 20 qubits. The default 256 MiB guard allows 21 qubits if requested with max_qubits=22.
A 22-qubit circuit has an estimated peak of 384 MiB and exceeds the default
budget. The current AI-HUB Render web service has a 512 MiB memory limit and
already uses some of that for the app/runtime, so do not raise its simulator
budget to 512 MiB: that would leave too little headroom. A 24-qubit circuit
requires an estimated 1.5 GiB and is not suitable for this service. 26+ qubits
are not a sensible full-statevector target for a small web service.

Example of an explicit larger profile:
~~~python
qc = NumpyQuantumCircuit(24, max_qubits=24, memory_budget_mb=2048)  # only on a host with verified spare RAM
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
