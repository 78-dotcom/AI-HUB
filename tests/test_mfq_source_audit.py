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


def approved(*sources, scopes=None):
    use_scopes = sorted(scopes or audit.REQUIRED_PREDICTION_SCOPES)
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
    def test_two_independent_owners_agree(self):
        rows = [row("League"), row("Provider A")]
        owners = {"League": "league-org", "Provider A": "provider-a"}
        result = audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "verified_2plus")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_one_independent_owner_is_not_enough(self):
        owners = {"League": "league-org"}
        result = audit.audit_observations([row("League")], owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 1)

    def test_brands_with_same_owner_count_as_one(self):
        rows = [row("Provider A"), row("Provider A mirror")]
        owners = {"Provider A": "same-company", "Provider A mirror": "same-company"}
        result = audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "unverified")
        self.assertEqual(result[0]["independent_source_count"], 1)

    def test_two_distinct_owners_verify_even_if_one_has_an_alias(self):
        rows = [row("Provider A"), row("Provider A mirror"), row("Provider B")]
        owners = {
            "Provider A": "same-company",
            "Provider A mirror": "same-company",
            "Provider B": "provider-b",
        }
        result = audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "verified_2plus")
        self.assertEqual(result[0]["independent_source_count"], 2)

    def test_disagreement_blocks_even_with_two_sources(self):
        rows = [row("League", "2"), row("Provider A", "3")]
        owners = {"League": "league", "Provider A": "a"}
        result = audit.audit_observations(rows, owners, rights_registry=approved(*owners))
        self.assertEqual(result[0]["status"], "conflict")

    def test_missing_rights_record_fails_closed(self):
        rows = [row("League"), row("Provider A")]
        owners = {"League": "league", "Provider A": "provider-a"}
        result = audit.audit_observations(rows, owners, rights_registry={})
        self.assertEqual(result[0]["status"], "rights_unverified")
        self.assertEqual(result[0]["independent_source_count"], 0)

    def test_missing_required_scope_blocks_source(self):
        rows = [row("League"), row("Provider A")]
        owners = {"League": "league", "Provider A": "provider-a"}
        scopes = audit.REQUIRED_PREDICTION_SCOPES - {"commercial_use"}
        result = audit.audit_observations(rows, owners, rights_registry=approved(*owners, scopes=scopes))
        self.assertEqual(result[0]["status"], "rights_unverified")

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            audit.audit_observations([row("Unlisted")], {}, rights_registry={})

    def test_naive_timestamp_is_rejected(self):
        item = row("League")
        item["retrieved_at_utc"] = "2026-12-02T10:00:00"
        with self.assertRaises(ValueError):
            audit.audit_observations(
                [item], {"League": "league"}, rights_registry=approved("League")
            )

    def test_minimum_is_fixed_at_two(self):
        for minimum in (0, 1, 3):
            with self.subTest(minimum=minimum):
                with self.assertRaises(ValueError):
                    audit.audit_observations([], {}, minimum_sources=minimum)


if __name__ == "__main__":
    unittest.main()
