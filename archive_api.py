"""Authenticated write API for the MFQ PostgreSQL prediction archive.

The database URL and bearer key are server-only secrets. The router is inert
until both MFQ_ARCHIVE_DATABASE_URL and MFQ_ARCHIVE_API_KEY are configured.
"""
from __future__ import annotations

import hmac
import math
import os
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.types.json import Jsonb
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator


def _require_api_key(authorization: str | None = Header(default=None)) -> None:
    expected = os.getenv("MFQ_ARCHIVE_API_KEY", "")
    if len(expected) < 32:
        raise HTTPException(status_code=503, detail="Archive API authentication is not configured")
    supplied = authorization or ""
    if not supplied.startswith("Bearer ") or not hmac.compare_digest(
        supplied[7:], expected
    ):
        raise HTTPException(status_code=401, detail="Invalid archive API credentials")


def _connect():
    dsn = os.getenv("MFQ_ARCHIVE_DATABASE_URL", "").strip()
    if not dsn:
        raise HTTPException(status_code=503, detail="Archive database is not configured")
    # Supabase requires TLS. The application connects through the shared
    # session pooler, which is IPv4-compatible for Render.
    return psycopg.connect(make_conninfo(dsn, sslmode="require", connect_timeout=5))


def _database_error(exc: psycopg.Error) -> HTTPException:
    if exc.sqlstate == "23505":
        return HTTPException(status_code=409, detail="Duplicate archive record")
    if exc.sqlstate in {"P0001", "23503", "23514", "22023"}:
        return HTTPException(status_code=422, detail="Archive validation rejected the record")
    return HTTPException(status_code=503, detail="Archive database operation failed")


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return value


class PredictionPayload(BaseModel):
    prediction_id: UUID = Field(default_factory=uuid4)
    event_id: str = Field(min_length=1, max_length=200)
    sport: str = Field(min_length=2, max_length=20)
    market: str = Field(min_length=1, max_length=100)
    kickoff_utc: datetime
    prediction_time_utc: datetime
    probabilities: dict[str, float] = Field(min_length=2)
    model_name: str = Field(min_length=1, max_length=100)
    model_version: str = Field(min_length=1, max_length=50)
    data_sources: list[dict[str, Any]] = Field(min_length=1)
    feature_snapshot_sha256: str | None = Field(default=None, max_length=64)
    notes: str = Field(default="", max_length=2000)

    @field_validator("kickoff_utc", "prediction_time_utc")
    @classmethod
    def validate_timestamps(cls, value: datetime) -> datetime:
        return _aware(value)

    @field_validator("sport")
    @classmethod
    def uppercase_sport(cls, value: str) -> str:
        return value.upper()

    @field_validator("probabilities", mode="before")
    @classmethod
    def reject_boolean_probabilities(cls, value):
        if isinstance(value, dict) and any(isinstance(item, bool) for item in value.values()):
            raise ValueError("Probabilities must be numeric, not boolean")
        return value

    @field_validator("probabilities")
    @classmethod
    def validate_distribution(cls, value: dict[str, float]) -> dict[str, float]:
        if len(value) < 2 or any(
            not key.strip() or isinstance(prob, bool) or not math.isfinite(prob)
            or prob < 0 or prob > 1 for key, prob in value.items()
        ):
            raise ValueError("Invalid probability distribution")
        if not math.isclose(sum(value.values()), 1.0, rel_tol=0, abs_tol=1e-6):
            raise ValueError("Probabilities must sum to 1 within 1e-6")
        return value

    @field_validator("data_sources")
    @classmethod
    def validate_sources(cls, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not value:
            raise ValueError("At least one data source is required")
        for source in value:
            if not isinstance(source, dict) or not source.get("name"):
                raise ValueError("Each source requires a name")
            if source.get("rights_verified") is not True:
                raise ValueError("Each source requires rights_verified=true")
            captured = source.get("captured_at_utc")
            if not isinstance(captured, str) or not captured:
                raise ValueError("Each source requires captured_at_utc")
            try:
                parsed = datetime.fromisoformat(captured.replace("Z", "+00:00"))
                _aware(parsed)
            except (TypeError, ValueError) as exc:
                raise ValueError("Invalid source captured_at_utc") from exc
        return value

    @model_validator(mode="after")
    def prediction_before_kickoff(self):
        if self.prediction_time_utc >= self.kickoff_utc:
            raise ValueError("Prediction must be created before kickoff")
        return self


class OddsPayload(BaseModel):
    odds_snapshot_id: UUID = Field(default_factory=uuid4)
    prediction_id: UUID
    bookmaker: str = Field(min_length=1, max_length=100)
    captured_at_utc: datetime
    odds: dict[str, float] = Field(min_length=2)
    source_name: str = Field(min_length=1, max_length=200)
    source_url: str = Field(default="", max_length=1000)

    @field_validator("captured_at_utc")
    @classmethod
    def validate_timestamp(cls, value: datetime) -> datetime:
        return _aware(value)

    @field_validator("odds", mode="before")
    @classmethod
    def reject_boolean_odds(cls, value):
        if isinstance(value, dict) and any(isinstance(item, bool) for item in value.values()):
            raise ValueError("Decimal odds must be numeric, not boolean")
        return value

    @field_validator("odds")
    @classmethod
    def validate_prices(cls, value: dict[str, float]) -> dict[str, float]:
        if len(value) < 2 or any(
            not key.strip() or isinstance(price, bool) or not math.isfinite(price)
            or price <= 1 for key, price in value.items()
        ):
            raise ValueError("Decimal odds must be finite and greater than 1")
        return value


class SettlementPayload(BaseModel):
    prediction_id: UUID
    actual: str = Field(min_length=1, max_length=100)
    settlement_rule: str = Field(min_length=1, max_length=500)
    settled_at_utc: datetime
    source_name: str = Field(min_length=1, max_length=200)
    source_url: str = Field(default="", max_length=1000)
    notes: str = Field(default="", max_length=2000)

    @field_validator("settled_at_utc")
    @classmethod
    def validate_timestamp(cls, value: datetime) -> datetime:
        return _aware(value)


def create_archive_router() -> APIRouter:
    router = APIRouter(prefix="/api/archive", tags=["prediction-archive"])

    @router.get("/status")
    def archive_status(_: None = Depends(_require_api_key)) -> dict[str, Any]:
        try:
            with _connect() as conn, conn.cursor() as cur:
                cur.execute(
                    "select "
                    "(select count(*) from mfq.predictions), "
                    "(select count(*) from mfq.odds_snapshots), "
                    "(select count(*) from mfq.settlements)"
                )
                counts = cur.fetchone()
            return {
                "status": "ready",
                "storage": "supabase-postgresql",
                "counts": {
                    "predictions": counts[0],
                    "odds_snapshots": counts[1],
                    "settlements": counts[2],
                },
            }
        except HTTPException:
            raise
        except psycopg.Error as exc:
            raise _database_error(exc) from exc

    @router.post("/predictions", status_code=201)
    def add_prediction(payload: PredictionPayload, _: None = Depends(_require_api_key)):
        try:
            with _connect() as conn, conn.cursor() as cur:
                cur.execute(
                    """insert into mfq.predictions
                    (prediction_id,event_id,sport,market,kickoff_utc,prediction_time_utc,
                     probabilities,model_name,model_version,data_sources,
                     feature_snapshot_sha256,notes)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    returning prediction_id""",
                    (
                        payload.prediction_id, payload.event_id, payload.sport,
                        payload.market, payload.kickoff_utc, payload.prediction_time_utc,
                        Jsonb(payload.probabilities), payload.model_name, payload.model_version,
                        Jsonb(payload.data_sources), payload.feature_snapshot_sha256, payload.notes,
                    ),
                )
                prediction_id = cur.fetchone()[0]
            return {"status": "archived", "prediction_id": str(prediction_id)}
        except HTTPException:
            raise
        except psycopg.Error as exc:
            raise _database_error(exc) from exc

    @router.post("/odds", status_code=201)
    def add_odds(payload: OddsPayload, _: None = Depends(_require_api_key)):
        try:
            with _connect() as conn, conn.cursor() as cur:
                cur.execute(
                    """insert into mfq.odds_snapshots
                    (odds_snapshot_id,prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url)
                    values (%s,%s,%s,%s,%s,%s,%s) returning odds_snapshot_id""",
                    (
                        payload.odds_snapshot_id, payload.prediction_id, payload.bookmaker,
                        payload.captured_at_utc, Jsonb(payload.odds),
                        payload.source_name, payload.source_url,
                    ),
                )
                snapshot_id = cur.fetchone()[0]
            return {"status": "archived", "odds_snapshot_id": str(snapshot_id)}
        except HTTPException:
            raise
        except psycopg.Error as exc:
            raise _database_error(exc) from exc

    @router.post("/settlements", status_code=201)
    def add_settlement(payload: SettlementPayload, _: None = Depends(_require_api_key)):
        try:
            with _connect() as conn, conn.cursor() as cur:
                cur.execute(
                    """insert into mfq.settlements
                    (prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes)
                    values (%s,%s,%s,%s,%s,%s,%s) returning prediction_id""",
                    (
                        payload.prediction_id, payload.actual, payload.settlement_rule,
                        payload.settled_at_utc, payload.source_name, payload.source_url, payload.notes,
                    ),
                )
                prediction_id = cur.fetchone()[0]
            return {"status": "settled", "prediction_id": str(prediction_id)}
        except HTTPException:
            raise
        except psycopg.Error as exc:
            raise _database_error(exc) from exc

    return router
