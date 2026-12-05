import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE = ROOT / "supabase" / "functions" / "mfq-archive" / "index.ts"
MIGRATION = ROOT / "supabase" / "migrations" / "20261205243000_mfq_primary_control_source_qc_gate.sql"

class MatchFactorArchiveContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edge = EDGE.read_text(encoding="utf-8")
        cls.migration = MIGRATION.read_text(encoding="utf-8").lower()

    def test_all_internal_sport_codes_are_supported(self):
        for sport in ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "NFL", "NCAA_FOOTBALL", "VOLLEYBALL", "MLB"):
            with self.subTest(sport=sport):
                self.assertIn(f'"{sport}"', self.edge)
                self.assertIn(f"'{sport.lower()}'", self.migration)

    def test_rights_are_not_trusted_from_client(self):
        self.assertIn("rights_verified: true", self.edge)
        self.assertNotIn("raw.rights_verified !== true", self.edge)
        self.assertIn("prediction_eligible_sources", self.migration)

    def test_primary_sources_require_explicit_independent_qc_audit_refs(self):
        self.assertIn("between one and twenty primary feature sources", self.edge)
        self.assertIn("raw.qc_audits", self.edge)
        self.assertIn("qc_audits: qcAudits", self.edge)
        self.assertIn("create table if not exists mfq.source_quality_audits", self.migration)
        self.assertIn("quality_control_eligible_sources", self.migration)
        self.assertIn("audit.status = 'pass'", self.migration)
        self.assertIn("audit.checked_at_utc <= new.prediction_time_utc", self.migration)
        self.assertIn("audit.expires_at_utc > new.prediction_time_utc", self.migration)
        self.assertIn("audit.scope_start_utc <= v_captured_at", self.migration)
        self.assertIn("audit.scope_end_utc >= v_captured_at", self.migration)
        self.assertIn("audit.control_upstream_owner_id <> v_primary_owner", self.migration)

    def test_archive_binds_source_id_and_registered_source(self):
        self.assertIn("raw.source_id", self.edge)
        self.assertIn("eligible.source_id = v_source_id", self.migration)
        self.assertIn("registry.base_url", self.migration)

if __name__ == "__main__":
    unittest.main()
