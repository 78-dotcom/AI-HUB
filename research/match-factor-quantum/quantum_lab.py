"""MFQ Quantum Lab backend selector.

Selects the vectorized NumPy engine when available and falls back to the
small dependency-free engine for registers of at most 12 qubits.
"""
from __future__ import annotations

from quantum_mini import QuantumCircuit as PythonQuantumCircuit

try:
    from quantum_mini_numpy import NumpyQuantumCircuit
except ImportError:
    NumpyQuantumCircuit = None

DEFAULT_MEMORY_BUDGET_MB = 256
PYTHON_MAX_QUBITS = 12
NUMPY_MAX_QUBITS = 20


def create_circuit(
    num_qubits: int,
    *,
    backend: str = "auto",
    memory_budget_mb: int = DEFAULT_MEMORY_BUDGET_MB,
    max_qubits: int = NUMPY_MAX_QUBITS,
):
    """Create a circuit using auto, python, or numpy backend.

    Auto prefers NumPy when installed. Without NumPy it falls back to pure
    Python only up to 12 qubits; it never silently downgrades a larger request.
    """
    if backend not in {"auto", "python", "numpy"}:
        raise ValueError("backend must be 'auto', 'python', or 'numpy'")
    if not isinstance(num_qubits, int) or num_qubits < 1:
        raise ValueError("num_qubits must be a positive integer")

    if backend == "python":
        if num_qubits > PYTHON_MAX_QUBITS:
            raise ValueError(
                f"pure-Python backend is limited to {PYTHON_MAX_QUBITS} qubits"
            )
        return PythonQuantumCircuit(num_qubits)

    if NumpyQuantumCircuit is not None:
        return NumpyQuantumCircuit(
            num_qubits,
            max_qubits=max_qubits,
            memory_budget_mb=memory_budget_mb,
        )

    if backend == "numpy":
        raise RuntimeError(
            "NumPy backend is not installed; install requirements-quantum-mini-numpy.txt"
        )
    if num_qubits > PYTHON_MAX_QUBITS:
        raise RuntimeError(
            "NumPy is unavailable and this circuit exceeds the 12-qubit "
            "pure-Python fallback limit"
        )
    return PythonQuantumCircuit(num_qubits)
