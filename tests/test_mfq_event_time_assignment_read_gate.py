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

    def test_assignment_creation_is_server_stamped_and_non_retroactive(self):
        self.assertIn("new.created_at_utc := v_now", self.sql)
        self.assertRegex(
            self.sql,
            r"if\s+new\.valid_from_utc\s*<\s*v_now\s+then",
        )
        self.assertRegex(
            self.sql,
            r"if\s+new\.valid_to_utc\s+is\s+not\s+null\s+and\s+new\.valid_to_utc\s*<=\s*v_now\s+then",
        )

    def test_assignment_predicate_is_event_time_and_as_of_bounded(self):
        self.assertIn("a.created_at_utc <= p_effective_at", self.sql)
        self.assertIn("a.created_at_utc <= p_as_of_utc", self.sql)
        self.assertIn("a.valid_from_utc <= p_effective_at", self.sql)
        self.assertIn("a.valid_to_utc > p_effective_at", self.sql)
        self.assertIn("c.closed_at_utc <= p_effective_at", self.sql)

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
