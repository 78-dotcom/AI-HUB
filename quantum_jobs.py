from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, JSON, Integer, String, Text, func, select
from sqlalchemy.orm import Mapped, mapped_column

from accounts import Base, _db, account_user

router = APIRouter(prefix="/api/quantum", tags=["quantum jobs"])


class QuantumJob(Base):
    __tablename__ = "quantum_jobs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40), default="circuit_simulation")
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    worker_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class QuantumWorkerHeartbeat(Base):
    __tablename__ = "quantum_worker_heartbeats"

    worker_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GateInput(BaseModel):
    gate: str = Field(min_length=1, max_length=8)
    qubit: int | None = Field(default=None, ge=0, le=19)
    control: int | None = Field(default=None, ge=0, le=19)
    target: int | None = Field(default=None, ge=0, le=19)
    theta: float | None = Field(default=None, ge=-6.283185307179586, le=6.283185307179586)


class QuantumJobInput(BaseModel):
    qubits: int = Field(ge=1, le=20)
    gates: list[GateInput] = Field(default_factory=list, max_length=200)
    shots: int = Field(default=1024, ge=1, le=10000)
    seed: int | None = Field(default=None, ge=0, le=4294967295)


_SINGLE_GATES = {"x", "y", "z", "h", "s", "t"}
_ROTATION_GATES = {"rx", "ry", "rz"}
_TWO_GATES = {"cx", "cz", "swap"}


def validate_job_input(body: QuantumJobInput) -> dict[str, Any]:
    gates: list[dict[str, Any]] = []
    for item in body.gates:
        gate = item.gate.lower()
        if gate in _SINGLE_GATES:
            if item.qubit is None or item.qubit >= body.qubits:
                raise HTTPException(status_code=422, detail=f"{gate} requires a valid qubit.")
            gates.append({"gate": gate, "qubit": item.qubit})
        elif gate in _ROTATION_GATES:
            if item.qubit is None or item.qubit >= body.qubits or item.theta is None:
                raise HTTPException(status_code=422, detail=f"{gate} requires a valid qubit and theta.")
            gates.append({"gate": gate, "qubit": item.qubit, "theta": item.theta})
        elif gate in _TWO_GATES:
            if (item.control is None or item.target is None
                    or item.control >= body.qubits or item.target >= body.qubits
                    or item.control == item.target):
                raise HTTPException(status_code=422, detail=f"{gate} requires two distinct valid qubits.")
            gates.append({"gate": gate, "control": item.control, "target": item.target})
        else:
            raise HTTPException(status_code=422, detail=f"Unsupported quantum gate: {gate}.")
    return {"qubits": body.qubits, "gates": gates, "shots": body.shots, "seed": body.seed}


def _require_user(request: Request) -> dict[str, str]:
    user = account_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Sign in with an individual AI HUB account to submit quantum jobs.")
    return user


def _serialize(row: QuantumJob) -> dict[str, Any]:
    return {
        "id": row.id, "kind": row.kind, "status": row.status,
        "result": row.result, "error": row.error,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "started_at": row.started_at.isoformat() if row.started_at else None,
        "finished_at": row.finished_at.isoformat() if row.finished_at else None,
    }


@router.get("/status")
async def quantum_worker_status(request: Request) -> dict[str, Any]:
    _require_user(request)
    with _db() as db:
        queued = db.execute(select(func.count()).select_from(QuantumJob).where(
            QuantumJob.status == "queued"
        )).scalar_one()
        running = db.execute(select(func.count()).select_from(QuantumJob).where(
            QuantumJob.status == "running"
        )).scalar_one()
        last_seen = db.execute(select(func.max(QuantumWorkerHeartbeat.last_seen))).scalar_one()
    online = False
    last_seen_text = None
    if last_seen:
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        online = (datetime.now(timezone.utc) - last_seen).total_seconds() < 300
        last_seen_text = last_seen.isoformat()
    return {
        "database_configured": True,
        "worker_online": online,
        "worker_last_seen": last_seen_text,
        "queued_jobs": int(queued or 0),
        "running_jobs": int(running or 0),
    }


@router.post("/jobs", status_code=status.HTTP_202_ACCEPTED)
async def submit_quantum_job(body: QuantumJobInput, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    payload = validate_job_input(body)
    job_id = secrets.token_hex(16)
    with _db() as db:
        last_seen = db.execute(select(func.max(QuantumWorkerHeartbeat.last_seen))).scalar_one()
        if last_seen:
            if last_seen.tzinfo is None:
                last_seen = last_seen.replace(tzinfo=timezone.utc)
        if not last_seen or (datetime.now(timezone.utc) - last_seen).total_seconds() >= 300:
            raise HTTPException(status_code=503, detail="Quantum Lab worker is offline. No job was queued.")
        active = db.execute(select(func.count()).select_from(QuantumJob).where(
            QuantumJob.user_id == user["id"],
            QuantumJob.status.in_(["queued", "running"]),
        )).scalar_one()
        if active >= 3:
            raise HTTPException(status_code=429, detail="You already have three active Quantum Lab jobs.")
        db.add(QuantumJob(
            id=job_id, user_id=user["id"], kind="circuit_simulation",
            payload=payload, status="queued", attempts=0,
        ))
    return {"job_id": job_id, "status": "queued", "poll_url": f"/api/quantum/jobs/{job_id}"}


@router.get("/jobs")
async def list_quantum_jobs(request: Request) -> dict[str, list[dict[str, Any]]]:
    user = _require_user(request)
    with _db() as db:
        rows = db.execute(
            select(QuantumJob).where(QuantumJob.user_id == user["id"])
            .order_by(QuantumJob.created_at.desc()).limit(20)
        ).scalars().all()
        return {"jobs": [_serialize(row) for row in rows]}


@router.get("/jobs/{job_id}")
async def get_quantum_job(job_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    with _db() as db:
        row = db.execute(select(QuantumJob).where(
            QuantumJob.id == job_id, QuantumJob.user_id == user["id"]
        )).scalar_one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail="Quantum job not found.")
        return {"job": _serialize(row)}
