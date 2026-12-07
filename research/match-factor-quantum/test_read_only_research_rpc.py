import unittest
from unittest.mock import patch

from read_only_research_rpc import ResearchDataError, load_research_evidence_bundle


CUTOFF = "2026-01-03T00:00:00Z"


def verified_row(**changes):
    row = {
        "sport": "FOOTBALL",
        "competition": "Bundesliga",
        "season": "2025/26",
        "match_date": "2026-01-02",
        "latest_collected_at_utc": "2026-01-02T12:00:00Z",
        "entity_type": "team",
        "entity_name": "FC Example",
        "opponent_name": "FC Opponent",
        "result": "W",
        "score": "2-0",
        "canonical_event_key": "event-1",
        "canonical_entity_key": "team-1",
        "prediction_eligible": False,
        "primary_source_id": "source-primary",
        "control_source_id": "source-control",
        "primary_upstream_owner_id": "owner-primary",
        "control_upstream_owner_id": "owner-control",
        "primary_dependency_key": "primary-feed-origin",
        "control_dependency_key": "independent-feed-origin",
        "primary_rights_approved": True,
        "control_rights_approved": True,
        "qc_audit_id": "audit-1",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-01-02T10:00:00Z",
        "qc_expires_at_utc": "2026-01-04T00:00:00Z",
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
    row.update(changes)
    return row


def bundle(**sections):
    result = {
        "sport_filter": "FOOTBALL",
        "cutoff_utc": CUTOFF,
        "prediction_eligible": False,
        "research_observations": {"total": 0, "rows": []},
        "entity_match_history": {"total": 0, "rows": []},
        "verified_score_history": {"total": 0, "rows": []},
        "verified_entity_match_history": {"total": 0, "rows": []},
    }
    result.update(sections)
    return result


class ReadOnlyResearchRpcTests(unittest.TestCase):
    @patch("read_only_research_rpc._rpc")
    def test_raw_history_is_retained_as_unverified_research_only(self, rpc):
        raw = {
            "sport": "FOOTBALL",
            "collected_at_utc": "2026-01-02T12:00:00Z",
            "match_date": "2026-01-02",
            "source_enabled": True,
            "source_rights_cleared": True,
            "rights_reviewed_at_utc": "2025-12-01T00:00:00Z",
            "rights_notes": "Public results data; reviewed.",
            "source_id": "source-raw",
            "source_url": "https://data.example/matches",
            "base_url": "https://data.example",
            "owner_key": "owner-raw",
            "upstream_owner_id": "owner-raw",
            "verification_basis": "First-party public results",
            "prediction_eligible": False,
        }
        rpc.return_value = bundle(
            entity_match_history={"total": 1, "rows": [raw]}
        )
        result = load_research_evidence_bundle("FOOTBALL", CUTOFF, page_size=1, max_rows_per_table=1)
        self.assertEqual(len(result["entity_match_history"]), 1)
        self.assertEqual(result["entity_match_history"][0]["eligibility_status"], "research_only_unverified")
        self.assertFalse(result["prediction_eligible"])

    @patch("read_only_research_rpc._rpc")
    def test_verified_score_history_requires_exact_primary_control_and_qc(self, rpc):
        rpc.return_value = bundle(
            verified_score_history={"total": 1, "rows": [verified_row()]}
        )
        result = load_research_evidence_bundle("FOOTBALL", CUTOFF, page_size=1, max_rows_per_table=1)
        row = result["verified_score_history"][0]
        self.assertEqual(row["eligibility_status"], "verified_primary_control_dependency_qc_research_only")
        self.assertEqual(row["independent_owner_count"], 2)
        self.assertEqual(row["primary_source_id"], "source-primary")
        self.assertEqual(row["control_source_id"], "source-control")
        self.assertFalse(result["prediction_eligible"])

    @patch("read_only_research_rpc._rpc")
    def test_verified_score_history_rejects_missing_control_assignment(self, rpc):
        row = verified_row()
        row.pop("control_source_id")
        rpc.return_value = bundle(
            verified_score_history={"total": 1, "rows": [row]}
        )
        with self.assertRaisesRegex(ResearchDataError, "primary/control"):
            load_research_evidence_bundle("FOOTBALL", CUTOFF, page_size=1, max_rows_per_table=1)

    @patch("read_only_research_rpc._rpc")
    def test_verified_entity_history_accepts_tennis_player_rows(self, rpc):
        row = verified_row(
            sport="TENNIS",
            entity_type="player",
            entity_name="Player A",
            opponent_name="Player B",
            canonical_entity_key="player-a",
            canonical_event_key="match-1",
        )
        payload = bundle(
            sport_filter="TENNIS",
            verified_entity_match_history={"total": 1, "rows": [row]},
        )
        rpc.return_value = payload
        result = load_research_evidence_bundle("TENNIS", CUTOFF, page_size=1, max_rows_per_table=1)
        self.assertEqual(result["verified_entity_match_history"][0]["independent_owner_count"], 2)

    @patch("read_only_research_rpc._rpc")
    def test_verified_entity_history_rejects_team_rows_for_tennis(self, rpc):
        row = verified_row(sport="TENNIS", entity_type="team")
        payload = bundle(
            sport_filter="TENNIS",
            verified_entity_match_history={"total": 1, "rows": [row]},
        )
        rpc.return_value = payload
        with self.assertRaisesRegex(ResearchDataError, "canonical event/entity"):
            load_research_evidence_bundle("TENNIS", CUTOFF, page_size=1, max_rows_per_table=1)


if __name__ == "__main__":
    unittest.main()
