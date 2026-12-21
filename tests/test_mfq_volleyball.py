import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "volleyball.py"
spec = importlib.util.spec_from_file_location("mfq_volleyball", MODULE)
volleyball = importlib.util.module_from_spec(spec)
spec.loader.exec_module(volleyball)


class VolleyballModelTests(unittest.TestCase):
    def _run(self, **overrides):
        inputs = dict(
            team1_serve_rally_win=0.62,
            team1_receive_rally_win=0.43,
            best_of=5, iterations=1500, seed=23,
        )
        inputs.update(overrides)
        return volleyball.simulate_volleyball(**inputs)

    def test_probabilities_sum_to_one(self):
        result = self._run()
        self.assertAlmostEqual(
            result["probabilities"]["team1_win"] + result["probabilities"]["team2_win"],
            1.0, places=5,
        )

    def test_reproducible_for_fixed_seed(self):
        self.assertEqual(self._run(), self._run())

    def test_best_of_three_supported(self):
        self.assertEqual(self._run(best_of=3)["best_of"], 3)

    def test_set_score_distribution_sums_to_one(self):
        result = self._run()
        self.assertAlmostEqual(sum(result["set_score_distribution"].values()), 1.0, places=5)

    def test_invalid_probability_rejected(self):
        with self.assertRaises(ValueError):
            self._run(team1_serve_rally_win=1.0)

    def test_invalid_format_rejected(self):
        with self.assertRaises(ValueError):
            self._run(best_of=7)

    def test_zero_iterations_rejected(self):
        with self.assertRaises(ValueError):
            self._run(iterations=0)


if __name__ == "__main__":
    unittest.main()
