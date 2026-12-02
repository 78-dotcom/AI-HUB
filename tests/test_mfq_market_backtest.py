import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "market_backtest.py"
spec = importlib.util.spec_from_file_location("mfq_market_backtest", MODULE)
bt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt)


class MarketBacktestTests(unittest.TestCase):
    def row(self, event="a", sport="NBA", market="moneyline",
            probs='{"home":0.6,"away":0.4}', actual="home",
            odds='{"home":1.7,"away":2.3}',
            pred="2026-01-01T10:00:00Z", kickoff="2026-01-01T11:00:00Z",
            model="baseline", version="1.0"):
        return {
            "event_id": event, "sport": sport, "market": market,
            "prediction_time_utc": pred, "kickoff_utc": kickoff,
            "probabilities_json": probs, "odds_json": odds, "actual": actual,
            "model_name": model, "model_version": version,
        }

    def test_binary_market_and_no_vig_comparison(self):
        result = bt.evaluate([self.row()])
        self.assertEqual(result["n"], 1)
        self.assertEqual(result["overall"]["accuracy"], 1.0)
        self.assertEqual(result["overall"]["market_comparison_n"], 1)
        self.assertIn("NBA::moneyline::baseline@1.0", result["by_sport_market_model"])

    def test_three_way_football_market(self):
        row = self.row(sport="FOOTBALL", market="1X2",
                       probs='{"home":0.5,"draw":0.25,"away":0.25}',
                       odds='{"home":1.9,"draw":3.5,"away":4.0}')
        result = bt.evaluate([row])
        self.assertEqual(result["overall"]["n"], 1)
        self.assertIsNotNone(result["overall"]["market_no_vig_brier"])

    def test_baseline_and_hybrid_can_be_compared_on_same_event(self):
        rows = [self.row(model="baseline", version="1.0"),
                self.row(model="hybrid", version="1.0",
                         probs='{"home":0.55,"away":0.45}')]
        result = bt.evaluate(rows)
        self.assertEqual(result["n"], 2)
        self.assertEqual(len(result["by_sport_market_model"]), 2)

    def test_duplicate_event_market_and_model_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            bt.evaluate([self.row(), self.row()])

    def test_prediction_at_or_after_kickoff_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Data leakage"):
            bt.evaluate([self.row(pred="2026-01-01T11:00:00Z")])

    def test_probabilities_must_sum_to_one(self):
        with self.assertRaisesRegex(ValueError, "sum to 1"):
            bt.evaluate([self.row(probs='{"home":0.7,"away":0.4}')])

    def test_actual_must_be_a_possible_outcome(self):
        with self.assertRaisesRegex(ValueError, "absent from probabilities"):
            bt.evaluate([self.row(actual="draw")])

    def test_market_odds_must_cover_all_outcomes(self):
        with self.assertRaisesRegex(ValueError, "exactly the model outcome keys"):
            bt.evaluate([self.row(odds='{"home":1.7}')])

    def test_timezone_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "timezone"):
            bt.evaluate([self.row(pred="2026-01-01T10:00:00")])


if __name__ == "__main__":
    unittest.main()
