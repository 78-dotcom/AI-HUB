import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "mlb.py"
spec = importlib.util.spec_from_file_location("mfq_mlb", MODULE)
mlb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mlb)


class MLBModelTests(unittest.TestCase):
    def _run(self, **overrides):
        inputs = dict(
            home_runs_vs_opponent_starter=2.2, home_runs_vs_opponent_bullpen=1.1,
            away_runs_vs_opponent_starter=2.5, away_runs_vs_opponent_bullpen=1.2,
            iterations=2500, seed=19,
        )
        inputs.update(overrides)
        return mlb.simulate_mlb(**inputs)

    def test_probabilities_sum_to_one(self):
        result = self._run()
        self.assertAlmostEqual(
            result["probabilities"]["home_win"] + result["probabilities"]["away_win"],
            1.0, places=5,
        )

    def test_reproducible_for_fixed_seed(self):
        self.assertEqual(self._run(), self._run())

    def test_starter_and_bullpen_are_reported_as_input_contract(self):
        result = self._run()
        self.assertEqual(result["sport"], "MLB")
        self.assertEqual(result["innings_basis"], 9)

    def test_zero_nine_inning_runs_can_be_modeled(self):
        result = mlb.simulate_mlb(
            0, 0, 0, 0, iterations=50, seed=4
        )
        self.assertAlmostEqual(
            result["probabilities"]["home_win"] + result["probabilities"]["away_win"],
            1.0, places=5,
        )

    def test_extra_inning_away_lead_is_preserved_after_bottom_half(self):
        with patch.object(mlb, "_poisson", side_effect=[2, 1]):
            home, away, winner = mlb._play_extra_inning(3, 3, 0.5, 0.5, None)
        self.assertEqual((home, away, winner), (4, 5, "away"))

    def test_extra_inning_walkoff_stops_at_one_run_lead(self):
        with patch.object(mlb, "_poisson", side_effect=[0, 5]):
            home, away, winner = mlb._play_extra_inning(3, 3, 0.5, 0.5, None)
        self.assertEqual((home, away, winner), (4, 3, "home"))

    def test_extra_inning_tie_continues_to_next_inning(self):
        with patch.object(mlb, "_poisson", side_effect=[1, 1]):
            home, away, winner = mlb._play_extra_inning(3, 3, 0.5, 0.5, None)
        self.assertEqual((home, away, winner), (4, 4, None))

    def test_rejects_negative_run_mean(self):
        with self.assertRaises(ValueError):
            self._run(home_runs_vs_opponent_starter=-0.1)

    def test_rejects_zero_extra_inning_rate(self):
        with self.assertRaises(ValueError):
            self._run(home_extra_inning_runs_per_inning=0)

    def test_rejects_invalid_dispersion(self):
        with self.assertRaises(ValueError):
            self._run(dispersion_shape=0)

    def test_rejects_zero_iterations(self):
        with self.assertRaises(ValueError):
            self._run(iterations=0)


if __name__ == "__main__":
    unittest.main()
