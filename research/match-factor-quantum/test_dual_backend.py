"""Tests for sequential NumPy/Python state-vector cross-validation."""
import math
import unittest

from dual_backend import simulate_dual_backend


class DualBackendTests(unittest.TestCase):
    def assert_match(self, qubits, gates):
        result = simulate_dual_backend(qubits, gates, shots=128, seed=7)
        self.assertEqual(result["status"], "MATCH")
        self.assertTrue(result["comparison"]["complete_distribution"])
        self.assertEqual(result["comparison"]["states_compared"], 1 << qubits)
        self.assertLessEqual(result["comparison"]["max_probability_absolute_delta"], 1e-9)
        self.assertLessEqual(result["comparison"]["state_norm_absolute_delta"], 1e-9)
        self.assertFalse(result["hardware_qpu"])
        self.assertFalse(result["quantum_advantage_claimed"])
        return {row["state"]: row["probability"] for row in result["probabilities"]}

    def test_hadamard_distribution(self):
        probs = self.assert_match(1, [{"gate": "H", "target": 0}])
        self.assertAlmostEqual(probs["0"], 0.5, places=10)
        self.assertAlmostEqual(probs["1"], 0.5, places=10)

    def test_bell_state_distribution(self):
        probs = self.assert_match(2, [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
        ])
        self.assertAlmostEqual(probs["00"], 0.5, places=10)
        self.assertAlmostEqual(probs["11"], 0.5, places=10)
        self.assertNotIn("01", probs)
        self.assertNotIn("10", probs)

    def test_rotation_and_two_qubit_gates(self):
        self.assert_match(2, [
            {"gate": "RY", "target": 1, "theta": math.pi / 3},
            {"gate": "RX", "target": 0, "theta": math.pi / 5},
            {"gate": "CZ", "control": 0, "target": 1},
            {"gate": "SWAP", "target": 0, "other": 1},
            {"gate": "RZ", "target": 1, "theta": math.pi / 7},
        ])

    def test_compares_probabilities_below_display_threshold(self):
        # The |1> probability is about 2.5e-17: too small for the public
        # display list, but it must still be present in internal validation.
        self.assert_match(1, [{"gate": "RY", "target": 0, "theta": 1e-8}])

    def test_rejects_out_of_range_qubit_count(self):
        for qubits in (0, 11, True):
            with self.subTest(qubits=qubits):
                with self.assertRaises(ValueError):
                    simulate_dual_backend(qubits, [])

    def test_multi_controlled_z(self):
        probs = self.assert_match(4, [
            {"gate": "H", "target": 0},
            {"gate": "H", "target": 1},
            {"gate": "H", "target": 2},
            {"gate": "H", "target": 3},
            {"gate": "MCZ", "controls": [0, 1, 2, 3]},
        ])
        self.assertAlmostEqual(probs["1111"], 1 / 16, places=10)

    def test_ten_qubit_cross_validation(self):
        result = simulate_dual_backend(10, [{"gate": "H", "target": q} for q in range(10)], shots=32, seed=3)
        self.assertEqual(result["status"], "MATCH")
        self.assertEqual(result["comparison"]["states_compared"], 1024)

    def test_empty_circuit(self):
        probs = self.assert_match(3, [])
        self.assertEqual(probs, {"000": 1.0})


if __name__ == "__main__":
    unittest.main()
