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


class ThreeSourceAuditTests(unittest.TestCase):
    def test_default_threshold_is_three(self):
        self.assertEqual(source_audit.MIN_INDEPENDENT_SOURCES, 3)

    def test_two_independent_owners_remain_unverified(self):
        report = source_audit.audit_observations(
            [
                observation("source-a"),
                observation("source-b"),
            ],
            {"source-a": "owner-a", "source-b": "owner-b"},
        )
        self.assertEqual(report[0]["status"], "unverified")
        self.assertEqual(report[0]["independent_source_count"], 2)
        self.assertEqual(report[0]["minimum_required"], 3)

    def test_three_independent_owners_verify_matching_fact(self):
        report = source_audit.audit_observations(
            [
                observation("source-a"),
                observation("source-b"),
                observation("source-c"),
            ],
            {
                "source-a": "owner-a",
                "source-b": "owner-b",
                "source-c": "owner-c",
            },
        )
        self.assertEqual(report[0]["status"], "verified_3plus")
        self.assertEqual(report[0]["independent_source_count"], 3)

    def test_aliases_under_same_owner_count_once(self):
        report = source_audit.audit_observations(
            [
                observation("mirror-a"),
                observation("mirror-b"),
                observation("source-c"),
            ],
            {
                "mirror-a": "owner-a",
                "mirror-b": "owner-a",
                "source-c": "owner-c",
            },
        )
        self.assertEqual(report[0]["status"], "unverified")
        self.assertEqual(report[0]["independent_source_count"], 2)

    def test_conflicting_values_block_three_owner_verification(self):
        report = source_audit.audit_observations(
            [
                observation("source-a", "2-1"),
                observation("source-b", "2-1"),
                observation("source-c", "1-2"),
            ],
            {
                "source-a": "owner-a",
                "source-b": "owner-b",
                "source-c": "owner-c",
            },
        )
        self.assertEqual(report[0]["status"], "conflict")

    def test_cannot_lower_threshold_below_three(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations(
                [observation("source-a")],
                {"source-a": "owner-a"},
                minimum_sources=2,
            )

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            source_audit.audit_observations(
                [observation("unknown")],
                {},
            )


if __name__ == "__main__":
    unittest.main()
