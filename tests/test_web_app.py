import os
import base64
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import web_app


class WebAppAccessTests(unittest.TestCase):
    def setUp(self):
        web_app._login_failures.clear()
        self.env = patch.dict(os.environ, {
            "HUB_ACCESS_PASSWORD": "correct-horse-battery",
            "HUB_SESSION_SECRET": "test-session-secret",
            "AI_PROVIDERS_JSON": "[]",
            "OPENROUTER_API_KEY": "test-provider-key",
        }, clear=False)
        self.env.start()
        self.client = TestClient(web_app.app)

    def tearDown(self):
        self.client.close()
        self.env.stop()
        web_app._login_failures.clear()

    def login(self):
        return self.client.post(
            "/api/login",
            json={"password": "correct-horse-battery"},
        )

    def test_model_catalogue_exposes_prices_but_not_provider_secrets(self):
        self.login()
        configured={"p:m":{"id":"p:m","provider":"test","provider_name":"Test",
            "model":"m","display_name":"Model","input_modalities":["text"],
            "input_cost_per_1m_usd":0.5,"output_cost_per_1m_usd":1.0,
            "api_key":"do-not-return","base_url":"https://provider.invalid"}}
        with patch("web_app.load_models",return_value=configured):
            response=self.client.get("/api/models")
        self.assertEqual(response.status_code,200)
        model=response.json()["models"][0]
        self.assertTrue(model["pricing_configured"])
        self.assertEqual(model["input_cost_per_1m_usd"],0.5)
        self.assertEqual(model["output_cost_per_1m_usd"],1.0)
        self.assertNotIn("api_key",model)
        self.assertNotIn("base_url",model)
        self.assertNotIn("do-not-return",response.text)

    def test_health_endpoint_and_security_headers(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")
        self.assertEqual(response.headers["cache-control"], "no-store")

    def test_models_require_authentication(self):
        response = self.client.get("/api/models")
        self.assertEqual(response.status_code, 401)

    def test_successful_login_sets_http_only_session_cookie(self):
        response = self.login()
        self.assertEqual(response.status_code, 200)
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=lax", cookie)
        self.assertTrue(self.client.get("/api/session").json()["authenticated"])
        self.assertEqual(self.client.get("/api/models").status_code, 200)

    def test_conversation_history_requires_individual_account(self):
        response = self.client.get("/api/conversations")
        self.assertEqual(response.status_code, 401)

    def test_model_catalog_supports_legacy_and_rich_entries(self):
        config = [{
            "id": "sample", "name": "Sample Provider",
            "base_url": "https://api.example.test/v1", "api_key": "secret",
            "models": [
                "legacy-model",
                {
                    "id": "vision-model", "name": "Vision Model",
                    "description": "Understands images", "category": "vision",
                    "capabilities": ["chat", "vision", "chat"],
                    "input_modalities": ["text", "image"],
                    "output_modalities": ["text"], "context_window": 128000,
                },
            ],
        }]
        with patch.dict(os.environ, {"AI_PROVIDERS_JSON": __import__("json").dumps(config)}, clear=False):
            models = web_app.load_models()
        self.assertEqual(models["sample:legacy-model"]["input_modalities"], ["text"])
        rich = models["sample:vision-model"]
        self.assertEqual(rich["display_name"], "Vision Model")
        self.assertEqual(rich["capabilities"], ["chat", "vision"])
        self.assertEqual(rich["context_window"], 128000)
        self.assertEqual(rich["api_key"], "secret")

    def test_model_catalog_does_not_expose_provider_credentials(self):
        self.login()
        response = self.client.get("/api/models")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["models"])
        self.assertNotIn("api_key", payload["models"][0])
        self.assertNotIn("base_url", payload["models"][0])

    def test_provider_text_response_accepts_plain_text(self):
        payload = {"choices": [{"message": {"content": "  Hello from AI  "}}]}
        self.assertEqual(web_app._extract_assistant_text(payload), "Hello from AI")

    def test_provider_text_response_accepts_text_content_blocks(self):
        payload = {"choices": [{"message": {"content": [
            {"type": "text", "text": "Hello "},
            {"type": "image_url", "image_url": {"url": "https://example.test/image.png"}},
            {"type": "output_text", "text": "there"},
        ]}}]}
        self.assertEqual(web_app._extract_assistant_text(payload), "Hello there")

    def test_provider_text_response_rejects_empty_or_malformed_payloads(self):
        for payload in ({}, {"choices": []}, {"choices": [{"message": {"content": []}}]}):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    web_app._extract_assistant_text(payload)

    def test_model_fallbacks_require_authentication(self):
        response = self.client.get("/api/models/fallbacks?model=first:model")
        self.assertEqual(response.status_code, 401)

    def test_model_fallbacks_exclude_same_provider_and_preserve_vision_compatibility(self):
        self.login()
        configured = {
            "p1:text": {"id":"p1:text","provider":"p1","provider_name":"Provider One","display_name":"Text","model":"text","input_modalities":["text"]},
            "p1:vision": {"id":"p1:vision","provider":"p1","provider_name":"Provider One","display_name":"Vision","model":"vision","input_modalities":["text","image"]},
            "p2:text": {"id":"p2:text","provider":"p2","provider_name":"Provider Two","display_name":"Text backup","model":"text-backup","input_modalities":["text"]},
            "p2:vision": {"id":"p2:vision","provider":"p2","provider_name":"Provider Two","display_name":"Vision backup","model":"vision-backup","input_modalities":["text","image"],"input_cost_per_1m_usd":0.2,"output_cost_per_1m_usd":0.4,"api_key":"never-expose","base_url":"https://private.invalid"},
        }
        with patch("web_app.load_models", return_value=configured):
            response = self.client.get("/api/models/fallbacks?model=p1:vision")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["automatic_retry"])
        self.assertEqual([item["id"] for item in payload["models"]], ["p2:vision"])
        self.assertTrue(payload["models"][0]["pricing_configured"])
        self.assertNotIn("api_key", response.text)
        self.assertNotIn("base_url", response.text)

    def test_vision_support_accepts_explicit_image_input_capability(self):
        self.assertTrue(web_app._supports_vision({"capabilities": ["image_input"]}))
        self.assertFalse(web_app._supports_vision({"output_modalities": ["image"]}))

    def test_chat_requires_authentication(self):
        response = self.client.post(
            "/api/chat",
            json={"model": "openrouter:openai/gpt-4.1-mini", "messages": [
                {"role": "user", "content": "Hello"}
            ]},
        )
        self.assertEqual(response.status_code, 401)

    def test_chat_rejects_unconfigured_model(self):
        self.login()
        response = self.client.post(
            "/api/chat",
            json={"model": "missing:model", "messages": [
                {"role": "user", "content": "Hello"}
            ]},
        )
        self.assertEqual(response.status_code, 400)

    def test_custom_assistant_system_prompt_is_private_and_not_persisted(self):
        self.login()
        provider_requests = []
        class ProviderResponse:
            def raise_for_status(self):
                return None
            def json(self):
                return {"choices":[{"message":{"content":"I can help with that."}}],
                        "usage":{"prompt_tokens":12,"completion_tokens":8}}
        class ProviderClient:
            def __init__(self,*args,**kwargs):
                pass
            async def __aenter__(self):
                return self
            async def __aexit__(self,*args):
                return False
            async def post(self,url,headers,json):
                provider_requests.append(json)
                return ProviderResponse()
        configured = {"test:model":{"model":"test-model","base_url":"https://provider.invalid/v1",
                                    "api_key":"provider-secret"}}
        with patch("web_app.load_models",return_value=configured):
            with patch("web_app.httpx.AsyncClient",ProviderClient):
                with patch("web_app.persist_chat",return_value="conversation-1") as persist:
                    response = self.client.post("/api/chat",json={
                        "model":"test:model",
                        "system_prompt":"You are a patient mathematics tutor.",
                        "messages":[{"role":"user","content":"Explain fractions."}],
                    })
        self.assertEqual(response.status_code,200)
        sent = provider_requests[0]["messages"]
        self.assertEqual(sent[0],{"role":"system","content":"You are a patient mathematics tutor."})
        self.assertEqual(sent[1],{"role":"user","content":"Explain fractions."})
        persisted_messages = persist.call_args.args[3]
        self.assertEqual(persisted_messages,[{"role":"user","content":"Explain fractions."}])
        self.assertNotIn("provider-secret",response.text)
        self.assertNotIn("patient mathematics tutor",response.text)

    def test_chat_returns_paid_answer_when_account_history_storage_fails(self):
        self.login()
        provider_requests = []

        class ProviderResponse:
            def raise_for_status(self):
                return None
            def json(self):
                return {"choices":[{"message":{"content":"The generated answer is available."}}],
                        "usage":{"prompt_tokens":12,"completion_tokens":8}}

        class ProviderClient:
            def __init__(self,*args,**kwargs):
                pass
            async def __aenter__(self):
                return self
            async def __aexit__(self,*args):
                return False
            async def post(self,url,headers,json):
                provider_requests.append(json)
                return ProviderResponse()

        configured = {"test:model":{"model":"test-model","base_url":"https://provider.invalid/v1",
                                    "api_key":"provider-secret"}}
        with patch("web_app.load_models",return_value=configured):
            with patch("web_app.httpx.AsyncClient",ProviderClient):
                with patch("web_app.account_user",return_value={"id":"user-1","email":"test@example.test"}):
                    with patch("web_app.persist_chat",side_effect=__import__("fastapi").HTTPException(
                        status_code=503, detail="private storage endpoint details"
                    )):
                        response = self.client.post("/api/chat",json={
                            "model":"test:model",
                            "messages":[{"role":"user","content":"Do the work once."}],
                        })

        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["answer"],"The generated answer is available.")
        self.assertFalse(response.json()["history_saved"])
        self.assertIsNone(response.json()["conversation_id"])
        self.assertEqual(len(provider_requests),1)
        self.assertNotIn("private storage endpoint details",response.text)
        self.assertNotIn("provider-secret",response.text)

    def test_image_attachment_is_sent_to_vision_model_but_not_persisted_as_payload(self):
        self.login()
        import base64
        png = bytes([137,80,78,71,13,10,26,10]) + bytes(24)
        data_url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        provider_requests = []
        class ProviderResponse:
            def raise_for_status(self):
                return None
            def json(self):
                return {"choices":[{"message":{"content":"This is a test image."}}],
                        "usage":{"prompt_tokens":20,"completion_tokens":8}}
        class ProviderClient:
            def __init__(self,*args,**kwargs): pass
            async def __aenter__(self): return self
            async def __aexit__(self,*args): return False
            async def post(self,url,headers,json):
                provider_requests.append(json)
                return ProviderResponse()
        configured = {"vision:model":{"model":"vision-model","base_url":"https://provider.invalid/v1",
                                      "api_key":"provider-secret","input_modalities":["text","image"]}}
        with patch("web_app.load_models",return_value=configured):
            with patch("web_app.httpx.AsyncClient",ProviderClient):
                with patch("web_app.persist_chat",return_value="conversation-vision") as persist:
                    response=self.client.post("/api/chat",json={
                        "model":"vision:model",
                        "messages":[{"role":"user","content":"Describe this image."}],
                        "images":[{"name":"sample.png","data_url":data_url}],
                    })
        self.assertEqual(response.status_code,200)
        provider_content=provider_requests[0]["messages"][-1]["content"]
        self.assertEqual(provider_content[0],{"type":"text","text":"Describe this image."})
        self.assertEqual(provider_content[1]["type"],"image_url")
        self.assertEqual(persist.call_args.args[3][0]["content"],
                         "Describe this image.\n\n[Image attached: sample.png]")
        self.assertNotIn(data_url,str(persist.call_args.args[3]))
        self.assertNotIn(data_url,response.text)

    def test_image_attachment_rejected_for_text_only_model(self):
        self.login()
        import base64
        png=bytes([137,80,78,71,13,10,26,10])+bytes(24)
        data_url="data:image/png;base64,"+base64.b64encode(png).decode("ascii")
        configured={"text:model":{"model":"text-model","base_url":"https://provider.invalid/v1",
                                  "api_key":"provider-secret","input_modalities":["text"]}}
        with patch("web_app.load_models",return_value=configured):
            with patch("web_app.httpx.AsyncClient") as provider:
                response=self.client.post("/api/chat",json={
                    "model":"text:model","messages":[{"role":"user","content":"Describe this."}],
                    "images":[{"name":"sample.png","data_url":data_url}],
                })
        self.assertEqual(response.status_code,400)
        provider.assert_not_called()

    def test_invalid_image_signature_is_rejected(self):
        self.login()
        import base64
        bad=base64.b64encode(b"not an image at all").decode("ascii")
        configured={"vision:model":{"model":"vision-model","base_url":"https://provider.invalid/v1",
                                   "api_key":"provider-secret","input_modalities":["text","image"]}}
        with patch("web_app.load_models",return_value=configured):
            with patch("web_app.httpx.AsyncClient") as provider:
                response=self.client.post("/api/chat",json={
                    "model":"vision:model","messages":[{"role":"user","content":"Describe this."}],
                    "images":[{"name":"sample.png","data_url":"data:image/png;base64,"+bad}],
                })
        self.assertEqual(response.status_code,400)
        provider.assert_not_called()

    def test_custom_assistant_system_prompt_has_size_limit(self):
        self.login()
        response = self.client.post("/api/chat",json={
            "model":"openrouter:openai/gpt-4.1-mini",
            "system_prompt":"x"*8001,
            "messages":[{"role":"user","content":"Hello"}],
        })
        self.assertEqual(response.status_code,422)

    def test_login_is_rate_limited_after_five_failures(self):
        for _ in range(web_app.LOGIN_MAX_FAILURES):
            response = self.client.post("/api/login", json={"password": "wrong"})
            self.assertEqual(response.status_code, 401)
        blocked = self.login()
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("retry-after", blocked.headers)


if __name__ == "__main__":
    unittest.main()
