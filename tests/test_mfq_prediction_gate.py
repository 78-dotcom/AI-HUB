import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "prediction_gate.py"
SPEC = importlib.util.spec_from_file_location("mfq_prediction_gate", MODULE)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def ready_history(keys):
    return {
        "participants": {
            key: {
                "sample_size": 20,
                "history_stale": False,
                "model_ready": True,
                "ready_for_prediction": True,
                "missing_model_stats": [],
                "last_games": [
                    {"canonical_entity_key": key, "primary_source_id": "primary-uuid",
                     "primary_upstream_owner_id": "owner-primary",
                     "primary_rights_approved": True,
                     "control_source_id": "control-uuid",
                     "control_upstream_owner_id": "owner-control",
                     "control_rights_approved": True,
                     "qc_audit_id": "audit-uuid",
                     "qc_status": "pass",
                     "qc_checked_at_utc": "2026-12-10T12:00:00Z",
                     "qc_expires_at_utc": "2026-12-11T12:00:00Z",
                     "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
                     "qc_sample_size": 100,
                     "qc_match_count": 98,
                     "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,}
                    for _ in range(20)
                ],
            }
            for key in keys
        }
    }


def ready_target_facts(fact_types=None, **changes):
    fact_types = fact_types or gate.REQUIRED_PRE_EVENT_FACTS["NBA"]
    rows = []
    for fact_type in fact_types:
        row = {
            "sport": "NBA",
            "canonical_event_key": "NBA:2026-12-10:ALPHA:BETA",
            "fact_type": fact_type,
            "fact_value": {"status": "verified"},
            "primary_source_id": "primary-uuid",
                     "primary_upstream_owner_id": "owner-primary",
                     "primary_rights_approved": True,
                     "control_source_id": "control-uuid",
                     "control_upstream_owner_id": "owner-control",
                     "control_rights_approved": True,
                     "qc_audit_id": "audit-uuid",
                     "qc_status": "pass",
                     "qc_checked_at_utc": "2026-12-10T12:00:00Z",
                     "qc_expires_at_utc": "2026-12-11T12:00:00Z",
                     "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
                     "qc_sample_size": 100,
                     "qc_match_count": 98,
                     "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
            "latest_observed_at_utc": "2026-12-10T17:00:00Z",
        }
        row.update(changes)
        rows.append(row)
    return rows


class PredictionGateTests(unittest.TestCase):
    def setUp(self):
        self.keys = ["NBA:TEAM:ALPHA", "NBA:TEAM:BETA"]
        self.engine = Mock(return_value={"probability": 0.61})

    def call_gate(self, **changes):
        history_loader = changes.pop("history_loader", lambda sport, before, keys, as_of: ready_history(keys))
        facts_loader = changes.pop("facts_loader", lambda sport, event, before, types: ready_target_facts(types))
        args = {
            "sport": "NBA",
            "market": "moneyline",
            "target_kickoff_utc": "2026-12-10T19:00:00Z",
            "entity_keys": self.keys,
            "canonical_event_key": "NBA:2026-12-10:ALPHA:BETA",
            "engine": self.engine,
        }
        args.update(changes)
        with patch.object(gate, "_load_verified_histories", side_effect=history_loader), \
             patch.object(gate, "_load_verified_target_facts", side_effect=facts_loader):
            return gate.run_verified_prediction(**args)

    def test_calls_engine_only_after_every_verified_gate_passes(self):
        result = self.call_gate()
        self.engine.assert_called_once()
        self.assertEqual(result["status"], "engine_completed")
        self.assertTrue(result["engine_called"])
        self.assertEqual(set(result["result"]), {"probability"})
        self.assertEqual(set(self.engine.call_args.kwargs["target_facts"]),
                         set(gate.REQUIRED_PRE_EVENT_FACTS["NBA"]))

    def test_missing_target_event_fact_blocks_engine(self):
        result = self.call_gate(facts_loader=lambda sport, event, before, types: [])
        self.engine.assert_not_called()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("starting_lineup", result["missing_target_facts"])

    def test_same_owner_control_or_post_kickoff_fact_blocks_engine(self):
        def same_owner(sport, event, before, types):
            return ready_target_facts(types, control_upstream_owner_id="owner-primary")
        with self.assertRaises(gate.PredictionBlocked):
            self.call_gate(facts_loader=same_owner)
        self.engine.assert_not_called()

        def late_fact(sport, event, before, types):
            return ready_target_facts(types, latest_observed_at_utc="2026-12-10T19:00:00Z")
        with self.assertRaises(gate.PredictionBlocked):
            self.call_gate(facts_loader=late_fact)
        self.engine.assert_not_called()

    def test_missing_qc_audit_blocks_engine(self):
        def no_audit(sport, event, before, types):
            return ready_target_facts(types, qc_audit_id="")
        with self.assertRaises(gate.PredictionBlocked):
            self.call_gate(facts_loader=no_audit)
        self.engine.assert_not_called()

    def test_incomplete_participant_sample_blocks_engine(self):
        def loader(sport, before, keys, as_of):
            value = ready_history(keys)
            value["participants"][keys[1]]["sample_size"] = 19
            return value
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("fewer than 20 verified pre-event matches",
                      result["blocked_participants"][self.keys[1]])

    def test_missing_sport_specific_stats_blocks_engine(self):
        def loader(sport, before, keys, as_of):
            value = ready_history(keys)
            value["participants"][keys[0]]["model_ready"] = False
            value["participants"][keys[0]]["ready_for_prediction"] = False
            value["participants"][keys[0]]["missing_model_stats"] = ["pace"]
            return value
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("sport-specific statistics are incomplete",
                      result["blocked_participants"][self.keys[0]])

    def test_stale_history_blocks_engine(self):
        def loader(sport, before, keys, as_of):
            value = ready_history(keys)
            value["participants"][keys[0]]["history_stale"] = True
            return value
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertEqual(result["status"], "blocked")

    def test_loader_error_fails_closed(self):
        def broken(*args, **kwargs):
            raise OSError("database unavailable")
        with self.assertRaises(gate.PredictionBlocked):
            self.call_gate(history_loader=broken)
        self.engine.assert_not_called()

    def test_missing_participant_blocks_engine(self):
        def loader(sport, before, keys, as_of):
            return {"participants": {keys[0]: ready_history([keys[0]])["participants"][keys[0]]}}
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("participant history is missing",
                      result["blocked_participants"][self.keys[1]])

    def test_each_sport_has_explicit_pre_event_fact_requirements(self):
        self.assertEqual(set(gate.REQUIRED_PRE_EVENT_FACTS), set(gate.SUPPORTED_SPORTS))
        for sport, fact_types in gate.REQUIRED_PRE_EVENT_FACTS.items():
            with self.subTest(sport=sport):
                self.assertTrue(fact_types)
                self.assertEqual(len(fact_types), len(set(fact_types)))

    def test_rejects_timezone_naive_target(self):
        with self.assertRaises(ValueError):
            self.call_gate(target_kickoff_utc="2026-12-10T19:00:00")

    def test_requires_two_to_four_canonical_participants(self):
        with self.assertRaises(ValueError):
            self.call_gate(entity_keys=["NBA:TEAM:ALPHA"])

    def test_requires_canonical_event_key(self):
        with self.assertRaises(ValueError):
            self.call_gate(canonical_event_key="")

    def test_rejects_unknown_sport_and_missing_market(self):
        with self.assertRaises(ValueError):
            self.call_gate(sport="CRICKET")
        with self.assertRaises(ValueError):
            self.call_gate(market="")

    def test_never_passes_raw_history_loader_to_engine(self):
        self.call_gate()
        passed = self.engine.call_args.kwargs["participants"]
        self.assertEqual(set(passed), set(self.keys))
        self.assertTrue(all(item.get("last_games") for item in passed.values()))
        self.assertNotIn("raw_rows", self.engine.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
