import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum"
sys.path.insert(0, str(MODULE_DIR))
from prediction_archive import add_prediction, add_odds, settle_prediction, export_backtest_csv

class PredictionArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "archive.sqlite")
        self.record = {
            "prediction_id": "p-001", "event_id": "nba-001", "sport": "NBA",
            "market": "moneyline", "kickoff_utc": "2026-12-10T20:00:00Z",
            "prediction_time_utc": "2026-12-03T10:00:00Z",
            "probabilities": {"home": 0.6, "away": 0.4},
            "model_name": "baseline", "model_version": "0.1.0",
            "data_sources": [{"name": "licensed-test-feed",
                "captured_at_utc": "2026-12-03T09:50:00Z", "rights_verified": True}],
        }

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_prediction_and_export_after_settlement(self):
        pid = add_prediction(self.db, self.record)
        add_odds(self.db, pid, "ExampleBook", "2026-12-03T11:00:00Z",
                 {"home": 1.7, "away": 2.2}, "licensed odds feed")
        settle_prediction(self.db, pid, "home", "moneyline standard",
                          "2026-12-10T23:00:00Z", "official result feed")
        out = str(Path(self.tmp.name) / "export.csv")
        self.assertEqual(export_backtest_csv(self.db, out), 1)
        with open(out, newline="", encoding="utf-8") as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(json.loads(row["probabilities_json"]), {"away": 0.4, "home": 0.6})
        self.assertEqual(json.loads(row["odds_json"]), {"away": 2.2, "home": 1.7})
        self.assertEqual(row["actual"], "home")
        self.assertEqual(row["model_name"], "baseline")
        self.assertEqual(row["model_version"], "0.1.0")

    def test_rejects_prediction_at_or_after_kickoff(self):
        bad = dict(self.record, prediction_time_utc="2026-12-10T20:00:00Z")
        with self.assertRaisesRegex(ValueError, "strictly before"):
            add_prediction(self.db, bad)

    def test_rejects_backfilled_prediction_after_event_started(self):
        bad = dict(self.record, kickoff_utc="2020-01-01T20:00:00Z",
                   prediction_time_utc="2020-01-01T18:00:00Z",
                   data_sources=[{"name":"old-feed",
                       "captured_at_utc":"2020-01-01T17:50:00Z",
                       "rights_verified":True}])
        with self.assertRaisesRegex(ValueError, "Backfilled predictions"):
            add_prediction(self.db, bad)

    def test_rejects_source_captured_after_prediction(self):
        bad = dict(self.record, data_sources=[{"name":"late",
            "captured_at_utc":"2026-12-03T10:01:00Z", "rights_verified":True}])
        with self.assertRaisesRegex(ValueError, "after prediction"):
            add_prediction(self.db, bad)

    def test_requires_verified_rights(self):
        bad = dict(self.record, data_sources=[{"name":"unverified",
            "captured_at_utc":"2026-12-10T17:00:00Z", "rights_verified":False}])
        with self.assertRaisesRegex(ValueError, "rights"):
            add_prediction(self.db, bad)

    def test_rejects_invalid_probability_distribution(self):
        bad = dict(self.record, probabilities={"home":0.7,"away":0.4})
        with self.assertRaisesRegex(ValueError, "sum to 1"):
            add_prediction(self.db, bad)

    def test_odds_must_be_pre_kickoff_and_complete(self):
        pid=add_prediction(self.db,self.record)
        with self.assertRaisesRegex(ValueError, "exactly match"):
            add_odds(self.db,pid,"Book","2026-12-03T11:00:00Z",
                     {"home":1.7,"draw":3.0,"away":2.2},"feed")
        with self.assertRaisesRegex(ValueError, "before kickoff"):
            add_odds(self.db,pid,"Book","2026-12-10T20:00:00Z",
                     {"home":1.7,"away":2.2},"feed")

    def test_rejects_settlement_before_kickoff_or_unknown_outcome(self):
        pid=add_prediction(self.db,self.record)
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            settle_prediction(self.db,pid,"home","rule","2026-12-03T11:00:00Z","results")
        with self.assertRaisesRegex(ValueError, "not in"):
            settle_prediction(self.db,pid,"draw","rule","2026-12-10T23:00:00Z","results")

    def test_baseline_and_hybrid_can_be_archived_for_same_event(self):
        add_prediction(self.db, self.record)
        hybrid = dict(self.record, prediction_id="p-002", model_name="hybrid",
                      probabilities={"home": 0.55, "away": 0.45})
        add_prediction(self.db, hybrid)
        settle_prediction(self.db, "p-001", "home", "moneyline", 
                          "2026-12-10T23:00:00Z", "results")
        settle_prediction(self.db, "p-002", "home", "moneyline",
                          "2026-12-10T23:00:00Z", "results")
        out = str(Path(self.tmp.name) / "paired.csv")
        self.assertEqual(export_backtest_csv(self.db, out), 2)
        with open(out, newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual({row["model_name"] for row in rows}, {"baseline", "hybrid"})
        self.assertEqual({row["event_id"] for row in rows}, {"nba-001"})

    def test_duplicate_prediction_id_or_model_event_is_immutable(self):
        add_prediction(self.db,self.record)
        changed=dict(self.record, probabilities={"home":0.5,"away":0.5})
        with self.assertRaises(Exception):
            add_prediction(self.db,changed)
        changed=dict(self.record, prediction_id="p-002")
        with self.assertRaises(Exception):
            add_prediction(self.db,changed)

if __name__ == "__main__":
    unittest.main()
