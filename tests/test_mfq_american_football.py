import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "american_football.py"
spec = importlib.util.spec_from_file_location("mfq_american_football", MODULE)
af = importlib.util.module_from_spec(spec)
spec.loader.exec_module(af)


class AmericanFootballTests(unittest.TestCase):
    def _run(self, **overrides):
        inputs = dict(
            home_safeties=0.05, home_field_goals=1.8, home_touchdowns=2.2,
            away_safeties=0.04, away_field_goals=1.6, away_touchdowns=1.9,
            iterations=2500, seed=17, league="NFL",
        )
        inputs.update(overrides)
        return af.simulate_american_football(**inputs)

    def test_probabilities_sum_to_one(self):
        result = self._run()
        self.assertAlmostEqual(
            result["probabilities"]["home_win"] + result["probabilities"]["away_win"],
            1.0, places=5,
        )

    def test_reproducible_for_fixed_seed(self):
        self.assertEqual(self._run(), self._run())

    def test_league_is_explicit(self):
        self.assertEqual(self._run(league="NCAA")["league"], "NCAA")

    def test_rejects_negative_event_rate(self):
        with self.assertRaises(ValueError):
            self._run(home_touchdowns=-0.1)

    def test_rejects_invalid_pat_probability(self):
        with self.assertRaises(ValueError):
            self._run(home_pat_success=1.1)

    def test_rejects_unknown_league(self):
        with self.assertRaises(ValueError):
            self._run(league="COLLEGE_PRO")

    def test_zero_event_rates_produce_zero_scores(self):
        result = af.simulate_american_football(
            0, 0, 0, 0, 0, 0, iterations=20, seed=2
        )
        self.assertEqual(result["total_points"]["mean"], 0)


if __name__ == "__main__":
    unittest.main()
