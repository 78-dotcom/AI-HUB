import unittest
from unittest.mock import patch

from read_only_research_rpc import load_research_evidence_bundle, ResearchDataError


class ReadOnlyResearchRpcTests(unittest.TestCase):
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
            "corroborating_upstream_owner_ids": ["owner-openfootball", "owner-openligadb"],
            "corroborating_sources": ["OpenFootball", "OpenLigaDB"],
            "corroborating_source_ids": ["source-openfootball", "source-openligadb"],
                "corroborating_source_match_ids": ["OPENFOOTBALL|match-1", "OPENLIGADB|match-1"],
            "corroborating_owner_keys": ["openfootball_project", "openligadb_project"],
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
    def test_rejects_three_distinct_upstream_owners(self, rpc):
        row = self.row()
        row["independent_owner_count"] = 3
        row["corroborating_upstream_owner_ids"] = ["owner-a", "owner-b"]
        row["corroborating_sources"] = ["Provider A", "Provider B"]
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
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )


    @patch("read_only_research_rpc._rpc")
    def test_accepts_verified_score_row_with_exactly_two_owners(self, rpc):
        row = self.row()
        row["independent_owner_count"] = 2
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb"]
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_source_ids"] = ["source-openfootball", "source-openligadb"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project"]
        rpc.return_value = self.bundle([row])
        result = load_research_evidence_bundle(
            "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
        )
        self.assertEqual(len(result["verified_score_history"]), 1)

    @patch("read_only_research_rpc._rpc")
    def test_rejects_verified_row_without_exact_two_source_ids(self, rpc):
        row = self.row()
        row["corroborating_source_ids"] = ["source-openfootball"]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_rejects_verified_row_without_two_owner_registry_keys(self, rpc):
        row = self.row()
        row["corroborating_owner_keys"] = ["openfootball_project"]
        rpc.return_value = self.bundle([row])
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle(
                "FOOTBALL", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100
            )

    @patch("read_only_research_rpc._rpc")
    def test_tennis_verified_history_accepts_player_entity_type(self, rpc):
        row = {
            "sport": "TENNIS", "competition": "ATP", "match_date": "2026-11-20",
            "entity_type": "player", "entity_name": "Player A", "opponent_name": "Player B",
            "result": "W", "score": "6-4 6-4", "independent_owner_count": 2,
            "corroborating_upstream_owner_ids": ["owner-a", "owner-b"],
            "corroborating_sources": ["Provider A", "Provider B"],
            "corroborating_source_ids": ["source-a", "source-b"],
            "corroborating_source_match_ids": ["provider-a-match-1", "provider-b-match-1"],
            "corroborating_owner_keys": ["owner-key-a", "owner-key-b"],
            "canonical_event_key": "tennis-event-1", "canonical_entity_key": "player-a",
            "latest_collected_at_utc": "2026-11-21T00:00:00Z", "prediction_eligible": False,
        }
        payload = self.bundle([], sport="TENNIS")
        payload["verified_entity_match_history"] = {"total": 1, "rows": [row]}
        rpc.return_value = payload
        result = load_research_evidence_bundle("TENNIS", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100)
        self.assertEqual(len(result["verified_entity_match_history"]), 1)
        self.assertEqual(result["verified_entity_match_history"][0]["eligibility_status"], "verified_1plus1_research_only")

    @patch("read_only_research_rpc._rpc")
    def test_team_sports_reject_non_team_verified_entity(self, rpc):
        row = {
            "sport": "NBA", "competition": "NBA", "match_date": "2026-11-20",
            "entity_type": "athlete", "entity_name": "Player A", "opponent_name": "Player B",
            "result": "W", "score": "110-100", "independent_owner_count": 2,
            "corroborating_upstream_owner_ids": ["owner-a", "owner-b"],
            "corroborating_sources": ["Provider A", "Provider B"],
            "corroborating_source_ids": ["source-a", "source-b"],
            "corroborating_owner_keys": ["owner-key-a", "owner-key-b"],
            "canonical_event_key": "nba-event-1", "canonical_entity_key": "player-a",
            "latest_collected_at_utc": "2026-11-21T00:00:00Z", "prediction_eligible": False,
        }
        payload = self.bundle([], sport="NBA")
        payload["verified_entity_match_history"] = {"total": 1, "rows": [row]}
        rpc.return_value = payload
        with self.assertRaises(ResearchDataError):
            load_research_evidence_bundle("NBA", "2026-12-01T00:00:00Z", page_size=250, max_rows_per_table=100)

if __name__ == "__main__":
    unittest.main()
