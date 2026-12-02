"""FastAPI routes for the remote, append-only Supabase prediction archive."""
from __future__ import annotations

from typing import Any
import hmac
import os

from fastapi import APIRouter, HTTPException, Request

from supabase_archive_client import ArchiveClientError, archive_call, archive_configured


def authorize_archive_write(request: Request) -> None:
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "").strip()
    supplied = request.headers.get("x-mfq-archive-key", "")
    if not expected or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Archive write authentication required")


def create_archive_router() -> APIRouter:
    router = APIRouter(tags=["prediction-archive"])

    def invoke(action: str, payload: dict[str, Any] | None = None):
        try:
            return archive_call(action, payload)
        except ArchiveClientError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    @router.get("/api/archive/status")
    def archive_status():
        if not archive_configured():
            return {
                "configured": False,
                "connected": False,
                "storage": "Supabase PostgreSQL",
                "archive": "mfq",
            }
        result = invoke("health")
        result["configured"] = True
        result["connected"] = bool(result.get("ok"))
        return result

    @router.post("/api/archive/predictions")
    def archive_prediction(payload: dict[str, Any], request: Request):
        authorize_archive_write(request)
        return invoke("prediction", payload)

    @router.post("/api/archive/odds")
    def archive_odds(payload: dict[str, Any], request: Request):
        authorize_archive_write(request)
        return invoke("odds", payload)

    @router.post("/api/archive/settlements")
    def archive_settlement(payload: dict[str, Any], request: Request):
        authorize_archive_write(request)
        return invoke("settlement", payload)

    return router
