import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "source_audit.py"
SPEC = importlib.util.spec_from_file_location("mfq_source_audit", MODULE)
source_audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(source_audit)


def assignment(name, role, start="2026-01-01T00:00:00Z", end=""):
    return {
        "sport": "NBA", "competition": "NBA", "field_group": "participant_history",
        "source_role": role, "source_name": name,
        "source_url": f"https://{name.lower().replace(' ', '')}.example/feed",
        "valid_from_utc": start, "valid_to_utc": end,
    }


def rights(*items):
    out = {}
    for name, role in items:
        scopes = source_audit.PRIMARY_SCOPES if role == "primary" else source_audit.CONTROL_SCOPES
        out[name] = {
            "status": "approved", "scopes": sorted(scopes),
            "reviewed_at_utc": "2025-12-01T10:00:00Z",
            "reviewed_by": "independent-reviewer",
            "basis_url": "https://provider.example/terms",
        }
    return out


class PrimaryControlAssignmentAuditTests(unittest.TestCase):
    def test_one_primary_plus_one_control_is_ready(self):
        rows = [assignment("Primary A", "primary"), assignment("QC B", "control")]
        owners = {"Primary A": "owner-a", "QC B": "owner-b"}
        result = source_audit.audit_assignments(rows, owners, rights_registry=rights(("Primary A", "primary"), ("QC B", "control")))
        self.assertEqual(result[0]["status"], "ready")
        self.assertEqual(len(result[0]["primary_source"]), 1)
        self.assertEqual(len(result[0]["control_check"]), 1)
        self.assertFalse(result[0]["control_is_feature_source"])
        self.assertFalse(result[0]["third_source_required"])

    def test_missing_control_blocks_scope(self):
        rows = [assignment("Primary A", "primary")]
        result = source_audit.audit_assignments(rows, {"Primary A": "owner-a"}, rights_registry=rights(("Primary A", "primary")))
        self.assertEqual(result[0]["status"], "blocked")
        self.assertTrue(any("No independent Control" in x for x in result[0]["problems"]))

    def test_missing_primary_blocks_scope(self):
        rows = [assignment("QC B", "control")]
        result = source_audit.audit_assignments(rows, {"QC B": "owner-b"}, rights_registry=rights(("QC B", "control")))
        self.assertEqual(result[0]["status"], "blocked")
        self.assertTrue(any("No Primary" in x for x in result[0]["problems"]))

    def test_same_upstream_owner_is_not_independent(self):
        rows = [assignment("Primary A", "primary"), assignment("QC mirror", "control")]
        owners = {"Primary A": "same-owner", "QC mirror": "same-owner"}
        result = source_audit.audit_assignments(rows, owners, rights_registry=rights(("Primary A", "primary"), ("QC mirror", "control")))
        self.assertEqual(result[0]["status"], "blocked")

    def test_two_primaries_overlapping_same_scope_are_rejected(self):
        rows = [assignment("Primary A", "primary"), assignment("Primary B", "primary"), assignment("QC C", "control")]
        owners = {"Primary A": "owner-a", "Primary B": "owner-b", "QC C": "owner-c"}
        result = source_audit.audit_assignments(rows, owners, rights_registry=rights(("Primary A", "primary"), ("Primary B", "primary"), ("QC C", "control")))
        self.assertEqual(result[0]["status"], "blocked")
        self.assertTrue(any("Overlapping primary assignments" in x for x in result[0]["problems"]))

    def test_control_needs_only_qc_rights(self):
        rows = [assignment("Primary A", "primary"), assignment("QC B", "control")]
        owners = {"Primary A": "owner-a", "QC B": "owner-b"}
        qc_rights = rights(("Primary A", "primary"), ("QC B", "control"))
        qc_rights["QC B"]["scopes"] = ["collection", "quality_validation"]
        result = source_audit.audit_assignments(rows, owners, rights_registry=qc_rights)
        self.assertEqual(result[0]["status"], "ready")

    def test_missing_control_qc_rights_blocks_scope(self):
        rows = [assignment("Primary A", "primary"), assignment("QC B", "control")]
        owners = {"Primary A": "owner-a", "QC B": "owner-b"}
        qc_rights = rights(("Primary A", "primary"), ("QC B", "control"))
        qc_rights["QC B"]["scopes"] = ["collection"]
        result = source_audit.audit_assignments(rows, owners, rights_registry=qc_rights)
        self.assertEqual(result[0]["status"], "blocked")

    def test_naive_timestamp_is_rejected(self):
        rows = [assignment("Primary A", "primary"), assignment("QC B", "control")]
        rows[0]["valid_from_utc"] = "2026-01-01T00:00:00"
        with self.assertRaises(ValueError):
            source_audit.audit_assignments(rows, {"Primary A": "owner-a", "QC B": "owner-b"}, rights_registry=rights(("Primary A", "primary"), ("QC B", "control")))

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            source_audit.audit_assignments([assignment("Unknown", "primary")], {}, rights_registry={})


if __name__ == "__main__":
    unittest.main()
