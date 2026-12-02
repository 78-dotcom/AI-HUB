import importlib.util
import math
from pathlib import Path
import unittest

MODULE=Path(__file__).resolve().parents[1]/"research"/"match-factor-quantum"/"quantum_mini.py"
spec=importlib.util.spec_from_file_location("mfq_quantum_mini",MODULE)
qm=importlib.util.module_from_spec(spec); spec.loader.exec_module(qm)
QuantumCircuit=qm.QuantumCircuit

class QuantumMiniTests(unittest.TestCase):
    def test_initial_and_x(self):
        self.assertEqual(QuantumCircuit(2).probabilities(), {"00": 1.0})
        self.assertEqual(QuantumCircuit(2).x(0).probabilities(), {"10": 1.0})
    def test_bell_pair(self):
        p = QuantumCircuit(2).h(0).cx(0, 1).probabilities()
        self.assertAlmostEqual(p["00"], .5); self.assertAlmostEqual(p["11"], .5)
        self.assertEqual(len(p), 2)
    def test_seeded_measurement(self):
        q = QuantumCircuit(1).h(0)
        self.assertEqual(q.measure(shots=500, seed=7), q.measure(shots=500, seed=7))
    def test_rotation(self):
        p = QuantumCircuit(1).ry(0, math.pi/2).probabilities()
        self.assertAlmostEqual(p["0"], .5); self.assertAlmostEqual(p["1"], .5)
    def test_cz_interference(self):
        p = QuantumCircuit(2).h(0).h(1).cz(0,1).h(0).h(1).probabilities()
        self.assertAlmostEqual(p["00"], .25)
        self.assertAlmostEqual(p["01"], .25)
        self.assertAlmostEqual(p["10"], .25)
        self.assertAlmostEqual(p["11"], .25)
    def test_validation(self):
        with self.assertRaises(ValueError): QuantumCircuit(13)
        with self.assertRaises(ValueError): QuantumCircuit(2).cx(0,0)
        with self.assertRaises(ValueError): QuantumCircuit(1).h(1)
    def test_swap(self):
        self.assertEqual(QuantumCircuit(2).x(0).swap(0,1).probabilities(), {"01": 1.0})

if __name__ == "__main__": unittest.main()
