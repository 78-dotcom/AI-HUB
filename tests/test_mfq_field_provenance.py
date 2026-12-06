import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "field_provenance.py"
SPEC = importlib.util.spec_from_file_location("mfq_field_provenance", MODULE)
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


def valid_record(value, **changes):
    row = {
        "lineage_id": "lineage-1",
        "record_kind": "event_fact",
        "record_id": "observation-1",
        "field_path": "/fact_value/shots_for",
        "field_group": "event_facts",
        "primary_assignment_id": "assignment-primary",
        "control_assignment_id": "assignment-control",
        "primary_source_id": "source-primary",
        "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True,
        "control_source_id": "source-control",
        "control_upstream_owner_id": "owner-control",
        "control_rights_approved": True,
        "qc_audit_id": "audit-1",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-06T10:00:00Z",
        "qc_expires_at_utc": "2026-12-07T10:00:00Z",
        "qc_policy_version": "shots-v1",
        "qc_threshold_policy": {"min_sample_size": 20, "max_discrepancy_rate": 0.05},
        "qc_sample_size": 20,
        "qc_match_count": 20,
        "qc_discrepancy_count": 0,
        "qc_unresolved_material_discrepancies": 0,
        "observed_at_utc": "2026-12-05T20:00:00Z",
        "ingested_at_utc": "2026-12-05T20:05:00Z",
        "as_of_utc": "2026-12-06T11:00:00Z",
        "field_value": value,
        "value_sha256": adapter.canonical_value_sha256(value),
        "canonicalization_version": "postgres-jsonb-text-v1",
    }
    row.update(changes)
    return row


class FieldProvenanceTests(unittest.TestCase):
    def validate(self, values, records, paths=None, cutoff="2026-12-06T12:00:00Z"):
        return adapter.validate_feature_lineage(
            values, records, required_paths=paths or list(values), as_of_utc=cutoff
        )

    def test_accepts_one_field_with_complete_lineage(self):
        value = {"shots": 31}
        result = self.validate({"/fact_value/shots_for": value}, [valid_record(value)])
        self.assertEqual(list(result), ["/fact_value/shots_for"])

    def test_resolves_nested_json_pointer(self):
        value = 31
        result = self.validate({"fact_value": {"shots_for": value}}, [valid_record(value)], paths=["/fact_value/shots_for"])
        self.assertEqual(result["/fact_value/shots_for"]["field_group"], "event_facts")

    def test_resolves_array_indices_and_escaped_pointer_tokens(self):
        value = {"x/y": 7, "tilde~key": 8}
        values = {"fact_value": [{"x/y": 7, "tilde~key": 8}]}
        first = valid_record(7, field_path="/fact_value/0/x~1y")
        second = valid_record(8, field_path="/fact_value/0/tilde~0key", lineage_id="lineage-2")
        result = self.validate(values, [first, second], paths=["/fact_value/0/x~1y", "/fact_value/0/tilde~0key"])
        self.assertEqual(set(result), {"/fact_value/0/x~1y", "/fact_value/0/tilde~0key"})

    def test_qc_for_one_metric_does_not_validate_another_metric(self):
        values = {"fact_value": {"shots_for": 31, "goalie_save_pct": 0.925}}
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate(values, [valid_record(31)], paths=["/fact_value/shots_for", "/fact_value/goalie_save_pct"])

    def test_missing_or_duplicate_lineage_fails_closed(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [])
        record = valid_record(31)
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [record, dict(record, lineage_id="lineage-2")])

    def test_same_owner_mirror_cannot_be_control(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, control_upstream_owner_id="owner-primary")
            ])

    def test_control_is_qc_only_and_rights_are_checked(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, control_rights_approved=False)
            ])
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, primary_rights_approved=False)
            ])

    def test_participant_history_is_blocked_until_field_owner_lineage_exists(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"stats": {"shots_for": 31}}, [
                valid_record(31, record_kind="participant_history", field_path="/stats/shots_for")
            ], paths=["/stats/shots_for"])

    def test_database_lineage_snapshot_must_match_feature_value(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 32}, [valid_record(31)])

    def test_database_digest_format_and_canonicalization_are_enforced(self):
        for changes in (
            {"value_sha256": "not-a-sha256"},
            {"canonicalization_version": "python-json-dumps-v1"},
        ):
            with self.subTest(changes=changes), self.assertRaises(adapter.FieldProvenanceError):
                self.validate({"/fact_value/shots_for": 31}, [valid_record(31, **changes)])

    def test_qc_warning_expiry_and_post_cutoff_data_fail(self):
        for changes in (
            {"qc_status": "warning"},
            {"qc_expires_at_utc": "2026-12-06T11:59:59Z"},
            {"qc_checked_at_utc": "2026-12-06T12:00:01Z"},
            {"observed_at_utc": "2026-12-06T12:00:01Z"},
            {"ingested_at_utc": "2026-12-06T12:00:01Z"},
            {"as_of_utc": "2026-12-06T12:00:01Z"},
        ):
            with self.subTest(changes=changes), self.assertRaises(adapter.FieldProvenanceError):
                self.validate({"/fact_value/shots_for": 31}, [valid_record(31, **changes)])

    def test_qc_threshold_and_denominator_are_enforced(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, qc_sample_size=10, qc_match_count=10,
                             qc_threshold_policy={"min_sample_size": 20, "max_discrepancy_rate": 0.05})
            ])
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, qc_match_count=19, qc_discrepancy_count=0)
            ])

    def test_requires_timezone_and_canonical_paths(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, ingested_at_utc="2026-12-05T20:05:00")
            ])
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"fact_value.shots_for": 31}, [valid_record(31)])
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"fact_value": {"shots_for": 31}}, [
                valid_record(31, field_path="/fact_value/bad~2escape")
            ], paths=["/fact_value/bad~2escape"])

    def test_source_publication_after_cutoff_fails(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"/fact_value/shots_for": 31}, [
                valid_record(31, source_published_at_utc="2026-12-06T12:00:01Z")
            ])

    def test_missing_nested_value_fails(self):
        with self.assertRaises(adapter.FieldProvenanceError):
            self.validate({"fact_value": {"shots_against": 12}}, [valid_record(31)], paths=["/fact_value/shots_for"])


if __name__ == "__main__":
    unittest.main()
