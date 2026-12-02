import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum"
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("mfq_quantum_lab", ROOT / "quantum_lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

class QuantumLabFactoryTests(unittest.TestCase):
    def test_explicit_python_backend(self):
        qc = lab.create_circuit(2, backend="python")
        self.assertEqual(qc.probabilities(), {"00": 1.0})

    def test_invalid_backend(self):
        with self.assertRaises(ValueError):
            lab.create_circuit(2, backend="gpu")

    def test_python_limit_is_fail_closed(self):
        with self.assertRaises(ValueError):
            lab.create_circuit(13, backend="python")

    def test_auto_selects_numpy_when_installed(self):
        if lab.NumpyQuantumCircuit is None:
            self.skipTest("NumPy optional dependency is not installed")
        qc = lab.create_circuit(13, backend="auto")
        self.assertIsInstance(qc, lab.NumpyQuantumCircuit)

    def test_numpy_backend_respects_memory_guard(self):
        if lab.NumpyQuantumCircuit is None:
            self.skipTest("NumPy optional dependency is not installed")
        with self.assertRaises(MemoryError):
            lab.create_circuit(22, backend="numpy", max_qubits=22)

if __name__ == "__main__":
    unittest.main()
