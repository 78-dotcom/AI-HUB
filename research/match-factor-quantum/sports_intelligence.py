"""Production-facing MFQ sports decision coordinator.

This endpoint composes the existing calibrated-probability input contract,
six-factor evidence gate, upset scenario diagnostics and hybrid portfolio
optimizer. It deliberately does not invent probabilities or fetch live odds.
"""
from __future__ import annotations

import math
from threading import BoundedSemaphore
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import Field, model_validator

from classical_engine import _valid_evidence_pair
from supabase_archive_client import ArchiveClientError, archive_call, archive_configured
from hybrid_engine import HybridAnalyzeRequest, HybridCandidate, analyze_hybrid

SPORTS = ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB")


class SportsIntelligenceCandidate(HybridCandidate):
    """Candidate plus a complete same-bookmaker market snapshot for no-vig comparison."""

    market_odds: dict[str, float] = Field(default_factory=dict)
    market_bookmaker: str = Field(default="", max_length=80)
    market_source: str = Field(default="", max_length=200)

    @model_validator(mode="after")
    def validate_market_snapshot(self):
        if self.factors is not None and self.upset_scenario is not None:
            required = (
                "statistics_form", "lineups_injuries", "tactics_opponent",
                "motivation_psychology", "fatigue_schedule", "odds_movement",
            )
            invalid_refs = [
                name for name in required
                if not _valid_evidence_pair(self.evidence_refs.get(name))
            ]
            if invalid_refs:
                raise ValueError(
                    "each six-factor fact requires exactly one primary and one independent "
                    "control source with distinct registered source IDs and upstream owners; "
                    "invalid factors: " + ", ".join(invalid_refs)
                )
        if not self.market_odds:
            return self
        odds_pair = self.evidence_refs.get("odds_movement")
        if not _valid_evidence_pair(odds_pair):
            raise ValueError("market odds require exactly one primary and one independent control source")
        if self.market_source not in {reference.url for reference in odds_pair}:
            raise ValueError("market_source must be one member of the registered odds 1+1 pair")
        if not 2 <= len(self.market_odds) <= 10:
            raise ValueError("market_odds must contain 2 to 10 mutually exclusive outcomes")
        if self.selection not in self.market_odds:
            raise ValueError("selection must be a key in market_odds")
        if any(not math.isfinite(value) or value <= 1 for value in self.market_odds.values()):
            raise ValueError("all market odds must be finite decimal odds greater than 1")
        if not self.market_bookmaker.strip() or not self.market_source.strip():
            raise ValueError("market_bookmaker and market_source are required with market_odds")
        return self


class SportsIntelligenceRequest(HybridAnalyzeRequest):
    """Strict public selector: one main pick and at most two backups."""

    candidates: list[SportsIntelligenceCandidate] = Field(min_length=1, max_length=12)
    max_picks: int = Field(default=3, ge=1, le=3)


def market_comparison(candidate: SportsIntelligenceCandidate) -> dict[str, Any] | None:
    """Remove market overround proportionally from a complete outcome set."""
    if not candidate.market_odds:
        return None
    raw_probabilities = {
        outcome: 1.0 / odds for outcome, odds in candidate.market_odds.items()
    }
    overround = sum(raw_probabilities.values())
    if not math.isfinite(overround) or overround <= 0:
        return None
    market_probability = raw_probabilities[candidate.selection] / overround
    model_probability = float(candidate.classical_probability)
    return {
        "market_probability_no_vig": round(market_probability, 6),
        "market_fair_odds": round(1.0 / market_probability, 4),
        "model_probability_edge_pp": round((model_probability - market_probability) * 100.0, 3),
        "market_overround_pct": round((overround - 1.0) * 100.0, 3),
        "market_margin_method": "proportional_normalization",
        "market_bookmaker": candidate.market_bookmaker,
        "market_source": candidate.market_source,
        "market_snapshot_at_utc": candidate.captured_at_utc.isoformat(),
    }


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
    # Membership is already fixed by the exact QUBO optimum. Rank selected rows
    # for display by conservative edge, then lower upset risk; approximate solver
    # votes remain diagnostics and do not influence recommendation order.
    portfolio.sort(
        key=lambda row: (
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


def validate_registered_evidence(candidate: SportsIntelligenceCandidate) -> None:
    """Check all six exact 1+1 pairs against the protected source registry."""
    required = (
        "statistics_form", "lineups_injuries", "tactics_opponent",
        "motivation_psychology", "fatigue_schedule", "odds_movement",
    )
    if candidate.factors is None or candidate.upset_scenario is None:
        return
    if not archive_configured():
        raise ArchiveClientError("Source registry validation is unavailable; candidate is not eligible", 503)

    evidence_pairs = []
    expected_by_kind = {}
    for evidence_kind in required:
        references = candidate.evidence_refs.get(evidence_kind)
        if not _valid_evidence_pair(references):
            raise ArchiveClientError(f"{evidence_kind} does not contain an exact 1+1 pair", 422)
        expected_by_kind[evidence_kind] = {
            str(reference.source_id): str(reference.upstream_owner_id)
            for reference in references
        }
        evidence_pairs.append({
            "evidence_kind": evidence_kind,
            "data_sources": [
                {
                    "source_id": str(reference.source_id),
                    "captured_at_utc": reference.captured_at_utc.isoformat(),
                    "url": reference.url,
                }
                for reference in references
            ],
        })

    result = archive_call("validate_sources", {
        "sport": candidate.sport,
        "cutoff_utc": candidate.captured_at_utc.isoformat(),
        "evidence_pairs": evidence_pairs,
    })
    if result.get("ok") is not True or result.get("evidence_validation_passed") is not True:
        raise ArchiveClientError("The source registry did not approve the six-factor 1+1 evidence set", 422)

    verified = result.get("verified_evidence")
    if not isinstance(verified, list) or len(verified) != 6:
        raise ArchiveClientError("The source registry returned an incomplete six-factor verification result", 502)
    actual_by_kind = {}
    for item in verified:
        if not isinstance(item, dict):
            raise ArchiveClientError("Malformed source registry verification result", 502)
        kind = item.get("evidence_kind")
        sources = item.get("verified_sources")
        if kind in actual_by_kind or not isinstance(sources, list) or len(sources) != 2:
            raise ArchiveClientError("Malformed or duplicated factor verification result", 502)
        actual_by_kind[kind] = {
            str(source.get("source_id")): str(source.get("upstream_owner_id"))
            for source in sources if isinstance(source, dict)
        }
    if set(actual_by_kind) != set(required):
        raise ArchiveClientError("The source registry did not verify all six evidence factors", 502)
    for evidence_kind in required:
        if actual_by_kind[evidence_kind] != expected_by_kind[evidence_kind]:
            raise ArchiveClientError(
                f"{evidence_kind} source IDs or upstream-owner IDs do not match the registry",
                422,
            )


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
            for candidate in request.candidates:
                validate_registered_evidence(candidate)
            result = analyze_hybrid(request)
            market_metrics = {
                candidate.id: comparison
                for candidate in request.candidates
                if (comparison := market_comparison(candidate)) is not None
            }
            for row in result.get("candidates", []):
                row.update(market_metrics.get(row.get("id"), {}))
            for row in result.get("portfolio", []):
                row.update(market_metrics.get(row.get("id"), {}))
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
                "no_vig_method": "proportional_normalization",
                "each_factor_requires_exactly_two_registered_sources_with_distinct_upstream_owners": True,
                "evidence_url_reachability_checked": False,
            }
            return result
        except ArchiveClientError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        finally:
            slot.release()

    return router
