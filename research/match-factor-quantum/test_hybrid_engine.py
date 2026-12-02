import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from hybrid_engine import HybridAnalyzeRequest, analyze_hybrid


class HybridEngineTests(unittest.TestCase):
    def make_request(self):
        sports = ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS"]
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
                    "statistics_form": "last-10 verified",
                    "lineups_injuries": "official lineup report",
                    "tactics_opponent": "matchup analysis",
                    "motivation_psychology": "verified schedule context",
                    "fatigue_schedule": "rest/travel schedule",
                    "odds_movement": "timestamped odds snapshot",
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

    def test_all_five_sports_flow_through_one_hybrid_portfolio(self):
        result = analyze_hybrid(self.make_request())
        self.assertEqual(result["status"], "ANALYZED")
        self.assertEqual(set(result["coverage"]), {"NHL", "NBA", "KHL", "FOOTBALL", "TENNIS"})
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

    def test_duplicate_candidate_ids_are_rejected(self):
        request = self.make_request()
        rows = [item.model_dump() for item in request.candidates]
        rows[1]["id"] = rows[0]["id"]
        with self.assertRaises(ValueError):
            analyze_hybrid(HybridAnalyzeRequest(candidates=rows, max_picks=2))


if __name__ == "__main__":
    unittest.main()
