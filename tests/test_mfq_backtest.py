import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "backtest.py"
spec = importlib.util.spec_from_file_location("mfq_backtest", MODULE)
bt = importlib.util.module_from_spec(spec); spec.loader.exec_module(bt)

class BacktestTests(unittest.TestCase):
    def row(self, event="a", pred="2026-01-01T10:00:00Z", kickoff="2026-01-01T11:00:00Z",
            ph="0.6", pd="0.2", pa="0.2", actual="home"):
        return {"event_id":event,"prediction_time_utc":pred,"kickoff_utc":kickoff,
                "p_home":ph,"p_draw":pd,"p_away":pa,"actual":actual}

    def test_metrics_and_uniform_baseline(self):
        result = bt.evaluate([self.row()])
        self.assertEqual(result["n"], 1)
        self.assertEqual(result["accuracy"], 1.0)
        self.assertLess(result["log_loss"], result["uniform_baseline_log_loss"])

    def test_rejects_prediction_after_kickoff(self):
        with self.assertRaisesRegex(ValueError, "Data leakage"):
            bt.evaluate([self.row(pred="2026-01-01T11:00:00Z")])

    def test_normalizes_probabilities(self):
        row = self.row(ph="0.3", pd="0.1", pa="0.1")
        probs = bt.validate_prediction_rows([row])[0]["probabilities"]
        self.assertAlmostEqual(sum(probs.values()), 1.0)
        self.assertAlmostEqual(probs["home"], 0.6)

    def test_rejects_invalid_actual(self):
        with self.assertRaises(ValueError):
            bt.evaluate([self.row(actual="unknown")])

    def test_no_vig_market(self):
        result = bt.remove_overround({"home":2.0,"draw":3.5,"away":4.0})
        self.assertGreater(result["overround"], 0)
        self.assertAlmostEqual(sum(result["no_vig_probability"].values()), 1.0)

    def test_chronological_order(self):
        rows = [self.row(event="later",pred="2026-01-02T10:00:00Z",kickoff="2026-01-02T11:00:00Z"),
                self.row(event="earlier")]
        result = bt.evaluate(rows)
        self.assertEqual(result["period_utc"]["from"], "2026-01-01T11:00:00+00:00")

if __name__ == "__main__":
    unittest.main()
