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
                  {"canonical_entity_key": key,
                   "primary_source_id": "primary-uuid",
                   "primary_upstream_owner_id": "owner-primary",
                   "primary_rights_approved": True,
                   "control_source_id": "control-uuid",
                   "control_upstream_owner_id": "owner-control",
                   "control_rights_approved": True,
                   "qc_audit_id": "audit-uuid",
                   "qc_status": "pass",
                   "qc_checked_at_utc": "2026-12-01T08:00:00Z",
                   "qc_expires_at_utc": "2026-12-20T08:00:00Z",
                   "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
                   "qc_sample_size": 100,
                   "qc_match_count": 98,
                   "qc_discrepancy_count": 2,
                   "qc_unresolved_material_discrepancies": 0,}
                  for _ in range(20)
              ]}
        for key in keys
    }}


def target_facts(sport, event_key, before, fact_types):
    return [{
        "sport": sport,
        "canonical_event_key": event_key,
        "fact_type": fact_type,
        "fact_value": {"status": "confirmed"},
        "primary_source_id": "primary-uuid",
        "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True,
        "control_source_id": "control-uuid",
        "control_upstream_owner_id": "owner-control",
        "control_rights_approved": True,
        "qc_audit_id": "audit-uuid",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-01T08:00:00Z",
        "qc_expires_at_utc": "2026-12-20T08:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
        "qc_sample_size": 100,
        "qc_match_count": 98,
        "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
        "latest_observed_at_utc": "2026-12-01T10:00:00Z",
    } for fact_type in fact_types]


def fixture(day):
    return {
        "event_id": f"NBA:2026-12-{day:02d}:ALPHA:BETA",
        "canonical_event_key": f"NBA:2026-12-{day:02d}:ALPHA:BETA",
        "sport": "NBA",
        "market": "moneyline",
        "kickoff_utc": f"2026-12-{day:02d}T19:00:00Z",
        "entity_keys": ["NBA:TEAM:ALPHA", "NBA:TEAM:BETA"],
    }


class VerifiedBacktestTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def engine(**kwargs):
            self.calls.append(kwargs)
            return {"probabilities": {"home": 0.7, "away": 0.3}}
        self.engine = engine

    def evaluate(self, fixtures, *, settlement_loader=None, target_loader=None, engine=None):
        settlement_loader = settlement_loader or (
            lambda sport, event, kickoff: {
                "actual": "away" if "2026-12-10" in event else "home"
            }
        )
        target_loader = target_loader or target_facts
        with patch.object(gate, "_load_verified_histories", side_effect=lambda sport, before, keys, as_of: history(keys)), \
             patch.object(gate, "_load_verified_target_facts", side_effect=target_loader), \
             patch.object(backtest, "_load_verified_settlement", side_effect=settlement_loader):
            return backtest.evaluate_verified_walk_forward(fixtures, engine=engine or self.engine)

    def test_walk_forward_sorts_fixtures_and_scores_only_gated_predictions(self):
        result = self.evaluate([fixture(12), fixture(10)])
        self.assertEqual([call["target_kickoff_utc"] for call in self.calls],
                         ["2026-12-10T19:00:00+00:00", "2026-12-12T19:00:00+00:00"])
        self.assertEqual(result["fixtures_scored"], 2)
        self.assertEqual(result["fixtures_blocked"], 0)
        self.assertAlmostEqual(result["mean_brier_score"], 0.58, places=6)
        self.assertEqual(result["accuracy"], 0.5)

    def test_missing_target_facts_are_reported_as_blocked_not_scored(self):
        result = self.evaluate([fixture(10)], target_loader=lambda sport, event, before, types: [])
        self.assertEqual(result["fixtures_scored"], 0)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])
        self.assertEqual(result["coverage"], 0.0)

    def test_missing_verified_settlement_is_not_scored(self):
        result = self.evaluate([fixture(10)], settlement_loader=lambda sport, event, kickoff: None)
        self.assertEqual(result["fixtures_scored"], 0)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(len(self.calls), 1)  # prediction runs before the post-kickoff label lookup

    def test_short_verified_history_is_reported_as_blocked(self):
        def loader(sport, before, keys, as_of):
            data = history(keys)
            data["participants"][keys[0]]["sample_size"] = 19
            return data
        with patch.object(gate, "_load_verified_histories", side_effect=loader), \
             patch.object(gate, "_load_verified_target_facts", side_effect=target_facts), \
             patch.object(backtest, "_load_verified_settlement", return_value={"actual": "home"}):
            result = backtest.evaluate_verified_walk_forward([fixture(10)], engine=self.engine)
        self.assertEqual(result["fixtures_blocked"], 1)
        self.assertEqual(self.calls, [])

    def test_actual_result_is_not_passed_to_prediction_engine(self):
        self.evaluate([fixture(10)])
        self.assertTrue(self.calls)
        self.assertTrue(all("actual" not in call for call in self.calls))

    def test_engine_executes_before_settlement_label_is_loaded(self):
        events = []

        def engine(**kwargs):
            events.append("engine")
            self.calls.append(kwargs)
            return {"probabilities": {"home": 0.7, "away": 0.3}}

        def settlement_loader(sport, event, kickoff):
            events.append("settlement")
            return {"actual": "home"}

        result = self.evaluate(
            [fixture(10)], settlement_loader=settlement_loader, engine=engine
        )
        self.assertEqual(events, ["engine", "settlement"])
        self.assertEqual(result["fixtures_scored"], 1)

    def test_rejects_bad_probabilities(self):
        def bad_engine(**kwargs):
            return {"probabilities": {"home": 0.8, "away": 0.8}}
        with self.assertRaisesRegex(ValueError, "sum to 1"):
            self.evaluate([fixture(10)], engine=bad_engine)

    def test_rejects_duplicate_fixture_identity(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            backtest.evaluate_verified_walk_forward([fixture(10), fixture(10)], engine=self.engine)

    def test_rejects_naive_kickoff_and_unmatched_verified_actual(self):
        item = fixture(10)
        item["kickoff_utc"] = "2026-12-10T19:00:00"
        with self.assertRaises(ValueError):
            backtest.evaluate_verified_walk_forward([item], engine=self.engine)
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.evaluate([fixture(10)], settlement_loader=lambda sport, event, kickoff: {"actual": "draw"})

    def test_settlement_timestamp_must_be_strictly_after_kickoff(self):
        kickoff = "2026-12-10T19:00:00Z"
        self.assertTrue(backtest._strictly_after("2026-12-10T19:00:01Z", kickoff))
        self.assertFalse(backtest._strictly_after("2026-12-10T19:00:00Z", kickoff))
        self.assertFalse(backtest._strictly_after("2026-12-10T18:59:59Z", kickoff))
        self.assertFalse(backtest._strictly_after("2026-12-10T19:00:01", kickoff))

    def test_requires_canonical_event_key(self):
        item = fixture(10)
        item["canonical_event_key"] = ""
        with self.assertRaises(ValueError):
            backtest.evaluate_verified_walk_forward([item], engine=self.engine)


if __name__ == "__main__":
    unittest.main()
