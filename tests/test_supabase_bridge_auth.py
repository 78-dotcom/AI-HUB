import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import accounts
import web_app


class SupabaseBridgeAuthTests(unittest.TestCase):
    def setUp(self):
        self.users = {}
        self.sessions = {}
        self.actions = []

        def bridge(action, **payload):
            self.actions.append(action)
            if action in {"self_test", "ping"}:
                return {"ok": True, "checks": []}
            if action == "create_user":
                user = {
                    "id": payload["id"],
                    "email": payload["email"],
                    "password_hash": payload["password_hash"],
                }
                self.users[user["email"]] = user
                return {"user": {"id": user["id"], "email": user["email"]}}
            if action == "get_user_by_email":
                user = self.users.get(payload["email"])
                return {"user": user}
            if action == "create_session":
                self.sessions[payload["token_hash"]] = payload["user_id"]
                return {"ok": True}
            if action == "get_user_by_session":
                user_id = self.sessions.get(payload["token_hash"])
                user = next((item for item in self.users.values() if item["id"] == user_id), None)
                return {"user": {"id": user["id"], "email": user["email"]}} if user else {"user": None}
            if action == "delete_session":
                self.sessions.pop(payload["token_hash"], None)
                return {"ok": True}
            raise AssertionError(f"Unexpected bridge action: {action}")

        self.env = patch.dict(os.environ, {
            "HUB_SIGNUP_CODE": "test-invite-code",
            "RENDER": "true",
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_ANON_KEY": "test-anon-key",
            "AI_HUB_DB_BRIDGE_TOKEN": "b" * 64,
        }, clear=False)
        self.env.start()
        self.bridge_configured = patch.object(accounts, "_bridge_configured", return_value=True)
        self.bridge_configured.start()
        self.database_disabled = patch.object(accounts, "_database_url", return_value="")
        self.database_disabled.start()
        self.bridge = patch.object(accounts, "_bridge_call", side_effect=bridge)
        self.bridge.start()
        self.client = TestClient(web_app.app, base_url="https://testserver")

    def tearDown(self):
        self.client.close()
        self.bridge.stop()
        self.database_disabled.stop()
        self.bridge_configured.stop()
        self.env.stop()

    def test_registration_creates_supabase_user_and_secure_session(self):
        response = self.client.post("/api/auth/register", json={
            "email": "bridge-user@example.test",
            "password": "a-very-long-test-password",
            "invite_code": "test-invite-code",
        })

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["authenticated"])
        self.assertEqual(response.json()["user"]["email"], "bridge-user@example.test")
        cookie = response.cookies.get(accounts.ACCOUNT_COOKIE)
        self.assertTrue(cookie)
        self.assertIn("create_user", self.actions)
        self.assertIn("create_session", self.actions)
        self.assertIn("self_test", self.actions)
        self.assertTrue(any("HttpOnly" in value for value in response.headers.get_list("set-cookie")))
        self.assertTrue(any("Secure" in value for value in response.headers.get_list("set-cookie")))

        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200, me.text)
        self.assertEqual(me.json()["user"]["email"], "bridge-user@example.test")
        self.assertIn("get_user_by_session", self.actions)

    def test_login_and_logout_use_supabase_session_actions(self):
        registered = self.client.post("/api/auth/register", json={
            "email": "login-user@example.test",
            "password": "a-very-long-test-password",
            "invite_code": "test-invite-code",
        })
        self.assertEqual(registered.status_code, 200, registered.text)
        self.client.post("/api/auth/logout", json={})

        login = self.client.post("/api/auth/login", json={
            "email": "LOGIN-user@example.test",
            "password": "a-very-long-test-password",
        })
        self.assertEqual(login.status_code, 200, login.text)
        self.assertTrue(login.json()["authenticated"])
        self.assertIn("get_user_by_email", self.actions)
        self.assertGreaterEqual(self.actions.count("create_session"), 2)

        logout = self.client.post("/api/auth/logout", json={})
        self.assertEqual(logout.status_code, 200, logout.text)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertIn("delete_session", self.actions)

    def test_wrong_invitation_is_rejected_without_creating_user(self):
        response = self.client.post("/api/auth/register", json={
            "email": "not-created@example.test",
            "password": "a-very-long-test-password",
            "invite_code": "incorrect",
        })
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("not-created@example.test", self.users)
        self.assertNotIn("create_user", self.actions)


if __name__ == "__main__":
    unittest.main()
