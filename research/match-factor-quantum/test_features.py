"""Regression tests for point-in-time feature availability."""
import importlib.util
from pathlib import Path
import unittest

MODULE_PATH = Path(__file__).with_name("features.py")
SPEC = importlib.util.spec_from_file_location("match_factor_features", MODULE_PATH)
features = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(features)


class PointInTimeFeatureTests(unittest.TestCase):
    def setUp(self):
        self.target = {
            "event_id": "target", "sport": "FOOTBALL",
            "start_time_utc": "2026-12-20T20:00:00Z",
            "home_name": "Alpha", "away_name": "Beta",
            "status": "SCHEDULED", "home_score": None, "away_score": None,
        }

    def event(self, event_id, start, captured, home="Alpha", away="Gamma",
              home_score=2, away_score=0):
        return {
            "event_id": event_id, "sport": "FOOTBALL",
            "start_time_utc": start, "captured_at_utc": captured,
            "home_name": home, "away_name": away, "status": "FINISHED",
            "home_score": home_score, "away_score": away_score,
        }

    def test_uses_result_captured_before_target_kickoff(self):
        prior = self.event("prior", "2026-12-19T15:00:00Z",
                           "2026-12-19T17:00:00Z")
        result = features.build_team_features([prior, self.target], "target", n=10)
        self.assertEqual(result["teams"]["Alpha"]["sample_size"], 1)

    def test_excludes_result_captured_after_target_kickoff(self):
        late = self.event("late", "2026-12-19T15:00:00Z",
                          "2026-12-20T21:00:00Z")
        result = features.build_team_features([late, self.target], "target", n=10)
        self.assertEqual(result["teams"]["Alpha"]["sample_size"], 0)

    def test_excludes_result_captured_before_its_own_start(self):
        impossible = self.event("impossible", "2026-12-19T15:00:00Z",
                                "2026-12-19T14:00:00Z")
        result = features.build_team_features([impossible, self.target], "target", n=10)
        self.assertEqual(result["teams"]["Alpha"]["sample_size"], 0)

    def test_excludes_missing_capture_timestamp(self):
        missing = self.event("missing", "2026-12-19T15:00:00Z", None)
        result = features.build_team_features([missing, self.target], "target", n=10)
        self.assertEqual(result["teams"]["Alpha"]["sample_size"], 0)

    def test_excludes_match_starting_at_target_kickoff(self):
        same_time = self.event("same", "2026-12-20T20:00:00Z",
                               "2026-12-20T21:00:00Z")
        result = features.build_team_features([same_time, self.target], "target", n=10)
        self.assertEqual(result["teams"]["Alpha"]["sample_size"], 0)

    def test_late_result_does_not_change_elo_at_later_historical_kickoff(self):
        # Delta's earlier win is not captured until after Alpha's match starts.
        earlier_late_capture = self.event(
            "earlier", "2026-12-18T10:00:00Z", "2026-12-18T13:00:00Z",
            home="Delta", away="Gamma", home_score=3, away_score=0,
        )
        later_match = self.event(
            "later", "2026-12-18T12:00:00Z", "2026-12-18T14:00:00Z",
            home="Alpha", away="Delta", home_score=1, away_score=1,
        )
        result = features.build_team_features(
            [earlier_late_capture, later_match, self.target], "target", n=10
        )
        alpha_game = result["teams"]["Alpha"]["last_games"][0]
        self.assertEqual(alpha_game["opponent"], "Delta")
        self.assertEqual(alpha_game["opponent_pre_game_elo"], 1500.0)


if __name__ == "__main__":
    unittest.main()
