import importlib.util
from pathlib import Path
import unittest
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum"
sys.path.insert(0, str(ROOT))
SPEC = importlib.util.spec_from_file_location("mfq_verified_backtest", ROOT / "verified_backtest.py")
backtest = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(backtest)

import prediction_gate as gate


def history(keys):
    return {"participants": {
        key: {"sample_size": 20, "history_stale": False, "model_ready": True,
              "ready_for_prediction": True, "missing_model_stats": [],
              "last_games": [
                  {"canonical_entity_key": key, "independent_owner_count": 2,
                   "corroborating_sources": ["feed-a", "feed-b"]}
                  for _ in range(20)
              ]}
        for key in keys
    }}


def evidence(value="confirmed", checked="2026-12-01T10:00:00Z"):
    return {"verified": True, "value": value, "checked_at_utc": checked,
            "independent_owner_ids": ["owner-a", "owner-b"],
            "source_ids": ["source-a", "source-b"]}


def fixture(day, actual="home", checks=None):
    return {
        "event_id": f"NBA:2026-12-{day:02d}:ALPHA:BETA",
        "sport": "NBA", "market": "moneyline",
        "kickoff_utc": f"2026-12-{day:02d}T19:00:00Z",
        "entity_keys": ["NBA:TEAM:ALPHA", "NBA:TEAM:BETA"],
        "pre_event_checks": checks or {
            "starting_lineups": evidence(), "injuries": evidence("clear")
        },
        "actual": actual,
        "actual_evidence": {
            "verified": True,
            "value": actual,
            "checked_at_utc": f"2026-12-{day:02d}T23:00:00Z",
            "independent_owner_ids": ["official-owner-a", "official-owner-b"],
            "source_ids": ["settlement-source-a", "settlement-source-b"],
        },
    }


class VerifiedBacktestTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def engine(**kwargs):
            self.calls.append(kwargs)
            return {"probabilities": {"home": 0.7, "away": 0.3}}
        self.engine = engine

    def test_walk_forward_sorts_fixtures_and_scores_only_gated_predictions(self):
        def loader(sport, before, keys):
            return history(keys)
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            result = backtest.evaluate_verified_walk_forward(
                [fixture(12), fixture(10, actual="away")], engine=self.engine
            )
        self.assertEqual([call["target_kickoff_utc"] for call in self.calls],
                         ["2026-12-10T19:00:00+00:00", "2026-12-12T19:00:00+00:00"])
        self.assertEqual(result["fixtures_scored"], 2)
        self.assertEqual(result["fixtures_blocked"], 0)
        self.assertAlmostEqual(result["mean_brier_score"], 0.58, places=6)
        self.assertEqual(result["accuracy"], 0.5)

    def test_missing_target_checks_are_reported_as_blocked_not_scored(self):
        checks = {"starting_lineups": evidence()}
        def loader(sport, before, keys):
            return history(keys)
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            result = backtest.evaluate_verified_walk_forward(
                [fixture(10, checks=checks)], engine=self.engine
            )
        self.assertEqual(result["fixtures_scored"], 0)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])
        self.assertEqual(result["coverage"], 0.0)

    def test_single_owner_or_pre_kickoff_settlement_is_not_scored(self):
        item = fixture(10)
        item["actual_evidence"]["independent_owner_ids"] = ["official-owner-a", "official-owner-a"]
        result = backtest.evaluate_verified_walk_forward([item], engine=self.engine)
        self.assertEqual(result["fixtures_scored"], 0)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])

        item = fixture(10)
        item["actual_evidence"]["checked_at_utc"] = "2026-12-10T18:59:59Z"
        result = backtest.evaluate_verified_walk_forward([item], engine=self.engine)
        self.assertEqual(result["fixtures_scored"], 0)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])

    def test_short_verified_history_is_reported_as_blocked(self):
        def loader(sport, before, keys):
            data = history(keys)
            data["participants"][keys[0]]["sample_size"] = 19
            return data
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            result = backtest.evaluate_verified_walk_forward([fixture(10)], engine=self.engine)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])

    def test_actual_result_is_not_passed_to_prediction_engine(self):
        def loader(sport, before, keys):
            return history(keys)
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            backtest.evaluate_verified_walk_forward([fixture(10)], engine=self.engine)
        self.assertTrue(self.calls)
        self.assertTrue(all("actual" not in call for call in self.calls))

    def test_rejects_bad_probabilities(self):
        def loader(sport, before, keys):
            return history(keys)
        def bad_engine(**kwargs):
            return {"probabilities": {"home": 0.8, "away": 0.8}}
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            with self.assertRaisesRegex(ValueError, "sum to 1"):
                backtest.evaluate_verified_walk_forward([fixture(10)], engine=bad_engine)

    def test_rejects_duplicate_fixture_identity(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            backtest.evaluate_verified_walk_forward([fixture(10), fixture(10)], engine=self.engine)

    def test_rejects_naive_kickoff_and_invalid_actual(self):
        item = fixture(10)
        item["kickoff_utc"] = "2026-12-10T19:00:00"
        with self.assertRaises(ValueError):
            backtest.evaluate_verified_walk_forward([item], engine=self.engine)
        item = fixture(10, actual="draw")
        def loader(sport, before, keys):
            return history(keys)
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            with self.assertRaisesRegex(ValueError, "Actual outcome"):
                backtest.evaluate_verified_walk_forward([item], engine=self.engine)


if __name__ == "__main__":
    unittest.main()
