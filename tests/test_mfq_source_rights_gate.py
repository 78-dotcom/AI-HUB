from pathlib import Path
import unittest

MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "supabase"
    / "migrations"
    / "20261205241000_mfq_enforce_structured_source_rights_gate.sql"
)
PRIMARY_CONTROL_MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "supabase"
    / "migrations"
    / "20261205243000_mfq_primary_control_source_qc_gate.sql"
)
RESTRICTIONS_MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "supabase"
    / "migrations"
    / "20261205241500_mfq_block_sources_with_explicit_use_restrictions.sql"
)


class StructuredSourceRightsGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8").lower()
        cls.restrictions_sql = RESTRICTIONS_MIGRATION.read_text(encoding="utf-8").lower()
        cls.primary_control_sql = PRIMARY_CONTROL_MIGRATION.read_text(encoding="utf-8").lower()

    def test_rights_reviews_are_append_only(self):
        self.assertIn("before update or delete on mfq.source_rights_reviews", self.sql)
        self.assertIn("source rights review history is append-only", self.sql)

    def test_rights_table_is_private_and_rls_enabled(self):
        self.assertIn("alter table mfq.source_rights_reviews enable row level security", self.sql)
        self.assertIn("revoke all on table mfq.source_rights_reviews from public, anon, authenticated", self.sql)
        self.assertIn("grant select, insert on table mfq.source_rights_reviews to service_role", self.sql)

    def test_no_source_is_auto_approved_or_auto_restricted(self):
        self.assertNotIn("insert into mfq.source_rights_reviews", self.sql)
        self.assertNotIn("insert into mfq.source_rights_reviews", self.restrictions_sql)
        self.assertNotIn("'ai-assisted conservative triage", self.restrictions_sql)
        self.assertIn("coalesce(r.review_status, 'unreviewed')", self.sql)
        self.assertIn("only an authorized human", self.restrictions_sql)

    def test_prediction_eligibility_requires_all_scopes(self):
        required = (
            "collection", "storage", "model_training",
            "prediction_generation", "public_output", "commercial_use",
        )
        for scope in required:
            with self.subTest(scope=scope):
                self.assertIn(f"'{scope}'", self.sql)
        self.assertIn("rights_review_status = 'approved'", self.sql)

    def test_eligibility_view_exposes_source_enabled_flag(self):
        eligibility = self.sql.split("create or replace view mfq.prediction_eligible_sources", 1)[1].split(";", 1)[0]
        self.assertIn("  enabled,", eligibility)

    def test_raw_supabase_tables_enforce_rights_before_insert_or_update(self):
        self.assertIn("create or replace function mfq.require_prediction_source_rights()", self.sql)
        for table in ("research_observations", "entity_match_history", "openligadb_match_staging"):
            with self.subTest(table=table):
                self.assertIn(f"before insert or update on mfq.{table}", self.sql)
                self.assertIn("execute function mfq.require_prediction_source_rights()", self.sql)

    def test_all_verified_views_use_prediction_eligible_sources(self):
        self.assertEqual(self.sql.count("join mfq.prediction_eligible_sources"), 3)
        self.assertNotIn("join mfq.research_sources", self.sql)

    def test_candidate_sources_are_operationally_held_pending_human_review(self):
        for source in (
            "football-data.co.uk historical results and odds",
            "tennismylife match database",
            "volleyball api free results feed",
            "livescores football results archive",
            "nba official injury report",
            "nba.com game recaps",
            "nba.com stats",
            "flashscore",
            "uefa.com",
        ):
            with self.subTest(source=source):
                self.assertIn(source, self.restrictions_sql)
        self.assertIn("set enabled = false", self.restrictions_sql)
        self.assertIn("operational hold pending human rights review", self.restrictions_sql)
        self.assertIn("preliminary terms-risk note", self.restrictions_sql)

    def test_operational_hold_migration_is_idempotent_for_limitations(self):
        self.assertIn("when s.limitations ilike '%operational hold pending human rights review:%'", self.restrictions_sql)

    def test_historical_two_owner_migration_is_preserved_but_new_gate_uses_primary_qc(self):
        self.assertGreaterEqual(self.sql.count("count(distinct"), 2)
        self.assertIn("having count(distinct s.upstream_owner_id) >= 2", self.sql)
        self.assertIn("primary_source_id", self.primary_control_sql)
        self.assertIn("quality_control_eligible_sources", self.primary_control_sql)
        self.assertNotIn("having count(distinct s.upstream_owner_id) >=", self.primary_control_sql)

    def test_quality_validation_is_a_separate_control_rights_scope(self):
        self.assertIn("'quality_validation'", self.primary_control_sql)
        self.assertIn("permitted_use_scopes @> array['collection', 'quality_validation']", self.primary_control_sql)
        self.assertNotIn("'quality_validation'", self.sql.split("create or replace view mfq.prediction_eligible_sources", 1)[1].split(";", 1)[0])


if __name__ == "__main__":
    unittest.main()
