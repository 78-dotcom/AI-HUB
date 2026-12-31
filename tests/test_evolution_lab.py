import os
import unittest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient

import web_app
from evolution_lab import EvolutionBody, estimate_cost, _next_candidate


def model(mid, in_price=1.0, out_price=2.0):
    return {
        "id": mid, "model": mid, "base_url": "https://provider.invalid/v1",
        "api_key": "test-secret", "input_modalities": ["text"],
        "input_cost_per_1m_usd": in_price,
        "output_cost_per_1m_usd": out_price,
    }


class EvolutionSchemaTests(unittest.TestCase):
    def test_requires_two_distinct_models_and_four_cases(self):
        case = {"task": "Explain a technical concept.", "criteria": "Accuracy and clarity."}
        with self.assertRaises(Exception):
            EvolutionBody(objective="Improve reliability", model_ids=["x", "x"],
                          benchmark=[case] * 4)
        with self.assertRaises(Exception):
            EvolutionBody(objective="Improve reliability", model_ids=["x", "y"],
                          benchmark=[case] * 3)

    def test_candidate_selector_cycles_through_distinct_strategies(self):
        selected = {_next_candidate("research")["id"] for _ in range(3)}
        self.assertEqual(len(selected), 3)

    def test_cost_estimate_increases_with_case_count(self):
        a, b = model("a"), model("b")
        self.assertGreater(estimate_cost(a, b, 6), estimate_cost(a, b, 4))

    def test_missing_pricing_fails_closed(self):
        with self.assertRaises(ValueError):
            estimate_cost(model("a", None), model("b"), 4)


class EvolutionRouteTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "HUB_ACCESS_PASSWORD": "test-password",
            "HUB_SESSION_SECRET": "test-secret",
        }, clear=False)
        self.env.start()
        self.client = TestClient(web_app.app)
        self.client.post("/api/login", json={"password": "test-password"})

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def payload(self):
        case = {"task": "Explain why independent testing matters.",
                "criteria": "Explain error detection and correlated failure risks."}
        return {
            "objective": "Improve factual reliability",
            "model_ids": ["p:solver", "p:judge"],
            "benchmark": [case] * 4,
            "budget_cap_usd": 0.15,
        }

    def test_requires_authentication(self):
        client = TestClient(web_app.app)
        response = client.post("/api/evolution/run", json=self.payload())
        client.close()
        self.assertEqual(response.status_code, 401)


    def test_candidate_requires_holdout_improvement_before_promotion(self):
        models = {"p:solver": model("solver"), "p:judge": model("judge")}
        sequence = [
            {"score": 6.0, "reason": "baseline"},
            {"score": 6.0, "reason": "baseline"},
            {"score": 8.0, "reason": "candidate"},
            {"score": 8.0, "reason": "candidate"},
            {"score": 6.0, "reason": "holdout baseline"},
            {"score": 6.0, "reason": "holdout baseline"},
            {"score": 6.2, "reason": "holdout candidate"},
            {"score": 6.2, "reason": "holdout candidate"},
        ]
        async def fake_score(*args, **kwargs):
            return sequence.pop(0)
        with patch("evolution_lab._models", return_value=models):
            with patch("evolution_lab._score_case", new=AsyncMock(side_effect=fake_score)):
                response = self.client.post("/api/evolution/run", json=self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["promoted"])
        self.assertEqual(response.json()["status"], "candidate_rejected")
        self.assertIsNotNone(response.json()["holdout"])

    def test_promotes_only_when_development_and_holdout_both_improve(self):
        models = {"p:solver": model("solver"), "p:judge": model("judge")}
        sequence = [
            {"score": 6.0, "reason": "baseline"},
            {"score": 6.0, "reason": "baseline"},
            {"score": 8.0, "reason": "candidate"},
            {"score": 8.0, "reason": "candidate"},
            {"score": 6.0, "reason": "holdout baseline"},
            {"score": 6.0, "reason": "holdout baseline"},
            {"score": 8.0, "reason": "holdout candidate"},
            {"score": 8.0, "reason": "holdout candidate"},
        ]
        async def fake_score(*args, **kwargs):
            return sequence.pop(0)
        with patch("evolution_lab._models", return_value=models):
            with patch("evolution_lab._score_case", new=AsyncMock(side_effect=fake_score)):
                response = self.client.post("/api/evolution/run", json=self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["promoted"])
        self.assertEqual(response.json()["status"], "candidate_promoted")

    def test_rejects_over_budget_before_provider_calls(self):
        models = {"p:solver": model("solver"), "p:judge": model("judge")}
        with patch("evolution_lab._models", return_value=models):
            with patch("evolution_lab.httpx.AsyncClient") as provider:
                payload = self.payload()
                payload["budget_cap_usd"] = 0.0000001
                response = self.client.post("/api/evolution/run", json=payload)
        self.assertEqual(response.status_code, 402)
        provider.assert_not_called()


if __name__ == "__main__":
    unittest.main()
