import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import web_app
from intelligence import classify_task, public_routing_payload, select_model

def catalogue():
    return {
        "p:general":{"id":"p:general","display_name":"General","provider_name":"Provider",
                     "category":"general","capabilities":["chat"],"input_modalities":["text"]},
        "p:coder":{"id":"p:coder","display_name":"Coder","provider_name":"Provider",
                   "category":"coding","capabilities":["code","coding"],"input_modalities":["text"],
                   "context_window":64000},
        "p:reasoner":{"id":"p:reasoner","display_name":"Reasoner","provider_name":"Provider",
                      "category":"reasoning","capabilities":["reasoning","search"],"input_modalities":["text"]},
    }

class SmartRoutingTests(unittest.TestCase):
    def test_classifies_english_and_russian_prompts(self):
        self.assertEqual(classify_task("Debug this Python function").task,"coding")
        self.assertEqual(classify_task("Найди источники и сравни рынок").task,"research")
        self.assertEqual(classify_task("Write a story about a robot").task,"creative")
        self.assertEqual(classify_task("What is 2 + 2?").task,"general")
    def test_selects_specialist_and_stable_alternatives(self):
        models=catalogue()
        decision=select_model(models,"Debug this Python code")
        self.assertEqual(decision.model_id,"p:coder")
        self.assertEqual(decision.alternatives,("p:general","p:reasoner"))
    def test_preferred_model_is_a_tiebreaking_bonus_not_an_override(self):
        models=catalogue()
        decision=select_model(models,"Research current sources",preferred_model="p:general")
        self.assertEqual(decision.model_id,"p:reasoner")
    def test_vision_routing_only_returns_image_capable_models(self):
        models=catalogue()
        models["p:vision"]={"id":"p:vision","display_name":"Vision","provider_name":"Provider",
                            "category":"general","capabilities":["vision","chat"],
                            "input_modalities":["text","image"]}
        decision=select_model(models,"Describe this picture",requires_vision=True)
        self.assertEqual(decision.model_id,"p:vision")
        self.assertIsNone(select_model(catalogue(),"Describe this picture",requires_vision=True))

    def test_image_output_only_model_is_not_selected_for_vision_input(self):
        models=catalogue()
        models["p:image-generator"]={"id":"p:image-generator","display_name":"Image Generator",
            "category":"creative","capabilities":["image_generation","chat"],
            "input_modalities":["text"],"output_modalities":["text","image"]}
        self.assertIsNone(select_model(models,"Describe this picture",requires_vision=True))

    def test_vision_capability_can_declare_input_support_without_modalities(self):
        models={"p:vision":{"id":"p:vision","capabilities":["vision"],"input_modalities":["text"]}}
        self.assertEqual(select_model(models,"Describe this picture",requires_vision=True).model_id,"p:vision")

    def test_empty_catalogue_is_handled(self):
        self.assertIsNone(select_model({},"hello"))
        self.assertFalse(public_routing_payload(None,{})["available"])
    def test_public_payload_does_not_expose_provider_secrets(self):
        models=catalogue()
        models["p:coder"]["api_key"]="secret"
        models["p:coder"]["base_url"]="https://provider.invalid"
        decision=select_model(models,"Write code")
        payload=public_routing_payload(decision,models)
        self.assertNotIn("secret",str(payload))
        self.assertNotIn("provider.invalid",str(payload))
    def test_api_requires_authentication(self):
        client=TestClient(web_app.app)
        response=client.post("/api/intelligence/route",json={"prompt":"Write code"})
        client.close()
        self.assertEqual(response.status_code,401)
    def test_api_returns_transparent_recommendation(self):
        env=patch.dict(os.environ,{"HUB_ACCESS_PASSWORD":"test-password","HUB_SESSION_SECRET":"test-secret"},clear=False)
        env.start()
        try:
            client=TestClient(web_app.app)
            client.post("/api/login",json={"password":"test-password"})
            with patch("web_app.load_models",return_value=catalogue()):
                response=client.post("/api/intelligence/route",json={"prompt":"Debug this Python code"})
            client.close()
        finally:
            env.stop()
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["task"],"coding")
        self.assertEqual(result["selected_model"]["id"],"p:coder")
        self.assertIn("software development",result["reason"])

if __name__=="__main__":
    unittest.main()
