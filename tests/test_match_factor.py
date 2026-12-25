import unittest

from fastapi.testclient import TestClient

import web_app


class MatchFactorDisabledTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(web_app.app)

    def tearDown(self):
        self.client.close()

    def test_match_factor_page_is_not_registered(self):
        response = self.client.get("/match-factor")
        self.assertEqual(response.status_code, 404)

    def test_match_factor_api_is_not_registered(self):
        for path in (
            "/api/match-factor/status",
            "/api/match-factor/sports",
            "/api/match-factor/odds",
            "/api/search/mfq-discover",
            "/assets/match-factor.html",
            "/assets/match_factor_api.py",
        ):
            with self.subTest(path=path):
                response = self.client.post(path, json={}) if path == "/api/search/mfq-discover" else self.client.get(path)
                self.assertEqual(response.status_code, 404)

    def test_ai_hub_health_remains_available(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "app": "AI HUB"})


if __name__ == "__main__":
    unittest.main()
