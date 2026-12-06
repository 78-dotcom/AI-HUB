import unittest

import source_audit


def observation(source, value="2-1"):
    return {
        "event_key": "event-1",
        "fact_key": "final_score",
        "fact_value": value,
        "source_name": source,
        "source_url": f"https://example.test/{source}",
        "retrieved_at_utc": "2026-12-04T20:00:00Z",
    }


def approved(*sources, scopes=None):
    use_scopes = sorted(scopes or source_audit.REQUIRED_PREDICTION_SCOPES)
    return {
        source: {
            "status": "approved",
            "scopes": use_scopes,
            "reviewed_at_utc": "2026-12-01T10:00:00Z",
            "reviewed_by": "independent-reviewer",
            "basis_url": "https://provider.example/terms",
        }
        for source in sources
    }


class TwoSourceAuditTests(unittest.TestCase):
    def test_default_threshold_is_two(self):
        self.assertEqual(source_audit.MIN_INDEPENDENT_SOURCES, 2)

    def test_two_independent_rights_cleared_owners_verify(self):
        rows = [observation("source-a"), observation("source-b")]
        owners = {"source-a": "owner-a", "source-b": "owner-b"}
        result = source_audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "verified_2plus")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_same_owner_aliases_count_once(self):
        rows = [observation("mirror-a"), observation("mirror-b")]
        owners = {"mirror-a": "owner-a", "mirror-b": "owner-a"}
        result = source_audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 1)

    def test_conflict_blocks_verification(self):
        rows = [observation("source-a", "2-1"), observation("source-b", "1-2")]
        owners = {"source-a": "owner-a", "source-b": "owner-b"}
        result = source_audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "conflict")

    def test_missing_rights_record_fails_closed(self):
        rows = [observation("source-a"), observation("source-b")]
        owners = {"source-a": "owner-a", "source-b": "owner-b"}
        result = source_audit.audit_observations(rows, owners, rights_registry={})
        self.assertEqual(result[0]["status"], "rights_unverified")
        self.assertEqual(result[0]["independent_source_count"], 0)

    def test_unknown_rights_scope_is_rejected(self):
        rights = approved("source-a")
        rights["source-a"]["scopes"].append("unreviewed_magic_permission")
        with self.assertRaises(ValueError):
            source_audit.audit_observations(
                [observation("source-a")], {"source-a": "owner-a"}, rights_registry=rights
            )

    def test_missing_required_scope_excludes_source(self):
        rows = [observation("source-a"), observation("source-b")]
        owners = {"source-a": "owner-a", "source-b": "owner-b"}
        scopes = source_audit.REQUIRED_PREDICTION_SCOPES - {"commercial_use"}
        result = source_audit.audit_observations(rows, owners, rights_registry=approved(*owners, scopes=scopes))
        self.assertEqual(result[0]["status"], "rights_unverified")

    def test_two_eligible_owners_can_verify_with_blocked_third_source(self):
        rows = [observation("source-a"), observation("source-b"), observation("blocked")]
        owners = {"source-a": "owner-a", "source-b": "owner-b", "blocked": "owner-c"}
        rights = approved("source-a", "source-b")
        rights["blocked"] = {
            "status": "restricted", "scopes": [],
            "reviewed_at_utc": "2026-12-01T10:00:00Z",
            "reviewed_by": "reviewer", "basis_url": "https://blocked.example/terms",
        }
        result = source_audit.audit_observations(rows, owners, rights_registry=rights)
        self.assertEqual(result[0]["status"], "verified_2plus")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations([observation("unknown")], {}, rights_registry={})

    def test_minimum_is_fixed_at_two(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations([], {}, minimum_sources=3)


if __name__ == "__main__":
    unittest.main()
