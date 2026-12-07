import unittest

from provenance_contract import ProvenanceContractError, validate_primary_control_qc


AS_OF = "2026-12-07T00:00:00Z"


def valid_row(**changes):
    row = {
        "prediction_eligible": False,
        "primary_source_id": "source-primary",
        "control_source_id": "source-control",
        "primary_upstream_owner_id": "owner-primary",
        "control_upstream_owner_id": "owner-control",
        "primary_dependency_key": "primary-feed-origin",
        "control_dependency_key": "independent-feed-origin",
        "primary_rights_approved": True,
        "control_rights_approved": True,
        "qc_audit_id": "audit-123",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-06T12:00:00Z",
        "qc_expires_at_utc": "2026-12-08T12:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {
            "min_sample_size": 100,
            "max_discrepancy_rate": 0.03,
        },
        "qc_sample_size": 100,
        "qc_match_count": 98,
        "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
    }
    row.update(changes)
    return row


class PrimaryControlContractTests(unittest.TestCase):
    def test_exact_primary_control_pair_with_current_rights_and_passing_qc(self):
        result = validate_primary_control_qc(valid_row(), AS_OF)
        self.assertEqual(result["independent_owner_count"], 2)
        self.assertEqual(result["corroborating_source_ids"], ["source-control", "source-primary"])
        self.assertEqual(result["corroborating_upstream_owner_ids"], ["owner-control", "owner-primary"])
        self.assertEqual(result["primary_dependency_key"], "primary-feed-origin")
        self.assertEqual(result["control_dependency_key"], "independent-feed-origin")
        self.assertEqual(result["verification_rule"], "exactly one primary plus one independent control with distinct dependency lineage, current rights and passing QC")

    def test_same_source_record_cannot_be_primary_and_control(self):
        with self.assertRaisesRegex(ProvenanceContractError, "different source records"):
            validate_primary_control_qc(valid_row(control_source_id="source-primary"), AS_OF)

    def test_same_upstream_owner_cannot_be_primary_and_control(self):
        with self.assertRaisesRegex(ProvenanceContractError, "different upstream owners"):
            validate_primary_control_qc(valid_row(control_upstream_owner_id="owner-primary"), AS_OF)

    def test_shared_upstream_dependency_group_is_rejected(self):
        with self.assertRaisesRegex(ProvenanceContractError, "different upstream dependency groups"):
            validate_primary_control_qc(valid_row(control_dependency_key="primary-feed-origin"), AS_OF)

    def test_both_rights_reviews_must_be_approved(self):
        with self.assertRaisesRegex(ProvenanceContractError, "control source rights"):
            validate_primary_control_qc(valid_row(control_rights_approved=False), AS_OF)

    def test_qc_status_must_be_pass(self):
        with self.assertRaisesRegex(ProvenanceContractError, "has not passed"):
            validate_primary_control_qc(valid_row(qc_status="warning"), AS_OF)

    def test_expired_qc_audit_is_rejected(self):
        with self.assertRaisesRegex(ProvenanceContractError, "expired"):
            validate_primary_control_qc(valid_row(qc_expires_at_utc="2026-12-06T23:59:59Z"), AS_OF)

    def test_qc_audit_after_as_of_is_rejected(self):
        with self.assertRaisesRegex(ProvenanceContractError, "after the requested as-of"):
            validate_primary_control_qc(valid_row(qc_checked_at_utc="2026-12-07T00:00:01Z"), AS_OF)

    def test_unresolved_material_discrepancy_blocks_row(self):
        with self.assertRaisesRegex(ProvenanceContractError, "unresolved material"):
            validate_primary_control_qc(valid_row(qc_unresolved_material_discrepancies=1), AS_OF)

    def test_sample_size_must_meet_approved_minimum(self):
        with self.assertRaisesRegex(ProvenanceContractError, "below the approved minimum"):
            validate_primary_control_qc(valid_row(qc_sample_size=99, qc_match_count=97), AS_OF)

    def test_discrepancy_rate_must_meet_approved_threshold(self):
        with self.assertRaisesRegex(ProvenanceContractError, "exceeds the approved threshold"):
            validate_primary_control_qc(valid_row(qc_discrepancy_count=5, qc_match_count=95), AS_OF)

    def test_counts_must_reconcile_to_sample_size(self):
        with self.assertRaisesRegex(ProvenanceContractError, "do not reconcile"):
            validate_primary_control_qc(valid_row(qc_match_count=97), AS_OF)

    def test_prediction_eligible_rows_are_rejected(self):
        with self.assertRaisesRegex(ProvenanceContractError, "prediction-ineligible"):
            validate_primary_control_qc(valid_row(prediction_eligible=True), AS_OF)


if __name__ == "__main__":
    unittest.main()
