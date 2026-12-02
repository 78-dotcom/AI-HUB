import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from archive_api import create_archive_router


class PredictionArchiveApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(create_archive_router())
        self.client = TestClient(app)
        self.env = patch.dict(os.environ, {
            "MFQ_ARCHIVE_API_KEY": "test-key-" + ("x" * 48),
        }, clear=False)
        self.env.start()
        os.environ.pop("MFQ_ARCHIVE_DATABASE_URL", None)
        self.headers = {"Authorization": "Bearer " + os.environ["MFQ_ARCHIVE_API_KEY"]}

    def tearDown(self):
        self.env.stop()
        os.environ.pop("MFQ_ARCHIVE_DATABASE_URL", None)

    def valid_prediction(self):
        return {
            "event_id": "test-event-001",
            "sport": "nba",
            "market": "moneyline",
            "kickoff_utc": "2099-12-10T20:00:00Z",
            "prediction_time_utc": "2099-12-10T18:00:00Z",
            "probabilities": {"home": 0.6, "away": 0.4},
            "model_name": "baseline",
            "model_version": "0.1.0",
            "data_sources": [{
                "name": "licensed-test-source",
                "captured_at_utc": "2099-12-10T17:50:00Z",
                "rights_verified": True,
            }],
        }

    def test_requires_bearer_key(self):
        response = self.client.get("/api/archive/status")
        self.assertEqual(response.status_code, 401)

    def test_missing_database_is_fail_closed(self):
        response = self.client.get("/api/archive/status", headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertIn("database is not configured", response.json()["detail"])

    def test_missing_api_key_configuration_fails_closed(self):
        os.environ.pop("MFQ_ARCHIVE_API_KEY", None)
        response = self.client.get("/api/archive/status")
        self.assertEqual(response.status_code, 503)

    def test_rejects_probability_sum_before_database_access(self):
        payload = self.valid_prediction()
        payload["probabilities"] = {"home": 0.7, "away": 0.4}
        response = self.client.post("/api/archive/predictions", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertIn("sum to 1", response.text)

    def test_rejects_boolean_probability_before_numeric_coercion(self):
        payload = self.valid_prediction()
        payload["probabilities"] = {"home": True, "away": 0.0}
        response = self.client.post("/api/archive/predictions", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertIn("not boolean", response.text)

    def test_rejects_naive_prediction_timestamp(self):
        payload = self.valid_prediction()
        payload["kickoff_utc"] = "2099-12-10T20:00:00"
        response = self.client.post("/api/archive/predictions", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertIn("timezone", response.text)

    def test_rejects_boolean_or_invalid_odds(self):
        payload = {
            "prediction_id": "00000000-0000-4000-8000-000000000001",
            "bookmaker": "TestBook",
            "captured_at_utc": "2099-12-10T19:00:00Z",
            "odds": {"home": True, "away": 2.2},
            "source_name": "test-source",
        }
        response = self.client.post("/api/archive/odds", json=payload, headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertIn("not boolean", response.text)


if __name__ == "__main__":
    unittest.main()
