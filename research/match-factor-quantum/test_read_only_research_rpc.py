import unittest
from unittest.mock import patch

from read_only_research_rpc import load_research_evidence_bundle, ResearchDataError


class ReadOnlyResearchRpcTests(unittest.TestCase):
    def test_source_role_registry_is_exact_and_sport_scoped(self):
        from source_roles import exact_primary_control
        self.assertTrue(exact_primary_control(
            ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"],
            "FOOTBALL",
        ))
        self.assertFalse(exact_primary_control(
            ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"],
            "NHL",
        ))
        self.assertFalse(exact_primary_control(["unknown-a", "unknown-b"], "FOOTBALL"))
        self.assertFalse(exact_primary_control(
            ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3180465d-c3da-4b1f-9097-6443564cce83"],
            "FOOTBALL",
        ))
        self.assertFalse(exact_primary_control(
            ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"],
            "FOOTBALL",
            owner_ids=["wrong-owner", "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3"],
            owner_keys=["openfootball_project", "openligadb_project"],
        ))

    def bundle(self, verified_rows, sport="FOOTBALL"):
        return {
            "sport_filter": sport,
            "cutoff_utc": "2026-12-01T00:00:00+00:00",
            "prediction_eligible": False,
            "research_observations": {"total": 0, "rows": []},
            "entity_match_history": {"total": 0, "rows": []},
            "verified_score_history": {"total": len(verified_rows), "rows": verified_rows},
            "verified_entity_match_history": {"total": 0, "rows": []},
        }

    def row(self):
        return {
            "sport": "FOOTBALL",
            "competition": "Bundesliga (Germany)",
            "season": "2025/2026",
            "match_date": "2026-11-20",
            "entity_type": "team",
            "entity_name": "FC Bayern München",
            "opponent_name": "Opponent",
            "result": "W",
            "score": "3-1",
            "independent_owner_count": 2,
            "corroborating_upstream_owner_ids": ["374cea6d-db35-42c3-9e93-af7ca5da1b1a", "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3"],
            "corroborating_source_ids": ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"],
            "corroborating_owner_keys": ["openfootball_project", "openligadb_project"],
            "primary_source_id": "beeabad2-f90b-4507-ab6a-53a9ff801f3e",
            "control_source_id": "3e3d66d5-4889-4202-86ed-5f12d73356d9",
            "primary_upstream_owner_id": "374cea6d-db35-42c3-9e93-af7ca5da1b1a",
            "control_upstream_owner_id": "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3",
            "primary_dependency_key": "test-primary-dependency",
            "control_dependency_key": "test-control-dependency",
            "primary_rights_approved": True,
            "control_rights_approved": True,
            "qc_audit_id": "test-qc-audit-1",
            "qc_status": "pass",
            "qc_checked_at_utc": "2026-11-21T12:00:00Z",
            "qc_expires_at_utc": "2026-12-31T00:00:00Z",
            "qc_policy_version": "test-qc-v1",
            "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.02},
            "qc_sample_size": 100,
            "qc_match_count": 99,
            "qc_discrepancy_count": 1,
            "qc_unresolved_material_discrepancies": 0,
            "entity_type": "team",
            "corroborating_sources": ["OpenFootball", "OpenLigaDB"],
            "latest_collected_at_utc": "2026-11-21T00:00:00Z",
            "canonical_event_key": "event-1",
            "canonical_entity_key": "bayern",
            "prediction_eligible": False,
        }

    @patch("read_only_research_rpc._rpc")
    def test_loads_verified_score_history_with_separate_eligibility(self, rpc):
        rpc.return_value = self.bundle([self.row()])
        result = load_research_evidence_bundle(
            "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
        )
        self.assertEqual(len(result["verified_score_history"]), 1)
        self.assertEqual(result["verified_score_history"][0]["eligibility_status"], "verified_1plus1_research_only")
        self.assertFalse(result["prediction_eligible"])

    @patch("read_only_research_rpc._rpc")
    def test_rejects_unknown_sources_even_when_names_claim_known_providers(self, rpc):
        row = self.row()
        row["corroborating_source_ids"] = ["unknown-primary", "unknown-control"]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_source_id_with_mismatched_registered_upstream_owner(self, rpc):
        row = self.row()
        row["corroborating_upstream_owner_ids"] = [
            "wrong-owner", "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3"
        ]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_cross_sport_reuse_of_football_source_roles(self, rpc):
        row = self.row()
        row["sport"] = "NHL"
        payload = self.bundle([row], sport="NHL")
        rpc.return_value = payload
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "NHL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_duplicate_provenance_records(self, rpc):
        row = self.row()
        row["corroborating_source_ids"] = [
            "beeabad2-f90b-4507-ab6a-53a9ff801f3e",
            "3e3d66d5-4889-4202-86ed-5f12d73356d9",
            "3e3d66d5-4889-4202-86ed-5f12d73356d9",
        ]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_verified_score_row_with_one_owner(self, rpc):
        row = self.row()
        row["independent_owner_count"] = 1
        row["corroborating_sources"] = ["OpenFootball"]
        row["corroborating_upstream_owner_ids"] = ["374cea6d-db35-42c3-9e93-af7ca5da1b1a"]
        row["corroborating_source_ids"] = ["beeabad2-f90b-4507-ab6a-53a9ff801f3e"]
        row["corroborating_owner_keys"] = ["openfootball_project"]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )


    @patch("read_only_research_rpc._rpc")
    def test_rejects_third_source_instead_of_normalizing_to_primary_control_pair(self, rpc):
        row = self.row()
        row["independent_owner_count"] = 3
        row["corroborating_upstream_owner_ids"] = ["374cea6d-db35-42c3-9e93-af7ca5da1b1a", "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3", "third-owner"]
        row["corroborating_source_ids"] = ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9", "third-source"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project", "third"]
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB", "Third"]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_tennis_pair_without_reviewed_primary_control_roles_is_rejected(self, rpc):
        row = {
            "sport": "TENNIS", "competition": "ATP", "match_date": "2026-11-20",
            "entity_type": "player", "entity_name": "Player A", "opponent_name": "Player B",
            "result": "W", "score": "6-4 6-4", "independent_owner_count": 2,
            "corroborating_upstream_owner_ids": ["owner-a", "owner-b"],
            "corroborating_source_ids": ["source-a", "source-b"],
            "corroborating_owner_keys": ["owner-a", "owner-b"],
            "corroborating_sources": ["Provider A", "Provider B"],
            "canonical_event_key": "tennis-event-1", "canonical_entity_key": "player-a",
            "latest_collected_at_utc": "2026-11-21T00:00:00Z", "prediction_eligible": False,
        }
        payload = self.bundle([], sport="TENNIS")
        payload["verified_entity_match_history"] = {"total": 1, "rows": [row]}
        rpc.return_value = payload
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle("TENNIS", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100)

    @patch("read_only_research_rpc._rpc")
    @patch("read_only_research_rpc.exact_primary_control", return_value=True)
    def test_team_sports_reject_non_team_verified_entity(self, role_gate, rpc):
        row = {
            "sport": "NBA", "competition": "NBA", "match_date": "2026-11-20",
            "entity_type": "athlete", "entity_name": "Player A", "opponent_name": "Player B",
            "result": "W", "score": "110-100", "independent_owner_count": 2,
            "corroborating_upstream_owner_ids": ["owner-a", "owner-b"],
            "corroborating_source_ids": ["source-a", "source-b"],
            "corroborating_owner_keys": ["owner-a", "owner-b"],
            "corroborating_sources": ["Provider A", "Provider B"],
            "canonical_event_key": "nba-event-1", "canonical_entity_key": "player-a",
            "latest_collected_at_utc": "2026-11-21T00:00:00Z", "prediction_eligible": False,
        }
        payload = self.bundle([], sport="NBA")
        payload["verified_entity_match_history"] = {"total": 1, "rows": [row]}
        rpc.return_value = payload
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle("NBA", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100)

    @patch("read_only_research_rpc._rpc")
    def test_rejects_missing_or_invalid_qc_audit(self, rpc):
        cases = []
        missing_audit = self.row()
        missing_audit.pop("qc_audit_id")
        cases.append(("missing audit id", missing_audit))
        expired_audit = self.row()
        expired_audit["qc_expires_at_utc"] = "2026-11-30T23:59:59Z"
        cases.append(("expired audit", expired_audit))
        unresolved = self.row()
        unresolved["qc_unresolved_material_discrepancies"] = 1
        cases.append(("unresolved discrepancy", unresolved))
        for label, bad_row in cases:
            with self.subTest(label=label):
                rpc.return_value = self.bundle([bad_row])
                with self.assertRaises(ResearchDataError):
                    load_research_evidence_bundle(
                        "FOOTBALL", "2026-12-01T00:00:00Z",
                        page_size=250, max_rows_per_table=100,
                    )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_qc_role_fields_that_conflict_with_reviewed_source_roles(self, rpc):
        bad = self.row()
        bad["primary_source_id"] = "3e3d66d5-4889-4202-86ed-5f12d73356d9"
        rpc.return_value = self.bundle([bad])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z",
                page_size=250, max_rows_per_table=100,
            )


if __name__ == "__main__":
    unittest.main()
