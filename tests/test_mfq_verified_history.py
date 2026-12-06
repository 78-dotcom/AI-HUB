import importlib.util
import sys
import unittest
from unittest import mock
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "verified_history.py"
SPEC = importlib.util.spec_from_file_location("mfq_verified_history", MODULE)
history = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = history
SPEC.loader.exec_module(history)


def row(day, key="NBA:TEAM:ALPHA", event=None, **changes):
    value = {
        "sport": "NBA", "competition": "NBA", "match_date": day, "canonical_entity_key": key,
        "canonical_event_key": event or f"NBA:{day}:A:B",
        "match_id": event or day, "entity_type": "team",
        "entity_name": "Alpha", "opponent_name": "Beta",
        "result": "W", "score": "110-100", "stats": {}, "lineup_context": {},
        "latest_collected_at_utc": "2026-11-02T10:00:00Z",
        "primary_source_id": "primary-uuid", "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True, "control_source_id": "control-uuid",
        "control_upstream_owner_id": "owner-control", "control_rights_approved": True,
        "qc_audit_id": "audit-uuid", "qc_status": "pass",
        "qc_checked_at_utc": "2026-11-02T10:00:00Z",
        "qc_expires_at_utc": "2026-12-31T10:00:00Z", "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
        "qc_sample_size": 100, "qc_match_count": 98, "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
    }
    value.update(changes)
    return value


class VerifiedHistoryTests(unittest.TestCase):
    def test_builds_separate_last_twenty_histories_and_reports_shortfall(self):
        rows = [row(f"2026-11-{day:02d}") for day in range(1, 26)]
        rows += [row(f"2026-11-{day:02d}", "NBA:TEAM:BETA") for day in range(1, 8)]
        result = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA", "NBA:TEAM:BETA"]
        )
        alpha = result["participants"]["NBA:TEAM:ALPHA"]
        beta = result["participants"]["NBA:TEAM:BETA"]
        self.assertEqual(alpha["sample_size"], 20)
        self.assertTrue(alpha["history_complete"])
        self.assertEqual(beta["sample_size"], 7)
        self.assertEqual(beta["missing_games"], 13)
        self.assertFalse(beta["history_complete"])
        self.assertEqual(alpha["last_games"][0]["match_date"], "2026-11-06")

    def test_score_only_twenty_match_history_is_not_prediction_ready(self):
        rows = [row(f"2026-11-{day:02d}") for day in range(1, 21)]
        result = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
        )
        participant = result["participants"]["NBA:TEAM:ALPHA"]
        self.assertTrue(participant["history_complete"])
        self.assertTrue(participant["history_ready"])
        self.assertFalse(participant["model_ready"])
        self.assertFalse(participant["ready_for_prediction"])
        self.assertIn("pace", participant["missing_model_stats"])

    def test_parent_row_stats_alone_never_make_history_prediction_ready(self):
        required = history.MODEL_REQUIRED_STATS["NBA"]
        rows = [
            row(
                f"2026-11-{day:02d}",
                stats={field: 1.0 for field in required},
            )
            for day in range(1, 21)
        ]
        result = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
        )
        participant = result["participants"]["NBA:TEAM:ALPHA"]
        self.assertTrue(participant["history_ready"])
        self.assertFalse(participant["model_ready"])
        self.assertFalse(participant["ready_for_prediction"])
        self.assertEqual(set(participant["missing_model_stats"]), set(required))
        self.assertIn("per-field evidence", participant["last_games"][0]["field_lineage_error"])

        rows[7]["stats"].pop("pace")
        blocked = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
        )["participants"]["NBA:TEAM:ALPHA"]
        self.assertFalse(blocked["model_ready"])
        self.assertFalse(blocked["ready_for_prediction"])
        self.assertIn("pace", blocked["missing_model_stats"])

    def test_model_requirements_cover_all_supported_sports(self):
        self.assertEqual(
            set(history.MODEL_REQUIRED_STATS),
            set(history.SUPPORTED_SPORTS),
        )
        for sport, fields in history.MODEL_REQUIRED_STATS.items():
            with self.subTest(sport=sport):
                self.assertTrue(fields)
                self.assertEqual(len(fields), len(set(fields)))

    def test_non_numeric_or_non_finite_required_stats_block_readiness(self):
        required = history.MODEL_REQUIRED_STATS["NBA"]
        rows = [
            row(
                f"2026-11-{day:02d}",
                stats={field: 1.0 for field in required},
            )
            for day in range(1, 21)
        ]
        rows[3]["stats"]["pace"] = "unknown"
        rows[5]["stats"]["possessions"] = float("nan")
        participant = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
        )["participants"]["NBA:TEAM:ALPHA"]
        self.assertFalse(participant["model_ready"])
        self.assertIn("pace", participant["missing_model_stats"])
        self.assertIn("possessions", participant["missing_model_stats"])

    def test_shorter_research_lookback_never_marks_prediction_ready(self):
        required = history.MODEL_REQUIRED_STATS["NBA"]
        rows = [
            row(
                f"2026-11-{day:02d}",
                stats={field: 1.0 for field in required},
            )
            for day in range(1, 11)
        ]
        participant = history.build_verified_participant_histories(
            rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"], n=10
        )["participants"]["NBA:TEAM:ALPHA"]
        self.assertTrue(participant["history_complete"])
        self.assertFalse(participant["prediction_sample_complete"])
        self.assertFalse(participant["ready_for_prediction"])
        self.assertEqual(participant["missing_games"], 10)

    def test_stale_but_full_history_is_not_prediction_ready(self):
        rows = [
            row(
                f"2026-04-{day:02d}",
                key="FOOTBALL:TEAM:ALPHA",
                event=f"FOOTBALL:event-{day}",
                sport="FOOTBALL",
                latest_collected_at_utc="2026-12-04T23:22:42Z",
            )
            for day in range(1, 21)
        ]
        result = history.build_verified_participant_histories(
            rows, "FOOTBALL", "2026-12-05", ["FOOTBALL:TEAM:ALPHA"]
        )
        participant = result["participants"]["FOOTBALL:TEAM:ALPHA"]
        self.assertTrue(participant["history_complete"])
        self.assertTrue(participant["history_stale"])
        self.assertFalse(participant["ready_for_prediction"])
        self.assertEqual(participant["age_days"], 229)
        self.assertIn("freshness threshold", participant["data_warning"])

    def test_rejects_qc_audit_outside_prediction_as_of_window(self):
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                [row("2026-11-01", qc_checked_at_utc="2026-12-02T10:00:00Z")],
                "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"],
                as_of_utc="2026-12-01T00:00:00Z",
            )
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                [row("2026-11-01", qc_expires_at_utc="2026-11-30T10:00:00Z")],
                "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"],
                as_of_utc="2026-12-01T00:00:00Z",
            )

    def test_rejects_post_cutoff_or_unverified_rows(self):
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                [row("2026-12-01")], "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"],
            )
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                [row("2026-11-01", control_upstream_owner_id="owner-primary")],
                "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
            )

    def test_rejects_conflicting_duplicate_event(self):
        rows = [
            row("2026-11-01", event="event-1"),
            row("2026-11-01", event="event-1", score="99-100"),
        ]
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                rows, "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
            )

    def test_rejects_incomplete_or_malformed_verified_rows(self):
        for bad_row in (
            row("2026-11-01", stats=None),
            row("2026-11-01", entity_type="coach"),
            row("2026-11-01", control_upstream_owner_id="owner-primary"),
            row("2026-11-01", qc_status="warning"),
        ):
            with self.subTest(bad_row=bad_row):
                with self.assertRaises(history.VerifiedHistoryError):
                    history.build_verified_participant_histories(
                        [bad_row], "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
                    )

    def test_rejects_post_cutoff_collection_timestamp(self):
        with self.assertRaises(history.VerifiedHistoryError):
            history.build_verified_participant_histories(
                [row("2026-11-01", latest_collected_at_utc="2026-12-01T00:00:00Z")],
                "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"]
            )

    def test_accepts_nfl_and_ncaa_sport_labels(self):
        for sport in ("NFL", "NCAA_FOOTBALL"):
            key = f"{sport}:TEAM:ALPHA"
            sample = row(
                "2026-11-01", key=key, sport=sport,
                canonical_event_key=f"{sport}:2026-11-01:A:B",
            )
            result = history.build_verified_participant_histories(
                [sample], sport, "2026-12-01", [key]
            )
            self.assertEqual(result["sport"], sport)

    def test_adapter_imports_from_hyphenated_research_directory(self):
        adapter = history._load_verified_data_adapter()
        self.assertTrue(callable(adapter.load_verified_history))
        self.assertTrue(callable(adapter.load_verified_participant_history_rows))

    def test_loader_uses_verified_adapter_and_builds_history(self):
        sample = row("2026-11-01")
        with mock.patch.object(
            history, "_load_verified_data_adapter"
        ) as adapter_loader:
            adapter = adapter_loader.return_value
            adapter.load_verified_participant_history_rows.return_value = [sample]
            result = history.load_verified_participant_histories(
                "NBA", "2026-12-01", ["NBA:TEAM:ALPHA"],
                as_of_utc="2026-12-01T19:00:00Z",
            )
        adapter.load_verified_participant_history_rows.assert_called_once_with(
            "NBA",
            "2026-12-01",
            ["NBA:TEAM:ALPHA"],
            [
                "/result", "/score", "/opponent_name",
                "/stats/pace", "/stats/possessions", "/stats/offensive_rating",
                "/stats/defensive_rating", "/stats/turnover_rate", "/stats/rebound_rate",
            ],
            "2026-12-01T19:00:00Z",
            limit_per_entity=20,
        )
        self.assertEqual(result["participants"]["NBA:TEAM:ALPHA"]["sample_size"], 1)

    def test_requires_canonical_entity_keys(self):
        with self.assertRaises(ValueError):
            history.build_verified_participant_histories(
                [row("2026-11-01")], "NBA", "2026-12-01", []
            )


if __name__ == "__main__":
    unittest.main()
