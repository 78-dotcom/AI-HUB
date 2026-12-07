import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mfq_quantum_lab
from supabase_archive_client import ArchiveClientError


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


class BusySlot:
    def acquire(self, blocking=False):
        return False

    def release(self):
        raise AssertionError("release must not be called when acquire fails")


class QuantumLabAPITests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(mfq_quantum_lab.app)

    def tearDown(self):
        self.client.close()

    def test_health_and_status_are_explicit_about_simulation(self):
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        status = self.client.get("/api/status")
        self.assertEqual(status.status_code, 200)
        payload = status.json()
        self.assertEqual(payload["supported_sports"], ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"])
        self.assertEqual(payload["hybrid_supported_sports"], payload["supported_sports"])
        self.assertEqual(payload["probability_supported_sports"], ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS"])
        self.assertEqual(payload["hardware_qpu"], "disabled")
        self.assertEqual(payload["live_betting"], "disabled")
        self.assertEqual(payload["limits"]["statevector_qubits"], 20)
        self.assertEqual(payload["limits"]["benchmark_qubits"], [4, 6, 8, 10, 12, 14, 16, 18, 20])
        self.assertEqual(payload["limits"]["dual_backend_qubits"], 18)
        self.assertEqual(payload["limits"]["sparse_validation_qubits"], 20)

    def test_self_test_all_checks_pass(self):
        response = self.client.get("/api/quantum/self-test")
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["status"], "passed")
        self.assertTrue(all(item["passed"] for item in payload["checks"]))
        check_names = {item["name"] for item in payload["checks"]}
        self.assertIn("dual_backend_bell_cross_validation", check_names)

    def test_dual_backend_endpoint_cross_validates_bell_pair(self):
        response = self.client.post("/api/quantum/dual-backend", json={
            "qubits": 2,
            "gates": [
                {"gate": "H", "target": 0},
                {"gate": "CNOT", "control": 0, "target": 1},
            ],
            "shots": 128,
            "seed": 7,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["status"], "MATCH")
        self.assertEqual(payload["comparison"]["states_compared"], 4)
        self.assertLessEqual(
            payload["comparison"]["max_probability_absolute_delta"], 1e-9
        )
        self.assertFalse(payload["hardware_qpu"])


    def test_benchmark_suite_endpoint_runs_bounded_sweep(self):
        response = self.client.get("/api/quantum/benchmark-suite?repeats=1")
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["cases"], 22)
        self.assertEqual(payload["deferred_cases"], [
            {"qubits": 16, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
            {"qubits": 18, "algorithm": "qft", "reason": "exceeds current CPU work budget"},
            {"qubits": 18, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
            {"qubits": 20, "algorithm": "qft", "reason": "exceeds current CPU work budget"},
            {"qubits": 20, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
        ])
        self.assertTrue(payload["all_passed"])
        self.assertEqual({row["qubits"] for row in payload["results"]}, {4, 6, 8, 10, 12, 14, 16, 18, 20})
        for row in payload["results"]:
            if row["qubits"] == 20:
                self.assertEqual(row["states_compared"], 2)
                self.assertFalse(row["complete_distribution_compared"])
                self.assertEqual(row["repeats"], 1)
            else:
                self.assertEqual(row["states_compared"], 1 << row["qubits"])
                self.assertTrue(row["complete_distribution_compared"])
        self.assertEqual(payload["total_executions"], 22)
        self.assertTrue(all(row["cross_validation_passed"] for row in payload["results"]))
        self.assertTrue(all(row["algorithm_validation_passed"] for row in payload["results"]))

    def test_benchmark_api_algorithms_at_4_6_8_10_12_14_qubits(self):
        for qubits in (4, 6, 8, 10, 12, 14):
            for algorithm in ("ghz", "qft", "grover"):
                response = self.client.post("/api/quantum/benchmark", json={
                    "algorithm": algorithm, "qubits": qubits, "target": 0,
                    "shots": 32, "seed": 19,
                })
                self.assertEqual(response.status_code, 200, f"{algorithm}/{qubits}: {response.text}")
                payload = response.json()
                self.assertEqual(payload["cross_validation"]["status"], "MATCH")
                self.assertEqual(payload["cross_validation"]["comparison"]["states_compared"], 1 << qubits)
                self.assertTrue(payload["validation"]["passed"], f"{algorithm}/{qubits}: {payload['validation']}")

    def test_18_qubit_benchmark_allows_ghz_only(self):
        response = self.client.post("/api/quantum/benchmark", json={
            "algorithm": "ghz", "qubits": 18, "target": 0,
            "shots": 16, "seed": 19,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["cross_validation"]["status"], "MATCH")
        self.assertEqual(payload["cross_validation"]["comparison"]["states_compared"], 262144)
        self.assertTrue(payload["validation"]["passed"])
        for algorithm in ("qft", "grover"):
            deferred = self.client.post("/api/quantum/benchmark", json={
                "algorithm": algorithm, "qubits": 18, "target": 0,
                "shots": 16, "seed": 19,
            })
            self.assertEqual(deferred.status_code, 422, f"{algorithm}: {deferred.text}")

    def test_20_qubit_benchmark_uses_bounded_sparse_ghz_validation(self):
        response = self.client.post("/api/quantum/benchmark", json={
            "algorithm": "ghz", "qubits": 20, "target": 0,
            "shots": 8, "seed": 19,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["cross_validation"]["status"], "MATCH")
        self.assertFalse(payload["cross_validation"]["comparison"]["complete_distribution"])
        self.assertEqual(payload["cross_validation"]["comparison"]["states_compared"], 2)
        self.assertTrue(payload["validation"]["passed"])
        for algorithm in ("qft", "grover"):
            deferred = self.client.post("/api/quantum/benchmark", json={
                "algorithm": algorithm, "qubits": 20, "target": 0,
                "shots": 8, "seed": 19,
            })
            self.assertEqual(deferred.status_code, 422, f"{algorithm}: {deferred.text}")

    def test_simulate_bell_pair_through_api(self):
        response = self.client.post("/api/quantum/simulate", json={
            "qubits": 2,
            "gates": [
                {"gate": "H", "target": 0},
                {"gate": "CNOT", "control": 0, "target": 1},
            ],
            "shots": 128,
            "seed": 7,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(set(payload["counts"]), {"00", "11"})
        self.assertFalse(payload["hardware_qpu"])

    def test_simulate_rejects_unknown_gate(self):
        response = self.client.post("/api/quantum/simulate", json={
            "qubits": 1, "gates": [{"gate": "NOT_A_GATE", "target": 0}],
        })
        self.assertEqual(response.status_code, 422)

    def test_optimize_compares_annealing_to_exact(self):
        response = self.client.post("/api/optimize", json={
            "max_picks": 1,
            "candidates": [
                {"id": "A", "ev": 0.20, "variance": 0.01},
                {"id": "B", "ev": 0.10, "variance": 0.02},
                {"id": "C", "ev": 0.05, "variance": 0.01},
            ],
            "reads": 4,
            "sweeps": 20,
            "seed": 9,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["exact"]["selected"], ["A"])
        self.assertEqual(len(payload["classical_simulated_annealing"]["selected"]), 1)
        self.assertEqual(len(payload["classical_simulated_annealing"]["selected"]), 1)

    def test_optimize_rejects_duplicate_ids_and_invalid_cardinality(self):
        duplicate = self.client.post("/api/optimize", json={
            "max_picks": 1,
            "candidates": [
                {"id": "A", "ev": 0.2, "variance": 0.01},
                {"id": "A", "ev": 0.1, "variance": 0.01},
            ],
        })
        self.assertEqual(duplicate.status_code, 422)

        cardinality = self.client.post("/api/optimize", json={
            "max_picks": 3,
            "candidates": [{"id": "A", "ev": 0.2, "variance": 0.01}],
        })
        self.assertEqual(cardinality.status_code, 422)

    def test_local_qaoa_endpoint_is_explicitly_classical(self):
        response = self.client.post("/api/quantum/qaoa", json={
            "max_picks": 1,
            "candidates": [
                {"id": "A", "ev": 0.20, "variance": 0.01},
                {"id": "B", "ev": 0.10, "variance": 0.01},
            ],
            "grid_size": 4,
            "shots": 128,
            "seed": 7,
        })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["mode"], "research-paper-only")
        self.assertFalse(payload["local_qaoa_statevector"]["hardware_qpu"])
        self.assertEqual(payload["exact_classical"]["selected"], ["A"])

    def test_classical_scoring_endpoint_returns_weighted_score_not_probability(self):
        response = self.client.post("/api/classical/score", json={"candidates": [{
            "id": "score-1",
            "sport": "NHL",
            "event_id": "game-1",
            "event_start_utc": "2026-12-03T19:00:00Z",
            "captured_at_utc": "2026-12-02T17:00:00Z",
            "factors": {
                "statistics_form": 8, "lineups_injuries": 8,
                "tactics_opponent": 8, "motivation_psychology": 8,
                "fatigue_schedule": 8, "odds_movement": 8,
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
        }]})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()["candidates"][0]
        self.assertEqual(result["classical_score_100"], 80.0)
        self.assertIsNone(result["probability"])
        self.assertTrue(result["evidence_complete"])

    def test_hybrid_endpoint_requires_classical_evidence_and_positive_ev(self):
        candidate = {
            "id": "hybrid-1", "sport": "NHL", "event_id": "game-1",
            "event_start_utc": "2026-12-03T19:00:00Z",
            "captured_at_utc": "2026-12-02T17:00:00Z",
            "market": "moneyline", "selection": "home", "odds": 2.0,
            "classical_probability": 0.60, "probability_uncertainty": 0.02,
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
            "variance": 0.01,
            "factors": {
                "statistics_form": 8, "lineups_injuries": 8,
                "tactics_opponent": 8, "motivation_psychology": 8,
                "fatigue_schedule": 8, "odds_movement": 8,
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
        }
        with patch.dict("os.environ", {
            "MFQ_APPROVED_CALIBRATION_ARTIFACTS": "a" * 64,
            "MFQ_ENABLE_HYBRID_PORTFOLIO": "true",
        }), patch("hybrid_engine.validate_registered_evidence"):
            response = self.client.post("/api/hybrid/analyze", json={
                "candidates": [candidate], "max_picks": 1,
                "reads": 4, "sweeps": 20, "qaoa_grid_size": 4,
                "qaoa_shots": 128, "seed": 17,
            })
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["status"], "ANALYZED")
        self.assertEqual(len(payload["portfolio"]), 1)
        self.assertEqual(payload["portfolio"][0]["classical_score_100"], 80.0)
        self.assertFalse(payload["hardware_qpu"])

        with patch("hybrid_engine.validate_registered_evidence", side_effect=ArchiveClientError("registry unavailable", 503)):
            blocked = self.client.post("/api/hybrid/analyze", json={
                "candidates": [candidate], "max_picks": 1,
                "reads": 4, "sweeps": 20, "qaoa_grid_size": 4,
                "qaoa_shots": 128, "seed": 17,
            })
        self.assertEqual(blocked.status_code, 503)

        candidate["evidence_refs"].pop("lineups_injuries")
        with patch("hybrid_engine.validate_registered_evidence"):
            incomplete = self.client.post("/api/hybrid/analyze", json={
                "candidates": [candidate], "max_picks": 1,
                "reads": 4, "sweeps": 20, "qaoa_grid_size": 4,
                "qaoa_shots": 128, "seed": 17,
            })
        self.assertEqual(incomplete.status_code, 200, incomplete.text)
        self.assertEqual(incomplete.json()["status"], "NO_BET")

    def test_classical_probability_endpoint_supports_five_implemented_models(self):
        base = {
            "event_id": "probability-test",
            "event_start_utc": "2026-12-03T19:00:00Z",
            "captured_at_utc": "2026-12-02T17:00:00Z",
            "iterations": 1000,
            "seed": 12,
        }
        cases = [
            ("NHL", {"home_rate": 3.1, "away_rate": 2.7}),
            ("KHL", {"home_rate": 2.8, "away_rate": 2.2}),
            ("FOOTBALL", {"home_rate": 1.6, "away_rate": 1.1}),
            ("NBA", {"home_mean": 112, "away_mean": 108}),
            ("TENNIS", {"player1_serve_point_win": 0.65, "player2_serve_point_win": 0.62}),
        ]
        for sport, parameters in cases:
            response = self.client.post("/api/classical/probability", json={
                **base, "sport": sport, **parameters,
            })
            self.assertEqual(response.status_code, 200, f"{sport}: {response.text}")
            payload = response.json()
            self.assertEqual(payload["sport"], sport)
            self.assertIn("probabilities", payload)
            self.assertAlmostEqual(sum(payload["probabilities"].values()), 1.0, delta=0.02)

    def test_classical_probability_fails_closed_for_unimplemented_directions(self):
        base = {
            "event_id": "unimplemented-probability-test",
            "event_start_utc": "2026-12-03T19:00:00Z",
            "captured_at_utc": "2026-12-02T17:00:00Z",
            "iterations": 1000,
            "seed": 12,
        }
        for sport in ("AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"):
            response = self.client.post("/api/classical/probability", json={
                **base, "sport": sport, "home_rate": 2.5, "away_rate": 2.2,
            })
            self.assertEqual(response.status_code, 422, f"{sport}: {response.text}")

    def test_classical_probability_rejects_post_start_snapshot(self):
        response = self.client.post("/api/classical/probability", json={
            "sport": "NHL", "event_id": "late",
            "event_start_utc": "2026-12-03T19:00:00Z",
            "captured_at_utc": "2026-12-03T19:00:00Z",
            "home_rate": 3.0, "away_rate": 2.5,
            "iterations": 1000,
        })
        self.assertEqual(response.status_code, 422)

    def test_busy_engine_returns_429(self):
        with patch.object(mfq_quantum_lab, "QUANTUM_SLOT", BusySlot()):
            response = self.client.post("/api/quantum/simulate", json={
                "qubits": 1, "gates": [], "shots": 8,
            })
        self.assertEqual(response.status_code, 429)

    def test_evaluate_rejects_snapshot_at_event_start(self):
        response = self.client.post("/api/evaluate", json={"rows": [{
            "event_id": "event-1",
            "event_time": "2026-12-03T19:00:00Z",
            "captured_at": "2026-12-03T19:00:00Z",
            "sport": "NHL",
            "market": "moneyline",
            "selection": "home",
            "bookmaker": "test",
            "odds": 1.8,
            "probability": 0.6,
        }]})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
