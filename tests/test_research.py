import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import web_app

def research_model():
    return {"id":"p:m","model":"m","display_name":"Research Model","base_url":"https://provider.invalid/v1",
            "api_key":"secret","input_modalities":["text"],
            "input_cost_per_1m_usd":1.0,"output_cost_per_1m_usd":2.0}

class DeepResearchTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"HUB_ACCESS_PASSWORD":"test-password","HUB_SESSION_SECRET":"test-secret"},clear=False)
        self.env.start()
        self.client=TestClient(web_app.app)
        self.client.post("/api/login",json={"password":"test-password"})
    def tearDown(self):
        self.client.close()
        self.env.stop()
    def payload(self,depth="quick",budget=0.25):
        return {"question":"How is this market changing?","model_id":"p:m","depth":depth,"budget_cap_usd":budget}
    def test_requires_authentication(self):
        client=TestClient(web_app.app)
        response=client.post("/api/research/run",json=self.payload())
        client.close()
        self.assertEqual(response.status_code,401)
    def test_estimate_endpoint_is_free_and_reports_budget(self):
        with patch("research._api_key",return_value="test-tavily"):
            with patch("research._models",return_value={"p:m":research_model()}):
                with patch("research._call_model") as call:
                    with patch("research._search_tavily") as search:
                        response=self.client.post("/api/research/estimate",json=self.payload())
                        over=self.client.post("/api/research/estimate",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["provider_calls"],0)
        self.assertTrue(response.json()["within_budget"])
        self.assertEqual(response.json()["tavily_quota_calls"],1)
        self.assertEqual(over.status_code,200)
        self.assertFalse(over.json()["within_budget"])
        call.assert_not_called()
        search.assert_not_called()

    def test_requires_tavily_before_model_calls(self):
        with patch("research._api_key",return_value=""):
            with patch("research._models",return_value={"p:m":research_model()}):
                with patch("research._call_model") as call:
                    response=self.client.post("/api/research/run",json=self.payload())
        self.assertEqual(response.status_code,503)
        call.assert_not_called()
    def test_missing_pricing_fails_before_model_calls(self):
        model=research_model()
        model["input_cost_per_1m_usd"]=None
        with patch("research._api_key",return_value="test-tavily"):
            with patch("research._models",return_value={"p:m":model}):
                with patch("research._call_model") as call:
                    response=self.client.post("/api/research/run",json=self.payload())
        self.assertEqual(response.status_code,503)
        call.assert_not_called()
    def test_budget_overrun_fails_before_provider_calls(self):
        with patch("research._api_key",return_value="test-tavily"):
            with patch("research._models",return_value={"p:m":research_model()}):
                with patch("research._call_model") as call:
                    with patch("research._search_tavily") as search:
                        response=self.client.post("/api/research/run",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,402)
        call.assert_not_called()
        search.assert_not_called()
    def test_quick_research_returns_grounded_sources(self):
        async def fake_call(model,system,prompt,max_tokens):
            return ("Findings [S1]",{"prompt_tokens":10,"completion_tokens":20})
        async def fake_search(client,key,query,max_results,depth):
            return ([{"title":"Source one","url":"https://example.com/1","content":"Evidence excerpt",
                      "published_date":"2026-01-01","score":0.9}],None)
        with patch("research._api_key",return_value="test-tavily"):
            with patch("research._models",return_value={"p:m":research_model()}):
                with patch("research._call_model",side_effect=fake_call) as call:
                    with patch("research._search_tavily",side_effect=fake_search) as search:
                        response=self.client.post("/api/research/run",json=self.payload())
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["status"],"complete")
        self.assertIn("[S1]",result["report"])
        self.assertEqual(result["sources"][0]["id"],"S1")
        self.assertEqual(call.call_count,1)
        self.assertEqual(search.call_count,1)
        self.assertNotIn("secret",response.text)
        self.assertNotIn("provider.invalid",response.text)
    def test_deep_research_plans_three_queries(self):
        calls=[]
        async def fake_call(model,system,prompt,max_tokens):
            calls.append(max_tokens)
            if max_tokens==250:
                return ('["market size 2026","competitor landscape","regulatory changes"]',{"prompt_tokens":20,"completion_tokens":30})
            return ("Findings [S1] [S2] [S3]",{"prompt_tokens":40,"completion_tokens":60})
        async def fake_search(client,key,query,max_results,depth):
            return ([{"title":query,"url":"https://example.com/"+str(len(query)),"content":"Evidence",
                      "published_date":None,"score":0.8}],None)
        with patch("research._api_key",return_value="test-tavily"):
            with patch("research._models",return_value={"p:m":research_model()}):
                with patch("research._call_model",side_effect=fake_call):
                    with patch("research._search_tavily",side_effect=fake_search) as search:
                        response=self.client.post("/api/research/run",json=self.payload(depth="deep"))
        self.assertEqual(response.status_code,200)
        self.assertEqual(calls,[250,1600])
        self.assertEqual(search.call_count,3)
        self.assertEqual(len(response.json()["queries"]),3)
        self.assertEqual(response.json()["status"],"complete")
    def test_research_page_is_served(self):
        response=self.client.get("/research")
        self.assertEqual(response.status_code,200)
        self.assertIn("Deep Research",response.text)

if __name__=="__main__":
    unittest.main()
