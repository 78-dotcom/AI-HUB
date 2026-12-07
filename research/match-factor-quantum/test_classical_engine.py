import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from classical_engine import ClassicalCandidate, score_candidate


def evidence_pair(name):
    return [
        {
            "source_id": "11111111-1111-4111-8111-111111111111",
            "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "captured_at_utc": "2026-12-02T16:30:00Z",
            "url": f"https://primary.example/{name}",
        },
        {
            "source_id": "22222222-2222-4222-8222-222222222222",
            "upstream_owner_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            "captured_at_utc": "2026-12-02T16:30:00Z",
            "url": f"https://control.example/{name}",
        },
    ]


class ClassicalScoringTests(unittest.TestCase):
    def make_candidate(self):
        return ClassicalCandidate(
            id="pick-1",
            sport="NHL",
            event_id="game-1",
            event_start_utc="2026-12-03T19:00:00Z",
            captured_at_utc="2026-12-02T17:00:00Z",
            factors={
                "statistics_form": 8,
                "lineups_injuries": 7,
                "tactics_opponent": 6,
                "motivation_psychology": 8,
                "fatigue_schedule": 7,
                "odds_movement": 6,
            },
            upset_scenario={
                "opponent_scoring_routes": 3,
                "favorite_reaction_after_conceding": 8,
                "counterattack_vulnerability": 2,
                "substitutions_depth": 7,
                "favorite_not_scoring_first_risk": 3,
            },
            evidence_refs={
                "statistics_form": evidence_pair("stats"),
                "lineups_injuries": evidence_pair("lineups"),
                "tactics_opponent": evidence_pair("tactics"),
                "motivation_psychology": evidence_pair("motivation"),
                "fatigue_schedule": evidence_pair("schedule"),
                "odds_movement": evidence_pair("odds"),
            },
        )

    def test_weighted_score_and_upset_scenario_are_separate(self):
        result = score_candidate(self.make_candidate())
        self.assertAlmostEqual(result["classical_score_100"], 72.0)
        self.assertEqual(result["upset_risk_level"], "LOW")
        self.assertIsNone(result["probability"])
        self.assertTrue(result["evidence_complete"])

    def test_missing_source_evidence_is_flagged(self):
        candidate = self.make_candidate()
        candidate.evidence_refs.pop("lineups_injuries")
        result = score_candidate(candidate)
        self.assertFalse(result["evidence_complete"])
        self.assertEqual(result["missing_evidence"], ["lineups_injuries"])

    def test_classical_scoring_accepts_all_eight_directions(self):
        for sport in ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"):
            data = self.make_candidate().model_dump()
            data["sport"] = sport
            self.assertEqual(ClassicalCandidate(**data).sport, sport)

    def test_evidence_captured_after_candidate_snapshot_is_rejected(self):
        data = self.make_candidate().model_dump()
        data["evidence_refs"]["statistics_form"][0]["captured_at_utc"] = "2026-12-02T18:00:00Z"
        with self.assertRaises(ValueError):
            ClassicalCandidate(**data)

    def test_post_start_snapshot_is_rejected(self):
        data = self.make_candidate().model_dump()
        data["captured_at_utc"] = "2026-12-03T19:00:00Z"
        with self.assertRaises(ValueError):
            ClassicalCandidate(**data)

    def test_high_upset_risk_is_visible(self):
        candidate = self.make_candidate()
        candidate.upset_scenario.opponent_scoring_routes = 10
        candidate.upset_scenario.favorite_reaction_after_conceding = 0
        candidate.upset_scenario.counterattack_vulnerability = 10
        candidate.upset_scenario.substitutions_depth = 0
        candidate.upset_scenario.favorite_not_scoring_first_risk = 10
        result = score_candidate(candidate)
        self.assertEqual(result["upset_risk_level"], "HIGH")
        self.assertGreaterEqual(result["upset_risk_100"], 60)


if __name__ == "__main__":
    unittest.main()
