import unittest
from datetime import datetime, timedelta, timezone

import features


class LastTwentyFeatureTests(unittest.TestCase):
    def make_event(self, event_id, when, home, away, home_score, away_score, status="FINISHED"):
        return {
            "event_id": event_id,
            "sport": "FOOTBALL",
            "competition": "Premier League",
            "start_time_utc": when.isoformat(),
            "home_name": home,
            "away_name": away,
            "home_score": home_score,
            "away_score": away_score,
            "status": status,
        }

    def setUp(self):
        base = datetime(2026, 11, 1, 18, tzinfo=timezone.utc)
        self.events = []
        for i in range(21):
            when = base + timedelta(days=i)
            self.events.append(self.make_event(
                f"A-{i}", when, "Team A", f"Opponent A{i}", 2 + i % 2, 1
            ))
            self.events.append(self.make_event(
                f"B-{i}", when + timedelta(hours=1), f"Opponent B{i}", "Team B", 0, 1 + i % 2
            ))
        self.target_time = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)
        self.events.append(self.make_event(
            "target", self.target_time, "Team A", "Team B", None, None, "SCHEDULED"
        ))
        self.events.append(self.make_event(
            "future", self.target_time + timedelta(days=1), "Team A", "Team B", 9, 0
        ))

    def test_default_window_is_last_twenty_completed_games(self):
        result = features.build_team_features(self.events, "target")
        self.assertEqual(result["lookback"], 20)
        self.assertEqual(result["teams"]["Team A"]["sample_size"], 20)
        self.assertEqual(result["teams"]["Team B"]["sample_size"], 20)
        self.assertEqual(len(result["teams"]["Team A"]["last_games"]), 20)
        self.assertEqual(len(result["teams"]["Team B"]["last_games"]), 20)
        self.assertNotIn("Opponent A0", [g["opponent"] for g in result["teams"]["Team A"]["last_games"]])
        self.assertIsNone(result["teams"]["Team A"]["data_warning"])

    def test_future_and_unfinished_rows_do_not_enter_history(self):
        self.events.append(self.make_event(
            "unfinished", self.target_time - timedelta(hours=1),
            "Team A", "Unfinished Opponent", 3, 0, "IN_PROGRESS"
        ))
        result = features.build_team_features(self.events, "target")
        team_a_games = result["teams"]["Team A"]["last_games"]
        self.assertEqual(len(team_a_games), 20)
        self.assertNotIn("Unfinished Opponent", [g["opponent"] for g in team_a_games])

    def test_history_does_not_mix_other_competitions(self):
        other_league = self.make_event(
            "cup-A", self.target_time - timedelta(days=1),
            "Team A", "Cup Opponent", 8, 0
        )
        other_league["competition"] = "Domestic Cup"
        self.events.append(other_league)
        result = features.build_team_features(self.events, "target")
        opponents = [game["opponent"] for game in result["teams"]["Team A"]["last_games"]]
        self.assertNotIn("Cup Opponent", opponents)
        self.assertEqual(result["competition"], "Premier League")

    def test_missing_competition_fails_closed(self):
        broken = [dict(row) for row in self.events]
        for row in broken:
            row.pop("competition", None)
        with self.assertRaisesRegex(ValueError, "missing competition"):
            features.build_team_features(broken, "target")

    def test_explicit_lookback_override_still_works(self):
        result = features.build_team_features(self.events, "target", n=5)
        self.assertEqual(result["lookback"], 5)
        self.assertEqual(result["teams"]["Team A"]["sample_size"], 5)


if __name__ == "__main__":
    unittest.main()
