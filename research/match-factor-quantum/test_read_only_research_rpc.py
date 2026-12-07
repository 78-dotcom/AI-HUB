import unittest
from unittest.mock import patch

from read_only_research_rpc import load_research_evidence_bundle, ResearchDataError


class ReadOnlyResearchRpcTests(unittest.TestCase):
    def bundle(self, verified_rows):
        return {
            "sport_filter": "FOOTBALL",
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
            "independent_owner_count": 3,
            "corroborating_upstream_owner_ids": ["owner-openfootball", "owner-openligadb", "owner-third"],
            "entity_type": "team",
            "corroborating_sources": ["OpenFootball", "OpenLigaDB", "Independent Control"],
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
        self.assertEqual(result["verified_score_history"][0]["eligibility_status"], "verified_3source_research_only")
        self.assertFalse(result["prediction_eligible"])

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


if __name__ == "__main__":
    unittest.main()
