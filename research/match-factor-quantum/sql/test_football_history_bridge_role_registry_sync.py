"""Keep the SQL bridge allowlist in sync with the reviewed Python source-role registry."""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from source_roles import SOURCE_REGISTRY_BY_SPORT_AND_ID  # noqa: E402


class FootballBridgeRoleRegistrySyncTests(unittest.TestCase):
    def test_sql_allowlist_matches_reviewed_python_registry_exactly(self):
        migration = (
            ROOT
            / "supabase"
            / "migrations"
            / "20261207190000_mfq_bridge_verified_football_facts_to_team_history.sql"
        ).read_text(encoding="utf-8")
        match = re.search(
            r"approved_source_roles\s+as\s*\(\s*select\s+\*\s+from\s+\(values(?P<rows>.*?)\)\s+as\s+r",
            migration,
            flags=re.IGNORECASE | re.DOTALL,
        )
        self.assertIsNotNone(match, "SQL migration must define approved_source_roles")
        rows = re.findall(
            r"\('FOOTBALL'::text,\s*'([^']+)'::uuid,\s*'(primary|control)'::text,\s*"
            r"'([^']+)'::uuid,\s*'([^']+)'::text,\s*'([^']+)'::text\)",
            match.group("rows"),
            flags=re.IGNORECASE | re.DOTALL,
        )
        actual = {
            source_id: {
                "role": role,
                "upstream_owner_id": owner_id,
                "owner_key": owner_key,
                "source_name": source_name,
            }
            for source_id, role, owner_id, owner_key, source_name in rows
        }
        expected = SOURCE_REGISTRY_BY_SPORT_AND_ID["FOOTBALL"]
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 2, "exactly one Primary and one Control are permitted")
        self.assertEqual([v["role"] for v in actual.values()].count("primary"), 1)
        self.assertEqual([v["role"] for v in actual.values()].count("control"), 1)


if __name__ == "__main__":
    unittest.main()
