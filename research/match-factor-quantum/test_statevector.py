import unittest

from statevector import simulate_circuit


class StateVectorTests(unittest.TestCase):
    def test_hadamard_is_uniform(self):
        result = simulate_circuit(1, [{"gate": "H", "target": 0}], shots=2000, seed=7)
        probs = {row["state"]: row["probability"] for row in result["probabilities"]}
        self.assertAlmostEqual(probs["0"], 0.5, places=10)
        self.assertAlmostEqual(probs["1"], 0.5, places=10)

    def test_bell_state(self):
        result = simulate_circuit(2, [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
        ], shots=1000, seed=11)
        self.assertEqual(set(result["counts"]), {"00", "11"})
        probs = {row["state"]: row["probability"] for row in result["probabilities"]}
        self.assertAlmostEqual(probs["00"], 0.5, places=10)
        self.assertAlmostEqual(probs["11"], 0.5, places=10)

    def test_x_then_x_returns_zero(self):
        result = simulate_circuit(1, [
            {"gate": "X", "target": 0},
            {"gate": "X", "target": 0},
        ], shots=20)
        self.assertEqual(result["counts"], {"0": 20})

    def test_ry_pi_flips_zero_to_one(self):
        import math
        result = simulate_circuit(1, [
            {"gate": "RY", "target": 0, "theta": math.pi},
        ], shots=20)
        self.assertEqual(result["counts"], {"1": 20})

    def test_rotation_requires_numeric_angle(self):
        with self.assertRaises(ValueError):
            simulate_circuit(1, [{"gate": "RX", "target": 0, "theta": "bad"}])

    def test_swap(self):
        result = simulate_circuit(2, [
            {"gate": "X", "target": 0},
            {"gate": "SWAP", "target": 0, "other": 1},
        ], shots=20)
        self.assertEqual(result["counts"], {"10": 20})

    def test_cz_phase_preserves_probabilities(self):
        result = simulate_circuit(2, [
            {"gate": "H", "target": 0},
            {"gate": "H", "target": 1},
            {"gate": "CZ", "control": 0, "target": 1},
        ], shots=2000)
        self.assertEqual(set(result["counts"]), {"00", "01", "10", "11"})

    def test_invalid_qubit_rejected(self):
        with self.assertRaises(ValueError):
            simulate_circuit(2, [{"gate": "H", "target": 2}])

    def test_memory_limit_rejected(self):
        with self.assertRaises(ValueError):
            simulate_circuit(21, [])

    def test_unknown_gate_rejected(self):
        with self.assertRaises(ValueError):
            simulate_circuit(1, [{"gate": "MAGIC", "target": 0}])


    def test_cpu_work_budget_rejected(self):
        with self.assertRaises(ValueError):
            simulate_circuit(20, [{"gate": "H", "target": 0}] * 25)


    def test_numpy_backend_matches_python_bell_probabilities(self):
        try:
            import numpy  # noqa: F401
            from statevector import simulate_circuit
        except ImportError:
            self.skipTest("NumPy is not installed")
        gates = [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
        ]
        fast = simulate_circuit(2, gates, shots=512, seed=19, backend="numpy")
        safe = simulate_circuit(2, gates, shots=512, seed=19, backend="python")
        fast_probs = {row["state"]: row["probability"] for row in fast["probabilities"]}
        safe_probs = {row["state"]: row["probability"] for row in safe["probabilities"]}
        self.assertEqual(fast_probs, safe_probs)
        self.assertEqual(fast["backend"], "numpy")
        self.assertEqual(sum(fast["counts"].values()), 512)
        repeated = simulate_circuit(2, gates, shots=512, seed=19, backend="numpy")
        self.assertEqual(fast["counts"], repeated["counts"])

    def test_numpy_backend_rotations_and_swap(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest("NumPy is not installed")
        import math
        from statevector import simulate_circuit
        result = simulate_circuit(2, [
            {"gate": "X", "target": 0},
            {"gate": "SWAP", "target": 0, "other": 1},
            {"gate": "RY", "target": 1, "theta": math.pi},
        ], shots=16, backend="numpy")
        self.assertEqual(result["counts"], {"00": 16})

if __name__ == "__main__":
    unittest.main()
