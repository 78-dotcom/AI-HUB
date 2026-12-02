import json
import os
import subprocess
import sys
import unittest

from quantum_optimizer import (
    build_qubo,
    exact_solve,
    qubo_energy,
    simulated_annealing,
)


class SimulatedAnnealingReproducibilityTests(unittest.TestCase):
    def test_same_seed_is_independent_of_python_hash_seed(self):
        script = """
import json
from quantum_optimizer import build_qubo, simulated_annealing
candidates = [
    {"id": "candidate-A", "ev": 0.13, "variance": 0.04,
     "correlations": {"candidate-B": 0.8, "candidate-C": -0.2}},
    {"id": "candidate-B", "ev": 0.11, "variance": 0.02,
     "correlations": {"candidate-C": 0.6}},
    {"id": "candidate-C", "ev": 0.09, "variance": 0.05},
    {"id": "candidate-D", "ev": 0.16, "variance": 0.08},
    {"id": "candidate-E", "ev": 0.07, "variance": 0.01},
]
qubo, offset = build_qubo(candidates, max_picks=2)
result = simulated_annealing(
    qubo, offset, [c["id"] for c in candidates],
    max_picks=2, reads=12, sweeps=80, seed=7802,
)
print(json.dumps(result, sort_keys=True))
"""
        outputs = []
        for hash_seed in ("1", "987654"):
            env = dict(os.environ)
            env["PYTHONHASHSEED"] = hash_seed
            outputs.append(subprocess.check_output(
                [sys.executable, "-c", script],
                cwd=os.path.dirname(__file__),
                env=env,
                text=True,
            ).strip())
        self.assertEqual(json.loads(outputs[0]), json.loads(outputs[1]))


class OptimizerQualityTests(unittest.TestCase):
    def setUp(self):
        self.candidates = [
            {"id": "A", "ev": 0.15, "variance": 0.04,
             "correlations": {"B": 0.85, "C": -0.25}},
            {"id": "B", "ev": 0.13, "variance": 0.03,
             "correlations": {"C": 0.50}},
            {"id": "C", "ev": 0.10, "variance": 0.02},
            {"id": "D", "ev": 0.08, "variance": 0.01},
            {"id": "E", "ev": 0.06, "variance": 0.05},
        ]
        self.ids = [row["id"] for row in self.candidates]
        self.qubo, self.offset = build_qubo(self.candidates, max_picks=2)

    def test_exact_solver_returns_required_cardinality_and_energy(self):
        result = exact_solve(self.qubo, self.offset, self.ids, max_picks=2)
        self.assertEqual(len(result["selected"]), 2)
        self.assertAlmostEqual(
            result["energy"],
            qubo_energy(
                {cid: int(cid in result["selected"]) for cid in self.ids},
                self.qubo,
                self.offset,
            ),
        )

    def test_global_qubo_minimum_respects_exact_cardinality(self):
        samples = []
        for mask in range(1 << len(self.ids)):
            sample = {
                cid: (mask >> index) & 1
                for index, cid in enumerate(self.ids)
            }
            samples.append((qubo_energy(sample, self.qubo, self.offset), sample))
        minimum = min(samples, key=lambda row: row[0])
        self.assertEqual(sum(minimum[1].values()), 2)

    def test_annealer_is_feasible_and_not_better_than_exact_reference(self):
        exact = exact_solve(self.qubo, self.offset, self.ids, max_picks=2)
        heuristic = simulated_annealing(
            self.qubo, self.offset, self.ids,
            max_picks=2, reads=40, sweeps=250, seed=7802,
        )
        self.assertEqual(len(heuristic["selected"]), 2)
        self.assertGreaterEqual(heuristic["energy"] + 1e-10, exact["energy"])


if __name__ == "__main__":
    unittest.main()
