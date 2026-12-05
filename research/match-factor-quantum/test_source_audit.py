import unittest

import source_audit


def observation(source, owner_value="2-1", event="event-1", fact="final_score"):
    return {
        "event_key": event,
        "fact_key": fact,
        "fact_value": owner_value,
        "source_name": source,
        "source_url": f"https://example.test/{source}",
        "retrieved_at_utc": "2026-12-04T20:00:00Z",
    }


REQUIRED_SCOPES = sorted(audit.REQUIRED_PREDICTION_SCOPES)
def run_audit(rows, registry, **kwargs):
    rights = {
        name: {
            "status": "approved",
            "scopes": REQUIRED_SCOPES,
            "reviewed_at_utc": "2026-12-01T10:00:00Z",
            "reviewed_by": "independent-reviewer",
            "basis_url": "https://provider.example/terms",
        }
        for name in registry
    }
    return audit.audit_observations(rows, registry, rights_registry=rights, **kwargs)


class TwoSourceAuditTests(unittest.TestCase):
    def test_default_threshold_is_two(self):
        self.assertEqual(source_audit.MIN_INDEPENDENT_SOURCES, 2)

    def test_two_independent_owners_verify_matching_fact(self):
        report = source_audit.audit_observations(
            [observation("source-a"), observation("source-b")],
            {"source-a": "owner-a", "source-b": "owner-b"},
        )
        self.assertEqual(report[0]["status"], "verified_2plus")
        self.assertEqual(report[0]["independent_source_count"], 2)
        self.assertEqual(report[0]["minimum_required"], 2)

    def test_more_than_two_independent_owners_also_verify(self):
        report = source_audit.audit_observations(
            [observation("source-a"), observation("source-b"), observation("source-c")],
            {"source-a": "owner-a", "source-b": "owner-b", "source-c": "owner-c"},
        )
        self.assertEqual(report[0]["status"], "verified_2plus")
        self.assertEqual(report[0]["independent_source_count"], 3)

    def test_aliases_under_same_owner_do_not_count_twice(self):
        report = source_audit.audit_observations(
            [observation("mirror-a"), observation("mirror-b")],
            {"mirror-a": "owner-a", "mirror-b": "owner-a"},
        )
        self.assertEqual(report[0]["status"], "unverified")
        self.assertEqual(report[0]["independent_source_count"], 1)

    def test_conflicting_values_block_two_owner_verification(self):
        report = source_audit.audit_observations(
            [observation("source-a", "2-1"), observation("source-b", "1-2")],
            {"source-a": "owner-a", "source-b": "owner-b"},
        )
        self.assertEqual(report[0]["status"], "conflict")

    def test_cannot_lower_threshold_below_two(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations(
                [observation("source-a")], {"source-a": "owner-a"}, minimum_sources=1
            )

    def test_missing_rights_record_fails_closed(self):
        rows = [row("League"), row("Provider A")]
        registry = {"League": "league", "Provider A": "provider-a"}
        result = audit.audit_observations(rows, registry, rights_registry={})
        self.assertEqual(result[0]["status"], "rights_unverified")
        self.assertEqual(result[0]["independent_source_count"], 0)

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations([observation("unknown")], {})


if __name__ == "__main__":
    unittest.main()
