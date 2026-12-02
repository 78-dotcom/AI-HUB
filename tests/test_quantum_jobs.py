import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select

import accounts
import web_app
from accounts import Base, User
from quantum_jobs import QuantumJob, QuantumWorkerHeartbeat, validate_job_input, QuantumJobInput
from quantum_worker import run_circuit, claim_one, finish_job, write_heartbeat
import quantum_lab as lab


class QuantumJobTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.url = "sqlite:///" + os.path.join(self.temp.name, "jobs.db")
        self.engine = create_engine(self.url)
        Base.metadata.create_all(self.engine)
        with self.engine.begin() as conn:
            from sqlalchemy import insert
            conn.execute(insert(User).values(
                id="user-one", email="one@example.test", password_hash="hash"
            ))
            conn.execute(insert(User).values(
                id="user-two", email="two@example.test", password_hash="hash"
            ))
        accounts._engines.clear()
        self.env = patch.dict(os.environ, {
            "DATABASE_URL": self.url, "HUB_ACCESS_PASSWORD": "preview",
            "HUB_SESSION_SECRET": "test-secret", "RENDER": "",
        }, clear=False)
        self.env.start()
        self.client = TestClient(web_app.app)

    def tearDown(self):
        self.client.close()
        self.env.stop()
        for engine in accounts._engines.values():
            engine.dispose()
        accounts._engines.clear()
        self.engine.dispose()
        self.temp.cleanup()

    def login_account(self, email="one@example.test"):
        return self.client.post("/api/auth/login", json={
            "email": email, "password": "unused"
        })

    def test_submit_and_poll_owned_job(self):
        write_heartbeat("worker-test")
        with patch("quantum_jobs.account_user", return_value={"id": "user-one"}):
            submitted = self.client.post("/api/quantum/jobs", json={
                "qubits": 2,
                "gates": [{"gate": "h", "qubit": 0}, {"gate": "cx", "control": 0, "target": 1}],
                "shots": 64,
                "seed": 7,
            })
            self.assertEqual(submitted.status_code, 202)
            job_id = submitted.json()["job_id"]
            polled = self.client.get(f"/api/quantum/jobs/{job_id}")
            self.assertEqual(polled.status_code, 200)
            self.assertEqual(polled.json()["job"]["status"], "queued")
            listed = self.client.get("/api/quantum/jobs")
            self.assertEqual(len(listed.json()["jobs"]), 1)

    def test_abandoned_job_is_requeued_once(self):
        from quantum_jobs import _db
        old = datetime.now(timezone.utc) - timedelta(minutes=10)
        with _db() as db:
            db.add(QuantumWorkerHeartbeat(worker_id="dead-worker", last_seen=old))
            db.add(QuantumJob(
                id="abandoned-job", user_id="user-one", kind="circuit_simulation",
                payload={"qubits": 1, "gates": [], "shots": 8, "seed": 1},
                status="running", attempts=1, worker_id="dead-worker", started_at=old,
            ))
        claimed = claim_one("replacement-worker")
        self.assertEqual(claimed["id"], "abandoned-job")
        with self.engine.connect() as conn:
            row = conn.execute(select(QuantumJob.status, QuantumJob.attempts).where(
                QuantumJob.id == "abandoned-job"
            )).one()
        self.assertEqual(row.status, "running")
        self.assertEqual(row.attempts, 2)

    def test_abandoned_job_at_retry_limit_is_failed(self):
        from quantum_jobs import _db
        old = datetime.now(timezone.utc) - timedelta(minutes=10)
        with _db() as db:
            db.add(QuantumWorkerHeartbeat(worker_id="dead-worker", last_seen=old))
            db.add(QuantumJob(
                id="twice-abandoned", user_id="user-one", kind="circuit_simulation",
                payload={"qubits": 1, "gates": [], "shots": 8, "seed": 1},
                status="running", attempts=2, worker_id="dead-worker", started_at=old,
            ))
        self.assertIsNone(claim_one("replacement-worker"))
        with self.engine.connect() as conn:
            row = conn.execute(select(QuantumJob.status).where(
                QuantumJob.id == "twice-abandoned"
            )).scalar_one()
        self.assertEqual(row, "failed")

    def test_worker_heartbeat_and_status_endpoint(self):
        write_heartbeat("worker-health-test")
        from quantum_jobs import quantum_worker_status
        from fastapi import Request
        request = Request({"type": "http", "method": "GET", "path": "/", "headers": [], "query_string": b"", "server": ("test", 80), "client": ("test", 1), "scheme": "http"})
        with patch("quantum_jobs.account_user", return_value={"id": "user-one"}):
            import asyncio
            status = asyncio.run(quantum_worker_status(request))
        self.assertTrue(status["worker_online"])
        self.assertEqual(status["queued_jobs"], 0)

    def test_submit_enforces_per_user_active_job_limit(self):
        from quantum_jobs import _db
        with _db() as db:
            for index in range(3):
                db.add(QuantumJob(
                    id=f"active-{index}", user_id="user-one", kind="circuit_simulation",
                    payload={"qubits": 1, "gates": [], "shots": 8, "seed": 1},
                    status="queued", attempts=0,
                ))
        write_heartbeat("worker-test")
        with patch("quantum_jobs.account_user", return_value={"id": "user-one"}):
            response = self.client.post("/api/quantum/jobs", json={"qubits": 1})
        self.assertEqual(response.status_code, 429)

    def test_submit_refuses_when_worker_is_offline(self):
        with patch("quantum_jobs.account_user", return_value={"id": "user-one"}):
            response = self.client.post("/api/quantum/jobs", json={"qubits": 1})
        self.assertEqual(response.status_code, 503)
        self.assertIn("worker is offline", response.json()["detail"])

    def test_submit_requires_individual_account(self):
        response = self.client.post("/api/quantum/jobs", json={"qubits": 2})
        self.assertEqual(response.status_code, 401)

    def test_job_validation_rejects_bad_gate_and_out_of_range_qubit(self):
        with self.assertRaises(Exception):
            validate_job_input(QuantumJobInput(
                qubits=2, gates=[{"gate": "eval", "qubit": 0}]
            ))
        with self.assertRaises(Exception):
            validate_job_input(QuantumJobInput(
                qubits=2, gates=[{"gate": "h", "qubit": 2}]
            ))

    def test_queue_claim_and_complete(self):
        from quantum_jobs import _db
        with _db() as db:
            db.add(QuantumJob(
                id="job-one", user_id="user-one", kind="circuit_simulation",
                payload={"qubits": 1, "gates": [], "shots": 8, "seed": 1},
                status="queued", attempts=0,
            ))
        claimed = claim_one("worker-test")
        self.assertEqual(claimed["id"], "job-one")
        finish_job("job-one", result={"counts": {"0": 8}})
        with self.engine.connect() as conn:
            row = conn.execute(select(QuantumJob.status, QuantumJob.result).where(QuantumJob.id == "job-one")).one()
        self.assertEqual(row.status, "succeeded")
        self.assertEqual(row.result, {"counts": {"0": 8}})

    @unittest.skipIf(lab.NumpyQuantumCircuit is None, "NumPy extra is installed only in the worker image")
    def test_worker_simulates_bell_pair(self):
        result = run_circuit({
            "qubits": 2,
            "gates": [{"gate": "h", "qubit": 0}, {"gate": "cx", "control": 0, "target": 1}],
            "shots": 500, "seed": 42,
        })
        self.assertEqual(result["backend"], "numpy-statevector-classical-simulation")
        self.assertEqual(set(result["counts"]), {"00", "11"})
        self.assertEqual(sum(result["counts"].values()), 500)

    def test_owner_scoping_hides_other_users_jobs(self):
        from quantum_jobs import _db
        with _db() as db:
            db.add(QuantumJob(
                id="private-job", user_id="user-two", kind="circuit_simulation",
                payload={"qubits": 1, "gates": [], "shots": 8, "seed": 1},
                status="queued", attempts=0,
            ))
        # Directly test the route's account guard by patching the authenticated user.
        from fastapi import Request
        from quantum_jobs import get_quantum_job
        request = Request({"type": "http", "method": "GET", "path": "/", "headers": [], "query_string": b"", "server": ("test", 80), "client": ("test", 1), "scheme": "http"})
        with patch("quantum_jobs.account_user", return_value={"id": "user-one"}):
            with self.assertRaises(Exception) as raised:
                import asyncio
                asyncio.run(get_quantum_job("private-job", request))
        self.assertEqual(getattr(raised.exception, "status_code", None), 404)


if __name__ == "__main__":
    unittest.main()
