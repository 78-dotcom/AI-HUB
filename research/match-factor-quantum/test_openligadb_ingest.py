import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import openligadb_ingest as ingest


CAPTURED = "2026-12-05T00:00:00+00:00"


def sample_match(**changes):
    match = {
        "matchID": 83224,
        "matchDateTimeUTC": "2025-08-22T18:30:00Z",
        "leagueName": "1. Bundesliga",
        "leagueSeason": 2025,
        "matchIsFinished": True,
        "team1": {"teamName": "Home FC", "teamId": 10},
        "team2": {"teamName": "Away FC", "teamId": 20},
        "matchResults": [
            {"resultTypeKind": "HalfTime", "pointsTeam1": 1, "pointsTeam2": 0},
            {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 1},
            {"resultTypeKind": "AfterPenalties", "pointsTeam1": 4, "pointsTeam2": 3},
        ],
    }
    match.update(changes)
    return match


class OpenLigaDBIngestTests(unittest.TestCase):
    def test_selects_after_90_minutes_not_penalties(self):
        row = ingest.normalize_match(sample_match(), CAPTURED)
        self.assertEqual((row["home_score"], row["away_score"]), (2, 1))
        self.assertEqual(row["event_id"], "FOOTBALL:openligadb:83224")
        self.assertEqual(row["start_time_utc"], "2025-08-22T18:30:00+00:00")
        self.assertEqual(row["status"], "FINISHED")

    def test_does_not_guess_legacy_result_type_without_semantic_kind(self):
        match = sample_match(matchResults=[
            {"resultTypeID": 2, "pointsTeam1": 5, "pointsTeam2": 4}
        ])
        row = ingest.normalize_match(match, CAPTURED)
        self.assertIsNone(row["home_score"])
        self.assertIsNone(row["away_score"])
        self.assertEqual(row["status"], "FINISHED_SCORE_UNRESOLVED")

    def test_conflicting_multiple_after90_results_are_not_guessed(self):
        match = sample_match(matchResults=[
            {"resultTypeKind": "After90Minutes", "pointsTeam1": 2, "pointsTeam2": 1},
            {"resultTypeKind": "After90Minutes", "pointsTeam1": 3, "pointsTeam2": 1},
        ])
        row = ingest.normalize_match(match, CAPTURED)
        self.assertIsNone(row["home_score"])

    def test_rejects_timezone_naive_kickoff(self):
        with self.assertRaisesRegex(ValueError, "offset-aware UTC"):
            ingest.normalize_match(sample_match(matchDateTimeUTC=None, matchDateTime="2025-08-22T20:30:00"), CAPTURED)

    def test_rejects_missing_team_and_duplicate_ids(self):
        with self.assertRaises(ValueError):
            ingest.normalize_match(sample_match(team1={}), CAPTURED)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            ingest.normalize_season([sample_match(), sample_match()], CAPTURED)

    def test_rejects_malformed_season_payload(self):
        with self.assertRaises(ValueError):
            ingest.normalize_season({"not": "an array"}, CAPTURED)


if __name__ == "__main__":
    unittest.main()
