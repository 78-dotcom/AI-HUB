import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mfq_quantum_lab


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
        self.assertEqual(payload["hardware_qpu"], "disabled")
        self.assertEqual(payload["live_betting"], "disabled")
        self.assertEqual(payload["limits"]["statevector_qubits"], 20)

    def test_self_test_all_checks_pass(self):
        response = self.client.get("/api/quantum/self-test")
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["status"], "passed")
        self.assertTrue(all(item["passed"] for item in payload["checks"]))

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
                {"id": "A", "ev": 0.2},
                {"id": "A", "ev": 0.1},
            ],
        })
        self.assertEqual(duplicate.status_code, 422)

        cardinality = self.client.post("/api/optimize", json={
            "max_picks": 3,
            "candidates": [{"id": "A", "ev": 0.2}],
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
