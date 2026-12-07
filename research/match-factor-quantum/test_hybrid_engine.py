import sys
from unittest.mock import patch
import unittest
from pydantic import ValidationError
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from hybrid_engine import HybridAnalyzeRequest, analyze_hybrid


def evidence_pair(name):
    return [
        {
            "source_id": "11111111-1111-4111-8111-111111111111",
            "upstream_owner_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "captured_at_utc": "2026-12-02T16:30:00Z",
            "url": f"https://primary.example/{name}",
        },
        {
            "source_id": "22222222-2222-4222-8222-222222222222",
            "upstream_owner_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            "captured_at_utc": "2026-12-02T16:30:00Z",
            "url": f"https://control.example/{name}",
        },
    ]


class HybridEngineTests(unittest.TestCase):
    def make_request(self):
        sports = ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"]
        candidates = []
        for index, sport in enumerate(sports):
            candidates.append({
                "id": f"pick-{sport.lower()}",
                "sport": sport,
                "event_id": f"event-{index}",
                "event_start_utc": "2026-12-03T19:00:00Z",
                "captured_at_utc": "2026-12-02T17:00:00Z",
                "market": "moneyline",
                "selection": "home",
                "odds": 2.0 + index * 0.05,
                "classical_probability": 0.60,
                "probability_uncertainty": 0.02,
                "probability_provenance": {
                    "source": "research-calibration-registry",
                    "model_version": "walk-forward-v1",
                    "calibration_method": "chronological_walk_forward",
                    "calibration_sample_size": 500,
                "validation_market": "moneyline",
                "calibration_artifact_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                "validation_brier_score": 0.19,
                "validation_log_loss": 0.56,
                    "validation_window_start_utc": "2026-01-01T00:00:00Z",
                    "validation_window_end_utc": "2026-11-30T23:59:59Z",
                    "calibrated_at_utc": "2026-12-01T00:00:00Z",
                },
                "variance": 0.01 + index * 0.001,
                "correlations": {},
                "factors": {
                    "statistics_form": 8,
                    "lineups_injuries": 8,
                    "tactics_opponent": 8,
                    "motivation_psychology": 8,
                    "fatigue_schedule": 8,
                    "odds_movement": 8,
                },
                "upset_scenario": {
                    "opponent_scoring_routes": 3,
                    "favorite_reaction_after_conceding": 8,
                    "counterattack_vulnerability": 3,
                    "substitutions_depth": 8,
                    "favorite_not_scoring_first_risk": 3,
                },
                "evidence_refs": {
                    "statistics_form": evidence_pair("stats"),
                    "lineups_injuries": evidence_pair("lineups"),
                    "tactics_opponent": evidence_pair("tactics"),
                    "motivation_psychology": evidence_pair("motivation"),
                    "fatigue_schedule": evidence_pair("schedule"),
                    "odds_movement": evidence_pair("odds"),
                },
            })
        return HybridAnalyzeRequest(
            candidates=candidates,
            max_picks=3,
            reads=4,
            sweeps=20,
            qaoa_grid_size=4,
            qaoa_shots=128,
            seed=17,
        )

    def test_all_eight_sports_flow_through_one_hybrid_portfolio(self):
        with patch.dict("os.environ", {
            "MFQ_APPROVED_CALIBRATION_ARTIFACTS": "a" * 64,
            "MFQ_ENABLE_HYBRID_PORTFOLIO": "true",
        }):
            result = analyze_hybrid(self.make_request())
        self.assertEqual(result["status"], "ANALYZED")
        self.assertEqual(set(result["coverage"]), {"NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"})
        self.assertTrue(all(result["coverage"][sport]["submitted"] == 1 for sport in result["coverage"]))
        self.assertLessEqual(len(result["portfolio"]), 3)
        self.assertIn("exact_classical", result["solver_comparison"])
        self.assertIn("classical_simulated_annealing", result["solver_comparison"])
        self.assertIn("local_qaoa_statevector", result["solver_comparison"])
        self.assertFalse(result["hardware_qpu"])
        # QAOA is an optimizer/cross-check, not a second probability generator.
        for selected in result["portfolio"]:
            self.assertEqual(selected["classical_probability"], 0.60)

    def test_no_positive_conservative_ev_returns_no_bet(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        for row in rows:
            row["odds"] = 1.1
        result = analyze_hybrid(HybridAnalyzeRequest(
            candidates=rows, max_picks=2,
        ))
        self.assertEqual(result["status"], "NO_BET")
        self.assertEqual(result["portfolio"], [])

    def test_max_picks_is_a_ceiling_and_optimizer_can_choose_one(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        for index, row in enumerate(rows):
            row["odds"] = 2.0
            row["classical_probability"] = 0.60
            row["probability_uncertainty"] = 0.02
            row["variance"] = 0.01 if index == 0 else 0.5
            row["correlations"] = {}
        with patch.dict("os.environ", {
            "MFQ_APPROVED_CALIBRATION_ARTIFACTS": "a" * 64,
            "MFQ_ENABLE_HYBRID_PORTFOLIO": "true",
        }):
            result = analyze_hybrid(HybridAnalyzeRequest(
                candidates=rows, max_picks=3, risk_aversion=1.0,
                reads=4, sweeps=20, qaoa_grid_size=4, qaoa_shots=128, seed=17,
            ))
        self.assertEqual(result["status"], "ANALYZED")
        self.assertEqual(result["requested_max_picks"], 3)
        self.assertEqual(result["selected_count"], 1)
        self.assertEqual(len(result["portfolio"]), 1)
        self.assertEqual(result["portfolio"][0]["id"], "pick-nhl")
        self.assertEqual(result["cardinality_search"]["chosen_cardinality"], 1)

    def test_risk_adjusted_empty_portfolio_returns_no_bet(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        for row in rows:
            row["odds"] = 2.0
            row["classical_probability"] = 0.60
            row["probability_uncertainty"] = 0.02
            row["variance"] = 1.0
            row["correlations"] = {}
        with patch.dict("os.environ", {
            "MFQ_APPROVED_CALIBRATION_ARTIFACTS": "a" * 64,
            "MFQ_ENABLE_HYBRID_PORTFOLIO": "true",
        }):
            result = analyze_hybrid(HybridAnalyzeRequest(
                candidates=rows, max_picks=3, risk_aversion=1.0,
                reads=4, sweeps=20, qaoa_grid_size=4, qaoa_shots=128, seed=17,
            ))
        self.assertEqual(result["status"], "NO_BET")
        self.assertEqual(result["selected_count"], 0)
        self.assertEqual(result["portfolio"], [])
        self.assertEqual(result["cardinality_search"]["chosen_cardinality"], 0)

    def test_risk_variance_is_required_not_silently_zero(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[0].pop("variance")
        with self.assertRaises(ValidationError):
            HybridAnalyzeRequest(candidates=rows, max_picks=1)

    def test_duplicate_candidate_ids_are_rejected(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[1]["id"] = rows[0]["id"]
        with self.assertRaises(ValueError):
            analyze_hybrid(HybridAnalyzeRequest(candidates=rows, max_picks=2))

    def test_missing_probability_provenance_forces_no_bet(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        for row in rows:
            row["probability_provenance"] = None
        result = analyze_hybrid(HybridAnalyzeRequest(
            candidates=rows, max_picks=3, reads=4, sweeps=20,
            qaoa_grid_size=4, qaoa_shots=128, seed=17,
        ))
        self.assertEqual(result["status"], "NO_BET")
        self.assertEqual(result["portfolio"], [])
        self.assertTrue(all(row["probability_gate"] == "INCOMPLETE" for row in result["candidates"]))

    def test_stale_probability_calibration_is_rejected(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[0]["probability_provenance"]["validation_window_end_utc"] = "2026-05-30T23:59:59Z"
        rows[0]["probability_provenance"]["calibrated_at_utc"] = "2026-06-01T00:00:00Z"
        with self.assertRaisesRegex(ValidationError, "stale"):
            HybridAnalyzeRequest(candidates=rows, max_picks=1)

    def test_probability_calibration_requires_artifact_checksum(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[0]["probability_provenance"]["calibration_artifact_sha256"] = "not-a-sha"
        with self.assertRaises(ValidationError):
            HybridAnalyzeRequest(candidates=rows, max_picks=1)

    def test_probability_calibration_requires_at_least_100_samples(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[0]["probability_provenance"]["calibration_sample_size"] = 99
        with self.assertRaises(ValidationError):
            HybridAnalyzeRequest(candidates=rows, max_picks=1)


if __name__ == "__main__":
    unittest.main()
