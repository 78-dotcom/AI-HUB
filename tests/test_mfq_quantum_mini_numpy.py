import importlib.util
import math
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "quantum_mini_numpy.py"
spec = importlib.util.spec_from_file_location("mfq_quantum_mini_numpy", MODULE)
qm = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(qm)
except ImportError:
    qm = None

@unittest.skipIf(qm is None, "NumPy optional dependency is not installed")
class NumpyQuantumMiniTests(unittest.TestCase):
    def test_bell_pair_and_measurement(self):
        qc = qm.NumpyQuantumCircuit(2).h(0).cx(0, 1)
        p = qc.probabilities()
        self.assertAlmostEqual(p["00"], .5)
        self.assertAlmostEqual(p["11"], .5)
        self.assertEqual(qc.measure(shots=100, seed=3), qc.measure(shots=100, seed=3))

    def test_single_qubit_gates(self):
        p = qm.NumpyQuantumCircuit(1).ry(0, math.pi / 2).probabilities()
        self.assertAlmostEqual(p["0"], .5)
        self.assertAlmostEqual(p["1"], .5)

    def test_cz_and_swap(self):
        p = qm.NumpyQuantumCircuit(2).x(0).x(1).cz(0, 1).probabilities()
        self.assertEqual(p, {"11": 1.0})
        self.assertEqual(qm.NumpyQuantumCircuit(2).x(0).swap(0, 1).probabilities(), {"01": 1.0})

    def test_dense_probability_output_guard(self):
        qc = qm.NumpyQuantumCircuit(17, max_qubits=20, memory_budget_mb=512)
        for q in range(17):
            qc.h(q)
        with self.assertRaises(ValueError):
            qc.probabilities()
        self.assertEqual(len(qc.measure(shots=8, seed=4).counts), 8)

    def test_memory_guard_before_allocation(self):
        with self.assertRaises(MemoryError):
            qm.NumpyQuantumCircuit(24, max_qubits=24, memory_budget_mb=512)

    def test_render_safe_default_profile(self):
        qc = qm.NumpyQuantumCircuit(20)
        self.assertEqual(qc.memory_budget_mb, 256)
        qc21 = qm.NumpyQuantumCircuit(21, max_qubits=22)
        self.assertLessEqual(qc21.estimated_peak_memory_mb, 256)
        with self.assertRaises(MemoryError):
            qm.NumpyQuantumCircuit(22, max_qubits=22)

    def test_budget_allows_explicit_larger_profile(self):
        qc = qm.NumpyQuantumCircuit(20, max_qubits=24, memory_budget_mb=512)
        self.assertLessEqual(qc.estimated_peak_memory_mb, 512)

if __name__ == "__main__":
    unittest.main()
