import unittest
from datetime import date, timedelta

from verified_history_features import (
    build_last20_entity_features,
    build_last20_verified_score_features,
    choose_freshest_verified_history,
    verified_history_rows,
)


CUTOFF = "2026-02-01T00:00:00Z"


def row(i=0, **changes):
    match_day = date(2026, 1, 1) + timedelta(days=i)
    collected_day = match_day + timedelta(days=1)
    item = {
        "sport": "FOOTBALL",
        "competition": "Bundesliga",
        "season": "2025/26",
        "match_date": match_day.isoformat(),
        "latest_collected_at_utc": f"{collected_day.isoformat()}T12:00:00Z",
        "entity_type": "team",
        "entity_name": "FC Example",
        "opponent_name": f"Opponent {i}",
        "result": "W",
        "score": "2-0",
        "venue_or_surface": "Home",
        "canonical_event_key": f"event-{i}",
        "canonical_entity_key": "team-fc-example",
        "prediction_eligible": False,
        "primary_source_id": "source-primary",
        "control_source_id": "source-control",
        "primary_upstream_owner_id": "owner-primary",
        "control_upstream_owner_id": "owner-control",
        "primary_dependency_key": "primary-feed-origin",
        "control_dependency_key": "independent-feed-origin",
        "primary_rights_approved": True,
        "control_rights_approved": True,
        "qc_audit_id": f"audit-{i}",
        "qc_status": "pass",
        "qc_checked_at_utc": f"{collected_day.isoformat()}T10:00:00Z",
        "qc_expires_at_utc": "2026-03-01T00:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {
            "min_sample_size": 100,
            "max_discrepancy_rate": 0.02,
        },
        "qc_sample_size": 100,
        "qc_match_count": 99,
        "qc_discrepancy_count": 1,
        "qc_unresolved_material_discrepancies": 0,
    }
    item.update(changes)
    return item


class VerifiedHistoryFeatureTests(unittest.TestCase):
    def test_exact_primary_control_qc_row_is_accepted(self):
        rows = verified_history_rows([row()], "FOOTBALL", CUTOFF)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["independent_owner_count"], 2)
        self.assertEqual(rows[0]["primary_upstream_owner_id"], "owner-primary")
        self.assertEqual(rows[0]["control_upstream_owner_id"], "owner-control")

    def test_missing_control_assignment_is_rejected(self):
        bad = row()
        bad.pop("control_source_id")
        self.assertEqual(verified_history_rows([bad], "FOOTBALL", CUTOFF), [])

    def test_primary_and_control_must_have_distinct_upstream_owners(self):
        bad = row(control_upstream_owner_id="owner-primary")
        self.assertEqual(verified_history_rows([bad], "FOOTBALL", CUTOFF), [])

    def test_primary_and_control_must_have_distinct_source_records(self):
        bad = row(control_source_id="source-primary")
        self.assertEqual(verified_history_rows([bad], "FOOTBALL", CUTOFF), [])

    def test_both_rights_reviews_must_be_approved(self):
        bad = row(primary_rights_approved=False)
        self.assertEqual(verified_history_rows([bad], "FOOTBALL", CUTOFF), [])

    def test_qc_must_be_current_and_pass_with_no_unresolved_material_discrepancies(self):
        expired = row(qc_expires_at_utc="2026-01-31T23:59:59Z")
        warning = row(qc_status="warning")
        unresolved = row(qc_unresolved_material_discrepancies=1)
        self.assertEqual(verified_history_rows([expired, warning, unresolved], "FOOTBALL", CUTOFF), [])

    def test_rows_after_point_in_time_cutoff_are_rejected(self):
        future = row(match_date="2026-02-01", latest_collected_at_utc="2026-02-01T01:00:00Z")
        self.assertEqual(verified_history_rows([future], "FOOTBALL", CUTOFF), [])

    def test_duplicate_event_entity_rows_are_rejected(self):
        first = row()
        duplicate = row()
        duplicate["primary_source_id"] = "source-primary-2"
        duplicate["control_source_id"] = "source-control-2"
        duplicate["qc_audit_id"] = "audit-duplicate"
        self.assertEqual(verified_history_rows([first, duplicate], "FOOTBALL", CUTOFF), [])

    def test_last20_window_and_no_imputation(self):
        result = build_last20_entity_features(
            [row(i) for i in range(22)], "FOOTBALL", "FC Example", CUTOFF, n=20
        )
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["wins"], 20)
        self.assertEqual(len(result["last_games"]), 20)
        self.assertIn("opponent strength on match date", result["data_warning"])
        self.assertIn("verified_lineups_and_absences", result["context_gaps"])
        self.assertFalse(result["current_form_complete"])
        self.assertFalse(result["prediction_eligible"])

    def test_short_history_returns_warning_not_imputation(self):
        result = build_last20_entity_features(
            [row(0)], "FOOTBALL", "FC Example", CUTOFF, n=20
        )
        self.assertEqual(result["sample_size"], 1)
        self.assertIn("Fewer than requested", result["data_warning"])

    def test_score_history_builds_last20_with_primary_control_qc(self):
        result = build_last20_verified_score_features(
            [row(i) for i in range(22)], "FOOTBALL", "FC Example", CUTOFF, n=20
        )
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["wins"], 20)
        self.assertEqual(result["verification_rule"], "exactly one primary plus one independent control with distinct dependency lineage, current rights and passing QC")
        self.assertFalse(result["prediction_eligible"])
        self.assertFalse(result["current_form_complete"])

    def test_score_history_rejects_missing_primary_control_or_qc(self):
        missing = row()
        missing.pop("control_upstream_owner_id")
        expired = row(1, qc_expires_at_utc="2026-01-31T23:59:59Z")
        result = build_last20_verified_score_features(
            [missing, expired], "FOOTBALL", "FC Example", CUTOFF, n=20
        )
        self.assertEqual(result["sample_size"], 0)

    def test_tennis_history_requires_surface(self):
        tennis = row(
            sport="TENNIS",
            entity_type="player",
            entity_name="Player A",
            opponent_name="Player B",
            canonical_entity_key="player-a",
            canonical_event_key="match-1",
            venue_or_surface=None,
        )
        self.assertEqual(verified_history_rows([tennis], "TENNIS", CUTOFF), [])
        tennis["venue_or_surface"] = "Hard"
        self.assertEqual(len(verified_history_rows([tennis], "TENNIS", CUTOFF)), 1)

    def test_freshest_verified_history_wins(self):
        entity = {"sample_size": 20, "last_games": [{"date": "2026-01-20"}]}
        score = {"sample_size": 20, "last_games": [{"date": "2026-01-25"}]}
        result = choose_freshest_verified_history(entity, score)
        self.assertEqual(result["history_source"], "verified_score_history")


if __name__ == "__main__":
    unittest.main()
