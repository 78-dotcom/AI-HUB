import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "source_quality.py"
SPEC = importlib.util.spec_from_file_location("mfq_source_quality", MODULE)
quality = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(quality)


def valid_row(**changes):
    row = {
        "primary_source_id": "primary-uuid",
        "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True,
        "control_source_id": "control-uuid",
        "control_upstream_owner_id": "owner-control",
        "control_rights_approved": True,
        "qc_audit_id": "audit-uuid",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-10T12:00:00Z",
        "qc_expires_at_utc": "2026-12-11T12:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
        "qc_sample_size": 100,
        "qc_match_count": 98,
        "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
    }
    row.update(changes)
    return row


class PrimaryControlQualityTests(unittest.TestCase):
    def test_accepts_one_rights_approved_primary_and_independent_passing_control(self):
        row = valid_row()
        self.assertIs(quality.validate_primary_control_provenance(row), row)

    def test_audit_must_be_current_at_prediction_time(self):
        with self.assertRaisesRegex(quality.SourceQualityError, "expired"):
            quality.validate_primary_control_provenance(
                valid_row(), as_of_utc="2026-12-11T12:00:00Z"
            )
        with self.assertRaisesRegex(quality.SourceQualityError, "after prediction"):
            quality.validate_primary_control_provenance(
                valid_row(qc_checked_at_utc="2026-12-10T20:00:00Z"),
                as_of_utc="2026-12-10T19:00:00Z",
            )

    def test_rejects_same_owner_or_same_source_as_control(self):
        for changes in (
            {"control_upstream_owner_id": "owner-primary"},
            {"control_source_id": "primary-uuid"},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(quality.SourceQualityError):
                    quality.validate_primary_control_provenance(valid_row(**changes))

    def test_rejects_missing_rights_or_nonpassing_qc(self):
        for changes in (
            {"primary_rights_approved": False},
            {"control_rights_approved": False},
            {"qc_status": "warning"},
            {"qc_status": "fail"},
            {"qc_status": "expired"},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(quality.SourceQualityError):
                    quality.validate_primary_control_provenance(valid_row(**changes))

    def test_rejects_unreconciled_or_invalid_audit_denominator(self):
        for changes in (
            {"qc_sample_size": 0},
            {"qc_match_count": 97},
            {"qc_discrepancy_count": -1},
            {"qc_unresolved_material_discrepancies": 1},
            {"qc_threshold_policy": {"min_sample_size": 101, "max_discrepancy_rate": 0.03}},
            {"qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.01}},
            {"qc_threshold_policy": {"min_sample_size": 100.5, "max_discrepancy_rate": 0.03}},
            {"qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": "0.03"}},
            {"qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 1.2}},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(quality.SourceQualityError):
                    quality.validate_primary_control_provenance(valid_row(**changes))

    def test_rejects_non_integer_audit_counts(self):
        for field, value in (
            ("qc_sample_size", 100.5),
            ("qc_match_count", "98"),
            ("qc_discrepancy_count", True),
            ("qc_unresolved_material_discrepancies", 0.0),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(quality.SourceQualityError, "must be integers"):
                    quality.validate_primary_control_provenance(valid_row(**{field: value}))

    def test_qc_audit_availability_timestamp_is_database_stamped(self):
        repo_root = Path(__file__).resolve().parents[1]
        migration = (
            repo_root / "supabase" / "migrations"
            / "20261205243000_mfq_primary_control_source_qc_gate.sql"
        ).read_text(encoding="utf-8")
        self.assertIn("v_recorded_at := clock_timestamp();", migration)
        self.assertIn("NEW.checked_at_utc := v_recorded_at;", migration)
        self.assertIn("NEW.created_at_utc := v_recorded_at;", migration)

    def test_sql_readers_revalidate_current_upstream_owner_bindings(self):
        repo_root = Path(__file__).resolve().parents[1]
        migration = (
            repo_root / "supabase" / "migrations"
            / "20261205243000_mfq_primary_control_source_qc_gate.sql"
        ).read_text(encoding="utf-8")
        self.assertEqual(
            migration.count("primary_rights.upstream_owner_id = s.upstream_owner_id"), 4
        )
        self.assertEqual(
            migration.count("primary_rights.upstream_owner_id = source.upstream_owner_id"), 1
        )
        self.assertEqual(
            migration.count("control_rights.upstream_owner_id = a.control_upstream_owner_id"), 4
        )
        self.assertEqual(
            migration.count("a.primary_upstream_owner_id = s.upstream_owner_id"), 4
        )
        self.assertEqual(
            migration.count("a.control_upstream_owner_id <> s.upstream_owner_id"), 4
        )

    def test_requires_explicit_audit_provenance_and_timezone(self):
        for changes in (
            {"qc_policy_version": ""},
            {"qc_audit_id": ""},
            {"qc_checked_at_utc": "2026-12-10T12:00:00"},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(quality.SourceQualityError):
                    quality.validate_primary_control_provenance(valid_row(**changes))


if __name__ == "__main__":
    unittest.main()
