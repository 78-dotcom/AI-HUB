import importlib.util
import sys
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "team_history.py"
SPEC = importlib.util.spec_from_file_location("mfq_team_history", MODULE)
history = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = history
SPEC.loader.exec_module(history)


class TeamHistoryTests(unittest.TestCase):
    def make_event(self, event_id, sport, date, home, away, hs, aws, status="FINISHED"):
        return {
            "event_id": event_id, "sport": sport, "start_time_utc": date,
            "home_name": home, "away_name": away, "home_score": hs,
            "away_score": aws, "status": status,
        }

    def test_all_eight_sports_are_registered(self):
        self.assertEqual(len(history.SPORTS), 8)
        for sport in history.SPORTS:
            target = self.make_event("target", sport, "2026-12-30T12:00:00Z",
                                     "Alpha", "Beta", None, None, "SCHEDULED")
            result = history.build_team_history([target], "target")
            self.assertEqual(result["sport"], sport)
            self.assertEqual(result["lookback"], 20)
            self.assertIs(result["model_eligible"], False)
            self.assertEqual(result["data_provenance"], "local_sqlite_unverified")

    def test_nfl_and_ncaa_are_separate_codes_within_one_direction(self):
        self.assertEqual(history.SPORT_DIRECTION["NFL"], "AMERICAN_FOOTBALL")
        self.assertEqual(history.SPORT_DIRECTION["NCAA_FOOTBALL"], "AMERICAN_FOOTBALL")
        events = [
            self.make_event("nfl", "NFL", "2026-11-01T12:00:00Z", "Alpha", "Rival", 24, 17),
            self.make_event("ncaa", "NCAA_FOOTBALL", "2026-11-02T12:00:00Z", "Alpha", "CollegeRival", 31, 21),
            self.make_event("target", "NFL", "2026-12-01T12:00:00Z", "Alpha", "Beta", None, None, "SCHEDULED"),
        ]
        result = history.build_team_history(events, "target")
        self.assertEqual(result["direction"], "AMERICAN_FOOTBALL")
        self.assertEqual(result["participants"]["Alpha"]["sample_size"], 1)
        self.assertEqual(result["participants"]["Alpha"]["last_games"][0]["event_id"], "nfl")

    def test_twenty_games_are_counted_per_participant_not_pooled(self):
        events = []
        for i in range(25):
            day = f"2026-11-{i+1:02d}T12:00:00Z"
            events.append(self.make_event(f"a{i}", "NBA", day, "Alpha", f"Rival{i}", 100+i, 90))
        for i in range(7):
            day = f"2026-11-{i+1:02d}T13:00:00Z"
            events.append(self.make_event(f"b{i}", "NBA", day, f"RivalB{i}", "Beta", 80, 75))
        target = self.make_event("target", "NBA", "2026-12-01T12:00:00Z",
                                 "Alpha", "Beta", None, None, "SCHEDULED")
        result = history.build_team_history(events + [target], "target")
        self.assertEqual(result["participants"]["Alpha"]["sample_size"], 20)
        self.assertTrue(result["participants"]["Alpha"]["history_complete"])
        self.assertEqual(result["participants"]["Beta"]["sample_size"], 7)
        self.assertFalse(result["participants"]["Beta"]["history_complete"])
        self.assertEqual(result["participants"]["Beta"]["missing_games"], 13)

    def test_future_and_unfinished_events_are_excluded(self):
        events = [
            self.make_event("past", "MLB", "2026-11-01T12:00:00Z", "A", "B", 3, 2),
            self.make_event("unfinished", "MLB", "2026-11-05T12:00:00Z", "A", "C", 4, 1, "IN_PROGRESS"),
            self.make_event("future", "MLB", "2026-12-02T12:00:00Z", "A", "D", 1, 0),
            self.make_event("target", "MLB", "2026-12-01T12:00:00Z", "A", "B", None, None, "SCHEDULED"),
        ]
        result = history.build_team_history(events, "target")
        games = result["participants"]["A"]["last_games"]
        self.assertEqual([g["event_id"] for g in games], ["past"])
        self.assertIn("strictly earlier", result["leakage_guard"])

    def test_history_is_isolated_by_sport(self):
        events = [
            self.make_event("wrong-sport", "NHL", "2026-11-01T12:00:00Z", "A", "C", 5, 0),
            self.make_event("right-sport", "NBA", "2026-11-02T12:00:00Z", "A", "D", 110, 100),
            self.make_event("target", "NBA", "2026-12-01T12:00:00Z", "A", "B", None, None, "SCHEDULED"),
        ]
        result = history.build_team_history(events, "target")
        self.assertEqual(result["participants"]["A"]["sample_size"], 1)
        self.assertEqual(result["participants"]["A"]["last_games"][0]["event_id"], "right-sport")

    def test_timezone_is_mandatory(self):
        with self.assertRaises(ValueError):
            history.parse_dt("2026-11-01T12:00:00")

    def test_unknown_sport_is_rejected(self):
        target = self.make_event("target", "CRICKET", "2026-12-01T12:00:00Z",
                                 "A", "B", None, None, "SCHEDULED")
        with self.assertRaises(ValueError):
            history.build_team_history([target], "target")


if __name__ == "__main__":
    unittest.main()
