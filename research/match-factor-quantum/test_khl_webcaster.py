import unittest
from unittest.mock import patch

import khl_webcaster


class KHLWebcasterTests(unittest.TestCase):
    def test_fetch_matches_resolves_season_and_filters_moscow_date(self):
        day_start = 1796590800
        stages = {
            "data": [{
                "season": 2027,
                "type": "regular",
                "stage_id": 407,
                "tournament_id": 1436,
            }]
        }
        events = {
            "data": [
                {
                    "id": 1001,
                    "khl_id": 9001,
                    "event_start_at": (day_start + 3600) * 1000,
                    "team_a_id": 11,
                    "team_a_khl_id": 111,
                    "team_a_name": "Home Club",
                    "team_b_id": 22,
                    "team_b_khl_id": 222,
                    "team_b_name": "Away Club",
                    "stage_name": "Regular 2026/2027",
                    "game_state_key": None,
                },
                {
                    "id": 1002,
                    "khl_id": 9002,
                    "event_start_at": (day_start + 86400 + 3600) * 1000,
                    "team_a_name": "Next Day Home",
                    "team_b_name": "Next Day Away",
                },
            ]
        }
        with patch.dict("os.environ", {"MFQ_KHL_RIGHTS_CLEARED": "true"}, clear=True), patch.object(khl_webcaster, "_get_json", side_effect=[stages, events]) as fetch:
            result = khl_webcaster.fetch_khl_matches("20261207")

        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(result["season"], 2027)
        self.assertEqual(result["stage_id"], 407)
        self.assertEqual(result["tournament_id"], 1436)
        self.assertEqual(result["match_count"], 1)
        self.assertEqual(result["matches"][0]["teamA"]["name"], "Home Club")
        self.assertEqual(result["matches"][0]["teamB"]["name"], "Away Club")
        self.assertFalse(result["matches"][0]["prediction_eligible"])

    def test_feed_is_blocked_without_rights_clearance(self):
        with patch.dict("os.environ", {"MFQ_KHL_RIGHTS_CLEARED": "false"}, clear=True), patch.object(
            khl_webcaster, "_get_json"
        ) as fetch:
            with self.assertRaises(khl_webcaster.KHLWebcasterError):
                khl_webcaster.fetch_khl_matches("20261207")
        fetch.assert_not_called()

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            khl_webcaster.fetch_khl_matches("2026-12-07")


if __name__ == "__main__":
    unittest.main()
