import json
import os
import subprocess
import sys
import unittest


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


if __name__ == "__main__":
    unittest.main()
