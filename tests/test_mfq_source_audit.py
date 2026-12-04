import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "source_audit.py"
SPEC = importlib.util.spec_from_file_location("mfq_source_audit", MODULE)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def row(source, value="2"):
    return {
        "event_key": "NBA:2026-12-01:TEAM-A:TEAM-B",
        "fact_key": "final_score.home",
        "fact_value": value,
        "source_name": source,
        "source_url": f"https://{source.lower().replace(' ', '')}.example/match/1",
        "retrieved_at_utc": "2026-12-02T10:00:00Z",
    }


class ThreeSourceAuditTests(unittest.TestCase):
    def test_three_independent_owners_agree(self):
        rows = [row("League"), row("Provider A"), row("Provider B")]
        registry = {
            "League": "league-org",
            "Provider A": "provider-a",
            "Provider B": "provider-b",
        }
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "verified_3plus")
        self.assertEqual(result[0]["independent_source_count"], 3)

    def test_two_independent_owners_are_not_enough(self):
        rows = [row("League"), row("Provider A")]
        registry = {"League": "league-org", "Provider A": "provider-a"}
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_one_independent_owner_is_not_enough(self):
        rows = [row("League")]
        registry = {"League": "league-org"}
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 1)

    def test_brands_with_same_owner_count_as_one(self):
        rows = [row("Provider A"), row("Provider A mirror"), row("Provider B")]
        registry = {
            "Provider A": "same-company",
            "Provider A mirror": "same-company",
            "Provider B": "provider-b",
        }
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_three_distinct_owners_verify_even_if_one_has_an_alias(self):
        rows = [
            row("Provider A"), row("Provider A mirror"),
            row("Provider B"), row("Provider C"),
        ]
        registry = {
            "Provider A": "same-company",
            "Provider A mirror": "same-company",
            "Provider B": "provider-b",
            "Provider C": "provider-c",
        }
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "verified_3plus")
        self.assertEqual(result[0]["independent_source_count"], 3)

    def test_disagreement_blocks_even_with_three_sources(self):
        rows = [row("League", "2"), row("Provider A", "3"), row("Provider B", "2")]
        registry = {"League": "league", "Provider A": "a", "Provider B": "b"}
        result = audit.audit_observations(rows, registry)
        self.assertEqual(result[0]["status"], "conflict")

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            audit.audit_observations([row("Unlisted")], {})

    def test_naive_timestamp_is_rejected(self):
        item = row("League")
        item["retrieved_at_utc"] = "2026-12-02T10:00:00"
        with self.assertRaises(ValueError):
            audit.audit_observations([item], {"League": "league"})

    def test_minimum_cannot_be_weakened_below_three(self):
        for minimum in (0, 1, 2):
            with self.subTest(minimum=minimum):
                with self.assertRaises(ValueError):
                    audit.audit_observations([], {}, minimum_sources=minimum)


if __name__ == "__main__":
    unittest.main()
