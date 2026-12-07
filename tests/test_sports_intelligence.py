from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from sports_intelligence import (  # noqa: E402
    SportsIntelligenceRequest,
    build_recommendations,
    market_comparison,
)
from evidence_registry import validate_registered_evidence
from supabase_archive_client import ArchiveClientError


def evidence_pair(name):
    return [
        {
            "source_id": "11111111-1111-4111-8111-111111111111",
            "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "captured_at_utc": "2027-01-01T17:30:00Z",
            "url": f"https://primary.example/{name}",
        },
        {
            "source_id": "22222222-2222-4222-8222-222222222222",
            "upstream_owner_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            "captured_at_utc": "2027-01-01T17:30:00Z",
            "url": f"https://control.example/{name}",
        },
    ]


class SportsIntelligenceTests(unittest.TestCase):
    def test_recommendations_are_limited_to_primary_plus_two_backups(self):
        rows = [
            {"id": "p3", "conservative_ev": 0.12, "upset_risk_100": 20},
            {"id": "p1", "conservative_ev": 0.08, "upset_risk_100": 30},
            {"id": "p2", "conservative_ev": 0.10, "upset_risk_100": 25},
            {"id": "p4", "conservative_ev": 0.40, "upset_risk_100": 10},
        ]
        result = build_recommendations({"status": "ANALYZED", "portfolio": rows})

        self.assertEqual(result["primary"]["id"], "p4")
        self.assertEqual([row["id"] for row in result["backups"]], ["p3", "p2"])
        self.assertEqual(len(result["backups"]), 2)
        self.assertFalse(result["no_bet"])

    def test_no_bet_has_no_primary_or_backups(self):
        result = build_recommendations({
            "status": "NO_BET",
            "reason": "No candidate passed the evidence and value gates.",
        })

        self.assertIsNone(result["primary"])
        self.assertEqual(result["backups"], [])
        self.assertTrue(result["no_bet"])

    def test_public_selector_rejects_more_than_three_picks(self):
        candidate = {
            "id": "nba-1",
            "sport": "NBA",
            "event_id": "event-1",
            "event_start_utc": "2027-01-01T20:00:00Z",
            "captured_at_utc": "2027-01-01T18:00:00Z",
            "market": "moneyline",
            "selection": "home",
            "odds": 1.8,
            "classical_probability": 0.62,
            "variance": 0.02,
        }
        with self.assertRaises(ValidationError):
            SportsIntelligenceRequest.model_validate({
                "candidates": [candidate],
                "max_picks": 4,
            })


    def test_no_vig_market_probability_uses_complete_outcome_set(self):
        candidate = SportsIntelligenceRequest.model_validate({
            "candidates": [{
                "id": "nba-2",
                "sport": "NBA",
                "event_id": "event-2",
                "event_start_utc": "2027-01-01T20:00:00Z",
                "captured_at_utc": "2027-01-01T18:00:00Z",
                "market": "moneyline",
                "selection": "home",
                "odds": 1.8,
                "classical_probability": 0.62,
            "variance": 0.02,
                "market_odds": {"home": 1.8, "away": 2.2},
                "market_bookmaker": "Pinnacle",
                "market_source": "https://primary.example/odds_movement",
                "evidence_refs": {"odds_movement": evidence_pair("odds")},
            }]
        }).candidates[0]
        result = market_comparison(candidate)

        self.assertAlmostEqual(result["market_probability_no_vig"], 0.55, places=5)
        self.assertAlmostEqual(result["model_probability_edge_pp"], 7.0, places=2)
        self.assertEqual(result["market_margin_method"], "proportional_normalization")

    def test_market_odds_require_bookmaker_and_source_provenance(self):
        candidate = {
            "id": "nba-3",
            "sport": "NBA",
            "event_id": "event-3",
            "event_start_utc": "2027-01-01T20:00:00Z",
            "captured_at_utc": "2027-01-01T18:00:00Z",
            "market": "moneyline",
            "selection": "home",
            "odds": 1.8,
            "classical_probability": 0.62,
            "variance": 0.02,
            "market_odds": {"home": 1.8, "away": 2.2},
            "market_source": "https://primary.example/odds",
            "evidence_refs": {"odds_movement": evidence_pair("odds")},
        }
        with self.assertRaises(ValidationError):
            SportsIntelligenceRequest.model_validate({"candidates": [candidate]})


    def test_each_six_factor_fact_requires_exactly_one_primary_and_one_control(self):
        candidate = {
            "id": "nhl-crosscheck",
            "sport": "NHL",
            "event_id": "event-crosscheck",
            "event_start_utc": "2027-01-01T20:00:00Z",
            "captured_at_utc": "2027-01-01T18:00:00Z",
            "market": "moneyline",
            "selection": "home",
            "odds": 1.8,
            "classical_probability": 0.62,
            "variance": 0.02,
            "factors": {
                "statistics_form": 8,
                "lineups_injuries": 8,
                "tactics_opponent": 8,
                "motivation_psychology": 8,
                "fatigue_schedule": 8,
                "odds_movement": 8,
            },
            "upset_scenario": {
                "opponent_scoring_routes": 4,
                "favorite_reaction_after_conceding": 7,
                "counterattack_vulnerability": 3,
                "substitutions_depth": 7,
                "favorite_not_scoring_first_risk": 4,
            },
            "evidence_refs": {
                key: [
                    {"source_id": "11111111-1111-4111-8111-111111111111", "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "captured_at_utc": "2027-01-01T17:30:00Z", "url": f"https://primary.example/{key}"},
                    {"source_id": "22222222-2222-4222-8222-222222222222", "upstream_owner_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "captured_at_utc": "2027-01-01T17:30:00Z", "url": f"https://control.example/{key}"},
                ]
                for key in (
                    "statistics_form", "lineups_injuries", "tactics_opponent",
                    "motivation_psychology", "fatigue_schedule", "odds_movement",
                )
            },
        }

        single_source = {**candidate, "evidence_refs": dict(candidate["evidence_refs"])}
        single_source["evidence_refs"]["statistics_form"] = [
            {"source_id": "11111111-1111-4111-8111-111111111111", "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://primary.example/stats"}
        ]
        with self.assertRaisesRegex(ValidationError, "exactly one primary"):
            SportsIntelligenceRequest.model_validate({"candidates": [single_source]})

        same_owner = {**candidate, "evidence_refs": dict(candidate["evidence_refs"])}
        same_owner["evidence_refs"]["statistics_form"] = [
            {"source_id": "11111111-1111-4111-8111-111111111111", "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://primary.example/stats"},
            {"source_id": "33333333-3333-4333-8333-333333333333", "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://second-domain.example/check-stats"}
        ]
        with self.assertRaisesRegex(ValidationError, "exactly one primary"):
            SportsIntelligenceRequest.model_validate({"candidates": [same_owner]})

        three_sources = {**candidate, "evidence_refs": dict(candidate["evidence_refs"])}
        three_sources["evidence_refs"]["statistics_form"] = [
            {"source_id": "11111111-1111-4111-8111-111111111111", "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://primary.example/stats"},
            {"source_id": "22222222-2222-4222-8222-222222222222", "upstream_owner_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://control.example/stats"},
            {"source_id": "33333333-3333-4333-8333-333333333333", "upstream_owner_id": "cccccccc-cccc-4ccc-8ccc-cccccccccccc", "captured_at_utc": "2027-01-01T17:30:00Z", "url": "https://extra.example/stats"},
        ]
        with self.assertRaisesRegex(ValidationError, "exactly one primary"):
            SportsIntelligenceRequest.model_validate({"candidates": [three_sources]})

        validated = SportsIntelligenceRequest.model_validate({"candidates": [candidate]})
        self.assertEqual(len(validated.candidates), 1)
        self.assertEqual(len(validated.candidates[0].evidence_refs["statistics_form"]), 2)

        candidate_model = SportsIntelligenceRequest.model_validate({
            "candidates": [{
                **candidate,
                "market_odds": {"home": 1.8, "away": 2.2},
                "market_bookmaker": "Pinnacle",
                "market_source": "https://primary.example/odds",
            }]
        }).candidates[0]
        verified_evidence = [
            {
                "evidence_kind": kind,
                "verified_sources": [
                    {
                        "source_id": str(reference.source_id),
                        "upstream_owner_id": str(reference.upstream_owner_id),
                        "name": "Pinnacle" if str(reference.source_id) == "11111111-1111-4111-8111-111111111111" else "ControlBook",
                    }
                    for reference in references
                ],
            }
            for kind, references in candidate_model.evidence_refs.items()
        ]
        with patch("evidence_registry.archive_configured", return_value=False):
            with self.assertRaisesRegex(ArchiveClientError, "unavailable"):
                validate_registered_evidence(candidate_model)

        with patch("evidence_registry.archive_configured", return_value=True), patch(
            "evidence_registry.archive_call",
            return_value={"ok": True, "evidence_validation_passed": True, "verified_evidence": verified_evidence},
        ) as archive:
            validate_registered_evidence(candidate_model)
            action, payload = archive.call_args.args
            self.assertEqual(action, "validate_sources")
            self.assertEqual(len(payload["evidence_pairs"]), 6)
            self.assertTrue(all(len(pair["data_sources"]) == 2 for pair in payload["evidence_pairs"]))

        mismatched = [dict(item) for item in verified_evidence]
        mismatched[0] = {
            **mismatched[0],
            "verified_sources": [dict(source) for source in mismatched[0]["verified_sources"]],
        }
        mismatched[0]["verified_sources"][0]["upstream_owner_id"] = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
        with patch("evidence_registry.archive_configured", return_value=True), patch(
            "evidence_registry.archive_call",
            return_value={"ok": True, "evidence_validation_passed": True, "verified_evidence": mismatched},
        ):
            with self.assertRaises(ArchiveClientError):
                validate_registered_evidence(candidate_model)

        candidate_model.market_bookmaker = "UnregisteredBook"
        with patch("evidence_registry.archive_configured", return_value=True), patch(
            "evidence_registry.archive_call",
            return_value={"ok": True, "evidence_validation_passed": True, "verified_evidence": verified_evidence},
        ):
            with self.assertRaisesRegex(ArchiveClientError, "market_bookmaker"):
                validate_registered_evidence(candidate_model)

if __name__ == "__main__":
    unittest.main()
