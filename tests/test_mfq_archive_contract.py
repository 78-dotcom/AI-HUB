import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE = ROOT / "supabase" / "functions" / "mfq-archive" / "index.ts"
MIGRATION = ROOT / "supabase" / "migrations" / "20261205242000_mfq_archive_eight_sport_two_owner_guard.sql"

class MatchFactorArchiveContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edge = EDGE.read_text(encoding="utf-8")
        cls.migration = MIGRATION.read_text(encoding="utf-8")

    def test_all_internal_sport_codes_are_supported(self):
        for sport in ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB"):
            with self.subTest(sport=sport):
                self.assertIn(f'"{sport}"', self.edge)
                self.assertIn(f"'{sport}'", self.migration)

    def test_rights_are_not_trusted_from_client(self):
        self.assertIn("rights_verified: true", self.edge)
        self.assertNotIn("raw.rights_verified !== true", self.edge)
        self.assertIn("prediction_eligible_sources", self.migration)

    def test_two_independent_owner_groups_are_required(self):
        self.assertIn("count(DISTINCT eligible.upstream_owner_id)", self.migration)
        self.assertIn("v_owner_count < 2", self.migration)

    def test_archive_binds_source_id_and_registered_source(self):
        self.assertIn("raw.source_id", self.edge)
        self.assertIn("eligible.source_id::text = item->>'source_id'", self.migration)
        self.assertIn("registry.base_url", self.migration)

if __name__ == "__main__":
    unittest.main()
