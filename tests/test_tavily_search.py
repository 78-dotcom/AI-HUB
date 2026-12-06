import os
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

import web_app
from web.tavily_search_api import DISCOVERY_DIRECTIONS


class _FakeResponse:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "answer": "A concise answer.",
            "response_time": 0.42,
            "results": [
                {
                    "title": "Example source",
                    "url": "https://example.com/article",
                    "content": "Relevant source text.",
                    "score": 0.91,
                    "published_date": "2026-12-05",
                },
                {"title": "Unsafe URL", "url": "javascript:alert(1)", "content": "Ignore"},
            ],
        }


class _FakeAsyncClient:
    last_payload = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, json):
        type(self).last_payload = json
        return _FakeResponse()


class TavilySearchTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "HUB_ACCESS_PASSWORD": "correct-horse-battery",
            "HUB_SESSION_SECRET": "test-session-secret",
            "TAVILY_API_KEY": "test-tavily-secret",
        }, clear=False)
        self.env.start()
        self.client = TestClient(web_app.app)
        self.client.post("/api/login", json={"password": "correct-horse-battery"})

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_status_requires_authentication(self):
        client = TestClient(web_app.app)
        try:
            response = client.get("/api/search/status")
            self.assertEqual(response.status_code, 401)
        finally:
            client.close()

    def test_status_reports_configuration_without_exposing_key(self):
        response = self.client.get("/api/search/status")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["configured"])
        self.assertNotIn("test-tavily-secret", response.text)

    def test_search_normalizes_results_and_does_not_return_credentials(self):
        with patch("web.tavily_search_api.httpx.AsyncClient", _FakeAsyncClient):
            response = self.client.post(
                "/api/search",
                json={"query": "latest AI research", "max_results": 3},
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["provider"], "Tavily")
        self.assertEqual(data["answer"], "A concise answer.")
        self.assertEqual(len(data["results"]), 1)
        self.assertEqual(data["results"][0]["url"], "https://example.com/article")
        self.assertNotIn("test-tavily-secret", response.text)
        self.assertEqual(_FakeAsyncClient.last_payload["api_key"], "test-tavily-secret")
        self.assertFalse(_FakeAsyncClient.last_payload["include_raw_content"])

    def test_discovery_endpoint_always_runs_all_eight_directions(self):
        with patch(
            "web.tavily_search_api.run_match_factor_discovery",
            new_callable=AsyncMock,
            return_value={"directions_requested": 8, "directions": []},
        ) as discovery:
            response = self.client.post(
                "/api/search/mfq-discover",
                json={"directions": ["NBA"], "max_results": 2},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["directions_requested"], 8)
        discovery.assert_awaited_once_with(list(DISCOVERY_DIRECTIONS), 2, "advanced")

    def test_discovery_endpoint_default_is_a_full_eight_direction_sweep(self):
        with patch(
            "web.tavily_search_api.run_match_factor_discovery",
            new_callable=AsyncMock,
            return_value={"directions_requested": 8, "directions": []},
        ) as discovery:
            response = self.client.post("/api/search/mfq-discover", json={})
        self.assertEqual(response.status_code, 200)
        discovery.assert_awaited_once_with(list(DISCOVERY_DIRECTIONS), 5, "advanced")

    def test_search_rejects_invalid_query_and_result_limit(self):
        short = self.client.post("/api/search", json={"query": "x"})
        too_many = self.client.post("/api/search", json={"query": "valid query", "max_results": 99})
        self.assertEqual(short.status_code, 422)
        self.assertEqual(too_many.status_code, 422)

    def test_search_requires_authentication(self):
        client = TestClient(web_app.app)
        try:
            response = client.post("/api/search", json={"query": "valid query"})
            self.assertEqual(response.status_code, 401)
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
