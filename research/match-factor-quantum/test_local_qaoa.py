import unittest

from quantum_optimizer import build_qubo, local_qaoa_solve


class LocalQAOATests(unittest.TestCase):
    def test_qaoa_returns_feasible_one_pick(self):
        candidates = [
            {"id": "A", "ev": 0.20, "variance": 0.01},
            {"id": "B", "ev": 0.10, "variance": 0.01},
        ]
        qubo, offset = build_qubo(candidates, max_picks=1)
        result = local_qaoa_solve(
            qubo, offset, ["A", "B"], max_picks=1,
            grid_size=16, shots=5000, seed=7,
        )
        self.assertTrue(result["feasible"])
        self.assertEqual(len(result["selected"]), 1)
        self.assertIn(result["selected"][0], {"A", "B"})
        self.assertFalse(result["hardware_qpu"])
        self.assertEqual(result["backend"], "local_qaoa_statevector")

        self.assertEqual(result["selected"], ["A"])
        self.assertAlmostEqual(result["energy"], -0.1975, places=8)

    def test_qaoa_rejects_oversized_problem(self):
        with self.assertRaises(ValueError):
            local_qaoa_solve({}, 0.0, [str(i) for i in range(13)], 1)


if __name__ == "__main__":
    unittest.main()
