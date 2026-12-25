import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import web_app

def models():
    return {
        "p:a":{"id":"p:a","model":"a","display_name":"Model A","provider_name":"Provider A",
               "base_url":"https://provider-a.invalid/v1","api_key":"secret-a",
               "input_modalities":["text"],"input_cost_per_1m_usd":1.0,"output_cost_per_1m_usd":2.0},
        "p:b":{"id":"p:b","model":"b","display_name":"Model B","provider_name":"Provider B",
               "base_url":"https://provider-b.invalid/v1","api_key":"secret-b",
               "input_modalities":["text"],"input_cost_per_1m_usd":0.5,"output_cost_per_1m_usd":1.0},
    }

class ModelCompareTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"HUB_ACCESS_PASSWORD":"test-password","HUB_SESSION_SECRET":"test-secret"},clear=False)
        self.env.start()
        self.client=TestClient(web_app.app)
        self.client.post("/api/login",json={"password":"test-password"})
    def tearDown(self):
        self.client.close()
        self.env.stop()
    def payload(self,budget=0.25):
        return {"prompt":"Explain the difference between precision and recall.",
                "model_ids":["p:a","p:b"],"budget_cap_usd":budget}
    def test_requires_authentication(self):
        client=TestClient(web_app.app)
        response=client.post("/api/compare/estimate",json=self.payload())
        client.close()
        self.assertEqual(response.status_code,401)
    def test_estimate_has_no_provider_calls_and_reports_budget(self):
        with patch("model_compare._models",return_value=models()):
            with patch("model_compare._call_model") as call:
                response=self.client.post("/api/compare/estimate",json=self.payload())
                over=self.client.post("/api/compare/estimate",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["provider_calls"],0)
        self.assertTrue(response.json()["within_budget"])
        self.assertEqual(len(response.json()["per_model"]),2)
        self.assertFalse(over.json()["within_budget"])
        call.assert_not_called()
    def test_run_budget_overrun_blocks_provider_calls(self):
        with patch("model_compare._models",return_value=models()):
            with patch("model_compare._call_model") as call:
                response=self.client.post("/api/compare/run",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,402)
        call.assert_not_called()
    def test_duplicate_models_are_rejected(self):
        payload=self.payload()
        payload["model_ids"]=["p:a","p:a"]
        with patch("model_compare._models",return_value=models()):
            response=self.client.post("/api/compare/estimate",json=payload)
        self.assertEqual(response.status_code,400)

    def test_run_compares_models_and_reports_actual_costs(self):
        async def fake_call(model,prompt):
            return ("Answer from "+model["model"],{"prompt_tokens":10,"completion_tokens":20})
        with patch("model_compare._models",return_value=models()):
            with patch("model_compare._call_model",side_effect=fake_call) as call:
                response=self.client.post("/api/compare/run",json=self.payload())
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["status"],"complete")
        self.assertEqual(len(result["results"]),2)
        self.assertIn("Answer from",result["results"][0]["answer"])
        self.assertIsNotNone(result["actual_total_cost_usd"])
        self.assertEqual(call.call_count,2)
        self.assertNotIn("secret-a",response.text)
        self.assertNotIn("provider-a.invalid",response.text)
    def test_partial_result_when_one_provider_fails(self):
        async def fake_call(model,prompt):
            if model["model"]=="a":
                raise RuntimeError("private provider details")
            return ("Answer B",{"prompt_tokens":10,"completion_tokens":20})
        with patch("model_compare._models",return_value=models()):
            with patch("model_compare._call_model",side_effect=fake_call):
                response=self.client.post("/api/compare/run",json=self.payload())
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["status"],"partial")
        self.assertIsNone(response.json()["results"][0]["answer"])
        self.assertNotIn("private provider details",response.text)
    def test_missing_pricing_fails_closed(self):
        configured=models()
        configured["p:b"]["output_cost_per_1m_usd"]=None
        with patch("model_compare._models",return_value=configured):
            response=self.client.post("/api/compare/estimate",json=self.payload())
        self.assertEqual(response.status_code,503)
    def test_compare_page_is_served(self):
        response=self.client.get("/compare")
        self.assertEqual(response.status_code,200)
        self.assertIn("Compare AI models",response.text)

if __name__=="__main__":
    unittest.main()
