from pathlib import Path
import re
import unittest


MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "supabase"
    / "migrations"
    / "20261206090000_mfq_event_time_primary_assignment_read_gate.sql"
)


class EventTimeAssignmentReadGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8").lower()

    def test_assignment_creation_is_server_stamped(self):
        self.assertIn("new.created_at_utc := clock_timestamp()", self.sql)
        self.assertNotIn("new.valid_from_utc <", self.sql)
        self.assertNotIn("new.valid_to_utc <=", self.sql)

    def test_historical_assignment_is_allowed_but_not_before_its_creation_cutoff(self):
        self.assertIn("a.created_at_utc <= p_as_of_utc", self.sql)
        self.assertNotIn("a.created_at_utc <= p_effective_at", self.sql)
        self.assertIn("a.valid_from_utc <= p_effective_at", self.sql)
        self.assertIn("a.valid_to_utc > p_effective_at", self.sql)
        self.assertIn("c.closed_at_utc <= p_effective_at", self.sql)

    def test_archive_requires_assignments_and_qc_by_prediction_time(self):
        self.assertIn(
            "create or replace function mfq.assert_archive_primary_qc_assignments()",
            self.sql,
        )
        self.assertGreaterEqual(
            self.sql.count("a.created_at_utc <= new.prediction_time_utc"),
            2,
        )
        self.assertIn(
            "v_audit_row.checked_at_utc > new.prediction_time_utc",
            self.sql,
        )
        self.assertIn(
            "v_audit_row.expires_at_utc <= new.prediction_time_utc",
            self.sql,
        )

    def test_legacy_score_view_is_retired_as_a_direct_read_path(self):
        self.assertIn(
            "alter view mfq.verified_score_history",
            self.sql,
        )
        self.assertIn(
            "rename to verified_score_history_pre_assignment_gate",
            self.sql,
        )
        self.assertIn(
            "revoke all on table mfq.verified_score_history_pre_assignment_gate",
            self.sql,
        )
        self.assertIn(
            "from public, anon, authenticated, service_role",
            self.sql,
        )

    def test_both_primary_and_control_are_required_on_every_verified_read(self):
        expected = {
            "verified_entity_match_history": ("primary", "control"),
            "verified_research_facts": ("primary", "control"),
            "mfq_verified_history": ("primary", "control"),
            "mfq_verified_event_facts": ("primary", "control"),
            "mfq_verified_score_history": ("primary", "control"),
        }
        for object_name, roles in expected.items():
            with self.subTest(object_name=object_name):
                self.assertIn(object_name, self.sql)
                for role in roles:
                    self.assertRegex(
                        self.sql,
                        rf"source_assignment_valid_at\([\s\S]{{0,700}}'{role}'",
                    )

    def test_client_roles_do_not_receive_verified_rpc_access(self):
        for signature in (
            "public.mfq_verified_history(text, date, timestamptz)",
            "public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])",
            "public.mfq_verified_score_history(text, date, timestamptz, text[])",
        ):
            with self.subTest(signature=signature):
                self.assertIn(
                    f"revoke all on function {signature}",
                    self.sql,
                )
                self.assertRegex(
                    self.sql,
                    re.escape(f"grant execute on function {signature}")
                    + r"[\s\S]{0,180}to service_role",
                )


if __name__ == "__main__":
    unittest.main()
