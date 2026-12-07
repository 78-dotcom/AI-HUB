import json
import unittest
from unittest.mock import patch

import fivb_vis


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class FIVBVisTests(unittest.TestCase):
    def test_fetch_matches_normalizes_official_team_and_score_data(self):
        payload = {
            "data": [{
                "no": 7604,
                "dateTimeUtc": "2026-12-07T18:00:00Z",
                "matchPointsA": 3,
                "matchPointsB": 1,
                "setsResultsText": "25-21, 22-25, 25-18, 25-19",
                "statusText": "Finished",
                "teamA": {"no": 3235, "code": "BRA", "name": "Brazil"},
                "teamB": {"no": 3241, "code": "FRA", "name": "France"},
                "tournament": {"name": "Nations League", "code": "VNL"},
            }],
            "nbItems": 1,
            "version": 123,
        }
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["body"] = request.data.decode("utf-8")
            captured["headers"] = dict(request.header_items())
            captured["timeout"] = timeout
            return FakeResponse(json.dumps(payload).encode("utf-8"))

        with patch.dict("os.environ", {"MFQ_FIVB_RIGHTS_CLEARED": "true"}, clear=True), patch.object(fivb_vis.urllib.request, "urlopen", side_effect=fake_urlopen):
            result = fivb_vis.fetch_fivb_matches("20261207")

        self.assertEqual(result["match_count"], 1)
        self.assertEqual(result["matches"][0]["teamA"]["name"], "Brazil")
        self.assertEqual(result["matches"][0]["teamB"]["name"], "France")
        self.assertEqual(result["matches"][0]["score"]["setsA"], 3)
        self.assertEqual(result["matches"][0]["score"]["setsB"], 1)
        self.assertFalse(result["matches"][0]["prediction_eligible"])
        self.assertIn("FirstDate%3D%222026-12-07", captured["body"])
        self.assertIn("LastDate%3D%222026-12-07", captured["body"])
        self.assertEqual(captured["timeout"], 30)

    def test_feed_is_blocked_without_rights_clearance(self):
        with patch.dict("os.environ", {"MFQ_FIVB_RIGHTS_CLEARED": "false"}, clear=True), patch.object(
            fivb_vis.urllib.request, "urlopen"
        ) as fetch:
            with self.assertRaises(fivb_vis.FIVBVisError):
                fivb_vis.fetch_fivb_matches("20261207")
        fetch.assert_not_called()

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(ValueError):
            fivb_vis.fetch_fivb_matches("2026-12-07")


if __name__ == "__main__":
    unittest.main()
