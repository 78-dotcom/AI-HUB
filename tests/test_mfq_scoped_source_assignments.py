from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = ROOT / "supabase" / "migrations" / "20261205244000_mfq_scoped_source_role_assignments.sql"


class ScopedSourceRoleAssignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8").lower()

    def test_assignment_registry_is_append_only_and_private(self):
        self.assertIn("create table if not exists mfq.source_role_assignments", self.sql)
        self.assertIn("before update or delete on mfq.source_role_assignments", self.sql)
        self.assertIn("create table if not exists mfq.source_role_assignment_closures", self.sql)
        self.assertIn("before update or delete on mfq.source_role_assignment_closures", self.sql)
        self.assertIn("enable row level security", self.sql)
        self.assertIn("revoke all on table mfq.source_role_assignments from public, anon, authenticated", self.sql)

    def test_only_one_primary_or_control_can_occupy_overlapping_scope(self):
        self.assertIn("pg_advisory_xact_lock", self.sql)
        self.assertIn("mfq.source_role_assignment_closures", self.sql)
        self.assertIn("prediction_eligible_sources", self.sql)
        self.assertIn("r.review_id = a.rights_review_id", self.sql)
        self.assertIn("coalesce((select c.closed_at_utc", self.sql)
        self.assertIn("tstzrange(new.valid_from_utc, new.valid_to_utc, '[)')", self.sql)
        self.assertIn("only one primary and one control are allowed per scope", self.sql)
        self.assertIn("a.competition_scope = '*'", self.sql)

    def test_primary_and_control_require_separate_upstream_owners_and_rights(self):
        self.assertIn("a.upstream_owner_id = new.upstream_owner_id", self.sql)
        self.assertIn("a.assignment_role <> new.assignment_role", self.sql)
        self.assertIn("full prediction-use rights", self.sql)
        self.assertIn("quality-validation rights", self.sql)

    def test_feature_ingestion_is_limited_to_assigned_primary(self):
        self.assertIn("mfq.assert_assigned_primary_source()", self.sql)
        self.assertIn("before insert on mfq.entity_match_history", self.sql)
        self.assertIn("before insert on mfq.research_observations", self.sql)
        self.assertIn("feature ingestion blocked", self.sql)

    def test_qc_audit_requires_both_assignments_for_entire_scope(self):
        self.assertIn("mfq.assert_assigned_sources_for_qc_audit()", self.sql)
        self.assertIn("before insert on mfq.source_quality_audits", self.sql)
        self.assertIn("complete audit scope", self.sql)
        self.assertEqual(self.sql.count("closed_at_utc < new.scope_end_utc"), 2)
        self.assertIn("assignment_role = 'primary'", self.sql)
        self.assertIn("assignment_role = 'control'", self.sql)

    def test_archive_requires_assigned_primary_and_control_without_second_feature_feed(self):
        archive = (ROOT / "supabase" / "migrations" / "20261205244500_mfq_enforce_scoped_assignments_on_archive.sql").read_text(encoding="utf-8").lower()
        self.assertIn("source_role_assignment_is_active", archive)
        self.assertIn("'primary'", archive)
        self.assertIn("'control'", archive)
        self.assertIn("qc evidence is not backed by the assigned independent control", archive)
        self.assertIn("before insert on mfq.predictions", archive)
        self.assertNotIn("count(distinct", archive)
        self.assertNotIn("at least two", archive)

    def test_verified_views_and_asof_rpcs_require_scoped_primary_and_control(self):
        gate = (ROOT / "supabase" / "migrations" / "20261205244600_mfq_gate_verified_views_on_assignments.sql").read_text(encoding="utf-8").lower()
        archive_gate = (ROOT / "supabase" / "migrations" / "20261205244500_mfq_enforce_scoped_assignments_on_archive.sql").read_text(encoding="utf-8").lower()
        self.assertIn("create or replace function mfq.source_role_assignment_is_active", archive_gate)
        self.assertIn("create or replace view mfq.verified_entity_match_history", gate)
        self.assertIn("create or replace view mfq.verified_research_facts", gate)
        self.assertIn("create or replace function public.mfq_verified_history", gate)
        self.assertIn("create or replace function public.mfq_verified_event_facts", gate)
        self.assertIn("create or replace function public.mfq_verified_score_history", gate)
        self.assertIn("'participant_history','primary'", gate)
        self.assertIn("'event_facts','primary'", gate)
        self.assertIn("'control'", gate)
        self.assertIn("source_role_assignment_is_active(other_s.source_id", gate)

    def test_latest_qc_audit_failure_cannot_fall_back_to_older_pass(self):
        gate = (ROOT / "supabase" / "migrations" / "20261205244600_mfq_gate_verified_views_on_assignments.sql").read_text(encoding="utf-8").lower()
        self.assertNotIn("and a.status = 'pass'", gate)
        self.assertNotIn("and a.expires_at_utc >", gate)
        self.assertIn("and q.status = 'pass'", gate)
        self.assertIn("and q.expires_at_utc >", gate)
        self.assertIn("order by a.checked_at_utc desc", gate)

    def test_qc_discrepancies_create_append_only_quarantine_events(self):
        quarantine = (ROOT / "supabase" / "migrations" / "20261205244700_mfq_qc_quarantine_and_latest_audit_gate.sql").read_text(encoding="utf-8").lower()
        self.assertIn("create table if not exists mfq.source_qc_quarantine_events", quarantine)
        self.assertIn("after insert on mfq.source_quality_audits", quarantine)
        self.assertIn("event_type = 'opened'", quarantine)
        self.assertIn("event_type = 'resolved'", quarantine)
        self.assertIn("before update or delete on mfq.source_qc_quarantine_events", quarantine)
        self.assertIn("create or replace view mfq.source_qc_quarantine_current", quarantine)

    def test_archive_rejects_qc_audit_superseded_before_prediction_cutoff(self):
        quarantine = (ROOT / "supabase" / "migrations" / "20261205244700_mfq_qc_quarantine_and_latest_audit_gate.sql").read_text(encoding="utf-8").lower()
        self.assertIn("newer.checked_at_utc <= new.prediction_time_utc", quarantine)
        self.assertIn("stale qc audit superseded before the prediction cutoff", quarantine)
        self.assertIn("before insert on mfq.predictions", quarantine)

    def test_no_source_is_promoted_or_approved_by_migration(self):
        self.assertNotIn("update mfq.research_sources", self.sql)
        self.assertNotIn("insert into mfq.source_rights_reviews", self.sql)
        self.assertNotIn("insert into mfq.source_role_assignments", self.sql)


if __name__ == "__main__":
    unittest.main()
