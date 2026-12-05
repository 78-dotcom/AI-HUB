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
                    {"canonical_entity_key": key, "independent_owner_count": 2,
                     "corroborating_sources": ["feed-a", "feed-b"]}
                    for _ in range(20)
                ],
            }
            for key in keys
        }
    }


class PredictionGateTests(unittest.TestCase):
    def setUp(self):
        self.keys = ["NBA:TEAM:ALPHA", "NBA:TEAM:BETA"]
        evidence = lambda value: {
            "verified": True,
            "value": value,
            "checked_at_utc": "2026-12-10T17:00:00Z",
            "independent_owner_ids": ["official-owner-a", "official-owner-b"],
            "source_ids": ["source-a", "source-b"],
        }
        self.checks = {"starting_lineups": evidence("confirmed"), "injuries": evidence("checked")}
        self.engine = Mock(return_value={"probability": 0.61})

    def call_gate(self, **changes):
        loader = changes.pop("history_loader", lambda sport, before, keys: ready_history(keys))
        args = {
            "sport": "NBA",
            "market": "moneyline",
            "target_kickoff_utc": "2026-12-10T19:00:00Z",
            "entity_keys": self.keys,
            "pre_event_checks": self.checks,
            "engine": self.engine,
        }
        args.update(changes)
        with patch.object(gate, "_load_verified_histories", side_effect=loader):
            return gate.run_verified_prediction(**args)

    def test_calls_engine_only_after_every_gate_passes(self):
        result = self.call_gate()
        self.engine.assert_called_once()
        self.assertEqual(result["status"], "engine_completed")
        self.assertTrue(result["engine_called"])
        self.assertEqual(set(result["result"]), {"probability"})

    def test_missing_target_lineup_check_blocks_engine(self):
        result = self.call_gate(pre_event_checks={"starting_lineups": self.checks["starting_lineups"]})
        self.engine.assert_not_called()
        self.assertEqual(result["status"], "blocked")
        self.assertIn("injuries", result["missing_pre_event_checks"])

    def test_single_owner_or_post_kickoff_check_evidence_blocks_engine(self):
        bad_owner = dict(self.checks)
        bad_owner["injuries"] = {
            **self.checks["injuries"],
            "independent_owner_ids": ["official-owner-a", "official-owner-a"],
        }
        result = self.call_gate(pre_event_checks=bad_owner)
        self.engine.assert_not_called()
        self.assertIn("injuries", result["missing_pre_event_checks"])

        late_check = dict(self.checks)
        late_check["injuries"] = {
            **self.checks["injuries"],
            "checked_at_utc": "2026-12-10T19:00:00Z",
        }
        result = self.call_gate(pre_event_checks=late_check)
        self.engine.assert_not_called()
        self.assertIn("injuries", result["missing_pre_event_checks"])

    def test_incomplete_participant_sample_blocks_engine(self):
        def loader(sport, before, keys):
            value = ready_history(keys)
            value["participants"][keys[1]]["sample_size"] = 19
            return value
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("fewer than 20 verified pre-event matches",
                      result["blocked_participants"][self.keys[1]])

    def test_single_owner_history_row_blocks_engine(self):
        def loader(sport, before, keys):
            value = ready_history(keys)
            value["participants"][keys[0]]["last_games"][0]["corroborating_sources"] = ["feed-a", " FEED-A "]
            return value
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("one or more historical matches lack two-owner verified provenance",
                      result["blocked_participants"][self.keys[0]])

    def test_missing_sport_specific_stats_blocks_engine(self):
        def loader(sport, before, keys):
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
        def loader(sport, before, keys):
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
        def loader(sport, before, keys):
            return {"participants": {keys[0]: ready_history([keys[0]])["participants"][keys[0]]}}
        result = self.call_gate(history_loader=loader)
        self.engine.assert_not_called()
        self.assertIn("participant history is missing",
                      result["blocked_participants"][self.keys[1]])

    def test_each_sport_has_explicit_pre_event_requirements(self):
        self.assertEqual(set(gate.REQUIRED_PRE_EVENT_CHECKS), set(gate.SUPPORTED_SPORTS))
        for sport, checks in gate.REQUIRED_PRE_EVENT_CHECKS.items():
            with self.subTest(sport=sport):
                self.assertTrue(checks)
                self.assertEqual(len(checks), len(set(checks)))

    def test_rejects_timezone_naive_target(self):
        with self.assertRaises(ValueError):
            self.call_gate(target_kickoff_utc="2026-12-10T19:00:00")

    def test_requires_two_to_four_canonical_participants(self):
        with self.assertRaises(ValueError):
            self.call_gate(entity_keys=["NBA:TEAM:ALPHA"])

    def test_rejects_unknown_sport_and_missing_market(self):
        with self.assertRaises(ValueError):
            self.call_gate(sport="CRICKET")
        with self.assertRaises(ValueError):
            self.call_gate(market="")

    def test_never_passes_raw_history_loader_to_engine(self):
        result = self.call_gate()
        passed = self.engine.call_args.kwargs["participants"]
        self.assertEqual(set(passed), set(self.keys))
        self.assertTrue(all(item.get("last_games") for item in passed.values()))
        self.assertNotIn("raw_rows", self.engine.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
