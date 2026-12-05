import importlib.util
import io
import sys
import unittest
import urllib.error
from unittest import mock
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
    def test_ingestion_is_blocked_without_structured_rights_approval(self):
        with self.assertRaises(PermissionError):
            ingest.sync_season("bl1", 2025, "unused.sqlite")

    def test_documented_real_response_shape_bayern_leipzig(self):
        # Shape and values published in the OpenLigaDB API example; score is
        # independently corroborated by OpenFootball and Bayern's match report.
        match = {
            "matchID": 77256,
            "matchDateTimeUTC": "2025-08-22T18:30:00Z",
            "leagueName": "1. Fußball-Bundesliga 2025/2026",
            "leagueSeason": 2025,
            "matchIsFinished": True,
            "team1": {"teamName": "FC Bayern München", "teamId": 40},
            "team2": {"teamName": "RB Leipzig", "teamId": 1635},
            "matchResults": [
                {"resultTypeKind": "HalfTime", "pointsTeam1": 3, "pointsTeam2": 0},
                {"resultTypeKind": "After90Minutes", "pointsTeam1": 6, "pointsTeam2": 0},
            ],
        }
        row = ingest.normalize_match(match, CAPTURED)
        self.assertEqual((row["home_name"], row["away_name"]), ("FC Bayern München", "RB Leipzig"))
        self.assertEqual((row["home_score"], row["away_score"]), (6, 0))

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


    def test_request_retries_rate_limit_and_identifies_application(self):
        class FakeResponse:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc, tb):
                return False
            def read(self):
                return b"[]"

        attempts = []
        rate_limit = urllib.error.HTTPError(
            "https://api.openligadb.de/test", 429, "Too Many Requests",
            {"Retry-After": "1"}, io.BytesIO(b"rate limited")
        )

        def fake_open(request, timeout):
            attempts.append(request)
            if len(attempts) == 1:
                raise rate_limit
            return FakeResponse()

        with mock.patch.object(ingest.urllib.request, "urlopen", side_effect=fake_open), \
             mock.patch.object(ingest.time, "sleep") as sleep:
            payload, status = ingest._request_json("https://api.openligadb.de/test")

        self.assertEqual(payload, [])
        self.assertEqual(status, 200)
        self.assertIn("github.com/78-dotcom/AI-HUB/issues", attempts[0].get_header("User-agent"))
        sleep.assert_called_once_with(1.0)



if __name__ == "__main__":
    unittest.main()
