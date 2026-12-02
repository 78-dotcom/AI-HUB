"""Production-facing MFQ sports decision coordinator.

This endpoint composes the existing calibrated-probability input contract,
six-factor evidence gate, upset scenario diagnostics and hybrid portfolio
optimizer. It deliberately does not invent probabilities or fetch live odds.
"""
from __future__ import annotations

from threading import BoundedSemaphore
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import Field

from hybrid_engine import HybridAnalyzeRequest, analyze_hybrid

SPORTS = ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS")


class SportsIntelligenceRequest(HybridAnalyzeRequest):
    """Strict public selector: one main pick and at most two backups."""

    max_picks: int = Field(default=3, ge=1, le=3)


def build_recommendations(result: dict[str, Any]) -> dict[str, Any]:
    """Format the optimizer's selected portfolio without changing its math."""
    if result.get("status") != "ANALYZED":
        return {
            "primary": None,
            "backups": [],
            "no_bet": True,
            "reason": result.get("reason", "No candidate passed all decision gates."),
        }

    portfolio = list(result.get("portfolio") or [])
    portfolio.sort(
        key=lambda row: (
            int(row.get("solver_votes", 0)),
            float(row.get("conservative_ev", -1.0)),
            -float(row.get("upset_risk_100", 100.0)),
        ),
        reverse=True,
    )
    return {
        "primary": portfolio[0] if portfolio else None,
        "backups": portfolio[1:3],
        "no_bet": not bool(portfolio),
        "selection_policy": "one primary pick plus at most two backups",
    }


def create_sports_intelligence_router(slot: BoundedSemaphore) -> APIRouter:
    router = APIRouter()

    @router.post("/api/sports-intelligence/analyze")
    def sports_intelligence_analyze(
        request: SportsIntelligenceRequest,
    ) -> dict[str, Any]:
        if not slot.acquire(blocking=False):
            raise HTTPException(
                status_code=429,
                detail="MFQ compute coordinator is busy; retry shortly",
            )
        try:
            result = analyze_hybrid(request)
            result["recommendations"] = build_recommendations(result)
            result["system"] = "MFQ Sports Intelligence"
            result["sports_scope"] = list(SPORTS)
            result["live_data_ingestion"] = False
            result["live_betting"] = False
            result["guardrails"] = {
                "probabilities_are_operator_supplied": True,
                "quantum_changes_probabilities": False,
                "maximum_recommendations": 3,
                "no_bet_is_valid": True,
            }
            return result
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        finally:
            slot.release()

    return router
