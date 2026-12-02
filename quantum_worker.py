"""PostgreSQL-backed MFQ Quantum Lab worker.

Run as a separate process/service:
    python quantum_worker.py
The worker handles SIGTERM gracefully and finishes its current job.
"""
from __future__ import annotations

import os
import signal
import sys
import time
import socket
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from accounts import _db  # noqa: E402
from quantum_jobs import QuantumJob, QuantumWorkerHeartbeat  # noqa: E402
from quantum_lab import create_circuit  # noqa: E402

_STOP = False


def _handle_stop(signum, frame):
    global _STOP
    _STOP = True


def run_circuit(payload: dict[str, Any]) -> dict[str, Any]:
    qubits = int(payload["qubits"])
    gates = payload.get("gates", [])
    shots = int(payload.get("shots", 1024))
    seed = payload.get("seed")
    circuit = create_circuit(
        qubits, backend="numpy", memory_budget_mb=256, max_qubits=20
    )
    for item in gates:
        gate = item["gate"]
        if gate in {"x", "y", "z", "h", "s", "t"}:
            getattr(circuit, gate)(int(item["qubit"]))
        elif gate in {"rx", "ry", "rz"}:
            getattr(circuit, gate)(int(item["qubit"]), float(item["theta"]))
        elif gate in {"cx", "cz", "swap"}:
            getattr(circuit, gate)(int(item["control"]), int(item["target"]))
        else:
            raise ValueError(f"Unsupported gate: {gate}")
    measured = circuit.measure(shots=shots, seed=seed)
    return {
        "backend": "numpy-statevector-classical-simulation",
        "qubits": qubits,
        "gate_count": len(gates),
        "shots": shots,
        "counts": measured.counts,
        "sample_probabilities": measured.probabilities,
        "estimated_peak_memory_mb": circuit.estimated_peak_memory_mb,
    }


def write_heartbeat(worker_id: str) -> None:
    now = datetime.now(timezone.utc)
    with _db() as db:
        row = db.get(QuantumWorkerHeartbeat, worker_id)
        if row is None:
            db.add(QuantumWorkerHeartbeat(worker_id=worker_id, last_seen=now))
        else:
            row.last_seen = now


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def recover_abandoned_jobs(db) -> int:
    """Requeue work whose worker heartbeat has been absent for three minutes."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=3)
    recovered = 0
    running = db.execute(
        select(QuantumJob).where(QuantumJob.status == "running")
    ).scalars().all()
    for job in running:
        if not job.started_at or _utc(job.started_at) >= cutoff:
            continue
        heartbeat = db.get(QuantumWorkerHeartbeat, job.worker_id) if job.worker_id else None
        if heartbeat and _utc(heartbeat.last_seen) >= cutoff:
            continue
        if (job.attempts or 0) < 2:
            job.status = "queued"
            job.worker_id = None
            job.started_at = None
            job.error = None
        else:
            job.status = "failed"
            job.error = "Worker disappeared during execution; retry limit reached."
            job.finished_at = now
        job.updated_at = now
        recovered += 1
    return recovered


def claim_one(worker_id: str) -> dict[str, Any] | None:
    with _db() as db:
        recover_abandoned_jobs(db)
        row = db.execute(
            select(QuantumJob).where(QuantumJob.status == "queued")
            .order_by(QuantumJob.created_at.asc())
            .with_for_update(skip_locked=True)
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        row.status = "running"
        row.attempts = (row.attempts or 0) + 1
        row.worker_id = worker_id
        row.started_at = datetime.now(timezone.utc)
        row.updated_at = datetime.now(timezone.utc)
        return {"id": row.id, "payload": row.payload}


def finish_job(job_id: str, *, result: dict[str, Any] | None = None, error: str | None = None) -> None:
    now = datetime.now(timezone.utc)
    with _db() as db:
        row = db.get(QuantumJob, job_id)
        if row is None or row.status != "running":
            return
        row.status = "failed" if error else "succeeded"
        row.result = result
        row.error = error[:500] if error else None
        row.finished_at = now
        row.updated_at = now


def process_one(worker_id: str) -> bool:
    job = claim_one(worker_id)
    if job is None:
        return False
    try:
        result = run_circuit(job["payload"])
        finish_job(job["id"], result=result)
    except Exception as exc:
        # Keep user-visible errors short; detailed exceptions stay in worker logs.
        print(f"Quantum job {job['id']} failed: {type(exc).__name__}: {exc}", flush=True)
        finish_job(job["id"], error=f"{type(exc).__name__}: {exc}")
    return True


def main() -> None:
    if not os.getenv("DATABASE_URL", "").strip():
        raise SystemExit("DATABASE_URL is required for the Quantum Lab worker.")
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)
    worker_id = f"{socket.gethostname()}-{os.getpid()}"
    poll_seconds = max(0.25, min(float(os.getenv("QUANTUM_WORKER_POLL_SECONDS", "2")), 30.0))
    heartbeat_stop = threading.Event()
    write_heartbeat(worker_id)

    def heartbeat_loop():
        while not heartbeat_stop.wait(30):
            try:
                write_heartbeat(worker_id)
            except Exception as exc:
                print(f"Quantum worker heartbeat failed: {type(exc).__name__}: {exc}", flush=True)

    heartbeat_thread = threading.Thread(target=heartbeat_loop, name="quantum-heartbeat", daemon=True)
    heartbeat_thread.start()
    print(f"MFQ Quantum Lab worker started: {worker_id}", flush=True)
    try:
        while not _STOP:
            processed = process_one(worker_id)
            if not processed:
                time.sleep(poll_seconds)
    finally:
        heartbeat_stop.set()
        heartbeat_thread.join(timeout=5)
        print("MFQ Quantum Lab worker stopped cleanly.", flush=True)


if __name__ == "__main__":
    main()
