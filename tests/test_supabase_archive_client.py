from pathlib import Path
import json
import os
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from supabase_archive_client import (  # noqa: E402
    ArchiveClientError,
    archive_call,
    archive_configured,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return json.dumps(self.payload).encode("utf-8")


class SupabaseArchiveClientTests(unittest.TestCase):
    def test_missing_config_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(archive_configured())
            with self.assertRaises(ArchiveClientError) as ctx:
                archive_call("health")
            self.assertEqual(ctx.exception.status_code, 503)

    def test_request_uses_server_only_shared_key_header(self):
        with patch.dict(os.environ, {
            "MFQ_ARCHIVE_URL": "https://example.supabase.co/functions/v1/mfq-archive",
            "MFQ_ARCHIVE_KEY": "test-secret-not-for-browser",
        }, clear=True):
            captured = {}

            def fake_urlopen(request, timeout):
                captured["request"] = request
                captured["timeout"] = timeout
                return FakeResponse({"ok": True, "predictions": 0})

            with patch("urllib.request.urlopen", side_effect=fake_urlopen):
                result = archive_call("health")
            self.assertTrue(result["ok"])
            self.assertEqual(captured["request"].get_method(), "POST")
            self.assertEqual(captured["request"].get_header("X-mfq-archive-key"), "test-secret-not-for-browser")
            self.assertEqual(captured["timeout"], 15)

    def test_unsupported_action_is_rejected_before_network(self):
        with patch.dict(os.environ, {
            "MFQ_ARCHIVE_URL": "https://example.supabase.co/functions/v1/mfq-archive",
            "MFQ_ARCHIVE_KEY": "test-secret-not-for-browser",
        }, clear=True):
            with self.assertRaises(ArchiveClientError) as ctx:
                archive_call("delete")
            self.assertEqual(ctx.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
