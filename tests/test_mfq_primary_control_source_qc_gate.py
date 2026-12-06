from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "supabase" / "migrations" / "20261205243000_mfq_primary_control_source_qc_gate.sql"


class PrimaryControlSourceQCGateMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8").lower()

    def test_existing_sources_remain_candidates_and_no_rights_are_created(self):
        self.assertIn("default 'candidate'", self.sql)
        self.assertNotIn("insert into mfq.source_rights_reviews", self.sql)
        self.assertNotIn("update mfq.research_sources", self.sql)
        self.assertIn("source_role in ('candidate', 'primary', 'control', 'both')", self.sql)

    def test_qc_audit_is_append_only_private_and_service_role_only(self):
        self.assertIn("create table if not exists mfq.source_quality_audits", self.sql)
        self.assertIn("before update or delete on mfq.source_quality_audits", self.sql)
        self.assertIn("source quality audit history is append-only", self.sql)
        self.assertIn("alter table mfq.source_quality_audits enable row level security", self.sql)
        self.assertIn("revoke all on table mfq.source_quality_audits from public, anon, authenticated", self.sql)
        self.assertIn("grant select, insert on table mfq.source_quality_audits to service_role", self.sql)

    def test_primary_and_control_require_distinct_owners_and_separate_rights_scopes(self):
        self.assertIn("primary_upstream_owner_id <> control_upstream_owner_id", self.sql)
        self.assertIn("'quality_validation'", self.sql)
        for scope in ("model_training", "prediction_generation", "public_output", "commercial_use"):
            with self.subTest(scope=scope):
                self.assertIn(f"'{scope}'", self.sql)
        self.assertIn("primary_rights_review_id", self.sql)
        self.assertIn("control_rights_review_id", self.sql)

    def test_no_universal_pass_rate_threshold_is_hard_coded(self):
        self.assertIn("threshold_policy jsonb not null", self.sql)
        self.assertIn("discrepancy_count integer not null", self.sql)
        self.assertIn("threshold_policy->>'min_sample_size'", self.sql)
        self.assertIn("threshold_policy->>'max_discrepancy_rate'", self.sql)
        self.assertIn("discrepancy_count::numeric / sample_size", self.sql)

    def test_pass_requires_zero_unresolved_material_discrepancies(self):
        self.assertIn("unresolved_material_discrepancies = 0", self.sql)
        self.assertIn("sample_size >= (threshold_policy->>'min_sample_size')::integer", self.sql)
        self.assertIn("discrepancy_count::numeric / sample_size", self.sql)

    def test_prediction_rpc_uses_as_of_qc_and_rights_filtered_primary_sources(self):
        self.assertIn("public.mfq_verified_history(\n  p_sport text,\n  p_before_date date,\n  p_as_of_utc timestamptz", self.sql)
        self.assertIn("a.checked_at_utc <= p_as_of_utc", self.sql)
        self.assertIn("a.expires_at_utc > p_as_of_utc", self.sql)
        self.assertIn("public.mfq_verified_event_facts", self.sql)
        self.assertIn("a.checked_at_utc <= p_before_utc", self.sql)
        self.assertIn("a.expires_at_utc > p_before_utc", self.sql)

    def test_control_source_is_qc_evidence_not_a_model_feature(self):
        self.assertIn("control source is never returned as a model feature", self.sql)
        self.assertIn("quality_control_eligible_sources", self.sql)
        self.assertIn("primary_source_id", self.sql)
        self.assertIn("control_source_id", self.sql)


if __name__ == "__main__":
    unittest.main()
