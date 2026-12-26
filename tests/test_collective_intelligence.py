import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import web_app

def configured_models():
    common={"base_url":"https://provider.invalid/v1","api_key":"secret","input_modalities":["text"],
            "input_cost_per_1m_usd":1.0,"output_cost_per_1m_usd":2.0}
    return {f"p:m{i}":{**common,"id":f"p:m{i}","model":f"m{i}","display_name":f"Model {i}"}
            for i in range(3)}

class CollectiveIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"HUB_ACCESS_PASSWORD":"test-password","HUB_SESSION_SECRET":"test-secret"},clear=False)
        self.env.start()
        self.client=TestClient(web_app.app)
        self.client.post("/api/login",json={"password":"test-password"})
    def tearDown(self):
        self.client.close()
        self.env.stop()
    def payload(self,ids=None,budget=0.25):
        return {"prompt":"Design a launch plan","model_ids":ids or ["p:m0","p:m1"],"budget_cap_usd":budget}
    def test_requires_authentication(self):
        client=TestClient(web_app.app)
        response=client.post("/api/collective/run",json=self.payload())
        client.close()
        self.assertEqual(response.status_code,401)
    def test_estimate_endpoint_is_free_and_reports_budget(self):
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence._call") as call:
                response=self.client.post("/api/collective/estimate",json=self.payload())
                over=self.client.post("/api/collective/estimate",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["provider_calls"],0)
        self.assertTrue(response.json()["within_budget"])
        self.assertEqual(over.status_code,200)
        self.assertFalse(over.json()["within_budget"])
        call.assert_not_called()

    def test_requires_distinct_models(self):
        response=self.client.post("/api/collective/run",json=self.payload(["p:m0","p:m0"]))
        self.assertEqual(response.status_code,400)
    def test_missing_pricing_fails_before_provider_calls(self):
        configured=configured_models()
        configured["p:m0"]["input_cost_per_1m_usd"]=None
        with patch("collective_intelligence._models",return_value=configured):
            with patch("collective_intelligence.httpx.AsyncClient") as provider:
                response=self.client.post("/api/collective/run",json=self.payload())
        self.assertEqual(response.status_code,503)
        provider.assert_not_called()
    def test_budget_overrun_fails_before_provider_calls(self):
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence.httpx.AsyncClient") as provider:
                response=self.client.post("/api/collective/run",json=self.payload(budget=0.000001))
        self.assertEqual(response.status_code,402)
        provider.assert_not_called()
    def test_two_model_team_runs_proposal_and_critique(self):
        calls=[]
        class Response:
            def __init__(self,model): self.model=model
            def raise_for_status(self): pass
            def json(self):
                return {"choices":[{"message":{"content":"Proposal" if self.model=="m0" else "Critique"}}],
                        "usage":{"prompt_tokens":10,"completion_tokens":20}}
        class Client:
            def __init__(self,*args,**kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def post(self,url,headers,json):
                calls.append(json["model"])
                return Response(json["model"])
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence.httpx.AsyncClient",Client):
                response=self.client.post("/api/collective/run",json=self.payload())
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(calls,["m0","m1"])
        self.assertEqual(result["status"],"complete")
        self.assertEqual(result["model_calls"],2)
        self.assertEqual(len(result["outputs"]),2)
        self.assertNotIn("secret",response.text)
        self.assertNotIn("provider.invalid",response.text)
    def test_critic_failure_preserves_lead_answer(self):
        class Response:
            def raise_for_status(self): pass
            def json(self):
                return {"choices":[{"message":{"content":"Lead proposal"}}],
                        "usage":{"prompt_tokens":10,"completion_tokens":20}}
        calls=[]
        class Client:
            def __init__(self,*args,**kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def post(self,url,headers,json):
                calls.append(json["model"])
                if len(calls)==2:
                    import httpx
                    raise httpx.ConnectError("critic offline")
                return Response()
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence.httpx.AsyncClient",Client):
                response=self.client.post("/api/collective/run",json=self.payload())
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["outputs"][0]["answer"],"Lead proposal")
        self.assertFalse(result["outputs"][1]["available"])

    def test_staged_team_supports_user_edits_between_roles(self):
        calls=[]
        async def fake_call(model,system,prompt,max_tokens):
            calls.append((model["model"],prompt))
            return ("Output from "+model["model"],{"prompt_tokens":10,"completion_tokens":20})
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence._call",side_effect=fake_call):
                lead=self.client.post("/api/collective/lead",json=self.payload(["p:m0","p:m1","p:m2"]))
                self.assertEqual(lead.status_code,200)
                self.assertEqual(lead.json()["stage"],"lead")
                self.assertEqual(len(calls),1)
                challenge=self.client.post("/api/collective/challenge",json={
                    **self.payload(["p:m0","p:m1","p:m2"]),
                    "proposal":"User-edited proposal",
                })
                self.assertEqual(challenge.status_code,200)
                self.assertIn("User-edited proposal",calls[-1][1])
                synthesis=self.client.post("/api/collective/synthesize",json={
                    **self.payload(["p:m0","p:m1","p:m2"]),
                    "proposal":"User-edited proposal","critique":"User-edited critique",
                })
                self.assertEqual(synthesis.status_code,200)
                self.assertIn("User-edited proposal",calls[-1][1])
                self.assertIn("User-edited critique",calls[-1][1])
        self.assertEqual([item[0] for item in calls],["m0","m1","m2"])

    def test_collective_workspace_page_is_served(self):
        response=self.client.get("/collective")
        self.assertEqual(response.status_code,200)
        self.assertIn("Collective Intelligence",response.text)
        self.assertIn("does not independently verify claims against external sources", response.text)

    def test_three_model_team_adds_synthesis(self):
        calls=[]
        class Response:
            def __init__(self,model): self.model=model
            def raise_for_status(self): pass
            def json(self):
                return {"choices":[{"message":{"content":self.model+" result"}}],
                        "usage":{"prompt_tokens":10,"completion_tokens":20}}
        class Client:
            def __init__(self,*args,**kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def post(self,url,headers,json):
                calls.append(json["model"])
                return Response(json["model"])
        with patch("collective_intelligence._models",return_value=configured_models()):
            with patch("collective_intelligence.httpx.AsyncClient",Client):
                response=self.client.post("/api/collective/run",json=self.payload(["p:m0","p:m1","p:m2"]))
        self.assertEqual(response.status_code,200)
        self.assertEqual(calls,["m0","m1","m2"])
        self.assertEqual(response.json()["status"],"complete")
        self.assertIsNotNone(response.json()["final_answer"])


class CollectivePromptProtocolTests(unittest.TestCase):
    def test_lead_requires_claim_ledger_and_uncertainty(self):
        from ai_council import LEAD_SYSTEM_PROMPT
        self.assertIn("claim ledger", LEAD_SYSTEM_PROMPT)
        self.assertIn("confidence", LEAD_SYSTEM_PROMPT)
        self.assertIn("Do not invent facts", LEAD_SYSTEM_PROMPT)

    def test_challenger_classifies_claims_and_rejects_fake_verification(self):
        from ai_council import CRITIC_SYSTEM_PROMPT, critic_prompt
        for label in ("SUPPORTED BY PROVIDED EVIDENCE", "UNSUPPORTED", "CONTRADICTED", "UNVERIFIABLE"):
            self.assertIn(label, CRITIC_SYSTEM_PROMPT)
        self.assertIn("not external fact verification", CRITIC_SYSTEM_PROMPT)
        prompt = critic_prompt("Task", "Proposal")
        self.assertIn("USER TASK:", prompt)
        self.assertIn("PROPOSAL:", prompt)

    def test_synthesis_requires_explicit_contradiction_register(self):
        from ai_council import SYNTHESIS_SYSTEM_PROMPT, synthesis_prompt
        self.assertIn("contradiction register", SYNTHESIS_SYSTEM_PROMPT)
        self.assertIn("unresolved", SYNTHESIS_SYSTEM_PROMPT)
        self.assertIn("confidence (high/medium/low)", SYNTHESIS_SYSTEM_PROMPT)
        prompt = synthesis_prompt("Task", "Proposal", "Critique")
        self.assertIn("INDEPENDENT CRITIQUE:", prompt)

if __name__=="__main__":
    unittest.main()
