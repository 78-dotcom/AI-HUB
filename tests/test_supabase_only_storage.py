import os
import unittest
from unittest.mock import patch

import accounts


class SupabaseOnlyStorageTests(unittest.TestCase):
    def test_legacy_database_url_is_never_used_as_a_fallback(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://legacy.invalid/old"}):
            self.assertEqual(accounts._database_url(), "")

    def test_bridge_requires_all_three_configuration_values(self):
        values = {
            "SUPABASE_URL": "https://project.supabase.co",
            "SUPABASE_ANON_KEY": "test-anon-key",
            "AI_HUB_DB_BRIDGE_TOKEN": "a" * 64,
        }
        with patch.dict(os.environ, values, clear=False):
            self.assertTrue(accounts._bridge_configured())
        for missing in values:
            incomplete = dict(values)
            incomplete[missing] = ""
            with patch.dict(os.environ, incomplete, clear=False):
                self.assertFalse(accounts._bridge_configured())


if __name__ == "__main__":
    unittest.main()
