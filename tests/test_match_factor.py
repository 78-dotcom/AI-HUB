import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import web_app
from web import match_factor_api


class MatchFactorAccessTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "HUB_ACCESS_PASSWORD": "test-password",
            "HUB_SESSION_SECRET": "test-session-secret",
            "ODDS_API_KEY": "",
        }, clear=False)
        self.env.start()
        self.client = TestClient(web_app.app)

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_match_factor_status_requires_authentication(self):
        response = self.client.get("/api/match-factor/status")
        self.assertEqual(response.status_code, 401)

    def test_match_factor_page_requires_authentication(self):
        response = self.client.get("/match-factor")
        self.assertEqual(response.status_code, 401)

    def test_match_factor_status_never_exposes_api_key(self):
        self.client.post("/api/login", json={"password": "test-password"})
        with patch.dict(os.environ, {"ODDS_API_KEY": "private-test-key"}, clear=False):
            response = self.client.get("/api/match-factor/status")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["configured"])
        self.assertNotIn("private-test-key", response.text)

    def test_verified_history_endpoint_requires_authentication(self):
        response = self.client.get(
            "/api/match-factor/verified-history",
            params={"sport": "NBA", "before_date": "2026-12-03", "entity_keys": ["NBA:TEAM:A"]},
        )
        self.assertEqual(response.status_code, 401)

    def test_verified_history_endpoint_uses_fail_closed_reader(self):
        self.client.post("/api/login", json={"password": "test-password"})
        class Reader:
            def __init__(self):
                self.call = None
            def load_verified_participant_histories(self, sport, before_date, entity_keys, n):
                self.call = (sport, before_date, entity_keys, n)
                return {
                    "sport": sport, "before_date": before_date, "lookback": n,
                    "participants": {key: {"sample_size": 0, "history_complete": False}
                                     for key in entity_keys},
                }
        reader = Reader()
        with patch.object(match_factor_api, "_load_verified_history_module", return_value=reader):
            response = self.client.get(
                "/api/match-factor/verified-history",
                params={
                    "sport": "NBA", "before_date": "2026-12-03",
                    "entity_keys": ["NBA:TEAM:A", "NBA:TEAM:B"], "last": 20,
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["lookback"], 20)
        self.assertFalse(response.json()["participants"]["NBA:TEAM:A"]["history_complete"])
        self.assertEqual(reader.call, ("NBA", "2026-12-03", ["NBA:TEAM:A", "NBA:TEAM:B"], 20))

    def test_verified_history_endpoint_does_not_fallback_on_reader_failure(self):
        self.client.post("/api/login", json={"password": "test-password"})
        with patch.object(match_factor_api, "_load_verified_history_module", side_effect=RuntimeError("secret details")):
            response = self.client.get(
                "/api/match-factor/verified-history",
                params={"sport": "NBA", "before_date": "2026-12-03", "entity_keys": ["NBA:TEAM:A"]},
            )
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("secret details", response.text)

    def test_odds_endpoint_rejects_invalid_market(self):
        self.client.post("/api/login", json={"password": "test-password"})
        response = self.client.get(
            "/api/match-factor/odds?sport_key=icehockey_nhl&markets=outrights"
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
