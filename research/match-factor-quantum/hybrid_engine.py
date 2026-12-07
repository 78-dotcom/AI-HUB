"""Joint classical + quantum-simulation decision layer for Match-Factor.

Classical probabilities and prices are supplied by the upstream sport model.
The QUBO/QAOA layer optimizes candidate portfolios only; it never invents or
changes match probabilities. Local QAOA is classical state-vector emulation.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import os
import re
from threading import BoundedSemaphore
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from classical_engine import FactorScores, UpsetScenario, ClassicalCandidate, score_candidate

from quantum_optimizer import (
    build_qubo,
    exact_solve,
    local_qaoa_solve,
    simulated_annealing,
)

SPORTS = ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS")

_CALIBRATION_HASH_RE = re.compile(r"^[a-f0-9]{64}$")


def _approved_calibration_hashes() -> set[str]:
    """Hashes explicitly approved by an independent calibration review.

    An operator-supplied hash is not an approval. The deployment allowlist is
    controlled outside the request payload and remains empty until an audit is
    completed.
    """
    raw = os.environ.get("MFQ_APPROVED_CALIBRATION_ARTIFACTS", "")
    return {
        item.strip().lower()
        for item in raw.split(",")
        if _CALIBRATION_HASH_RE.fullmatch(item.strip().lower())
    }


def _hybrid_portfolio_enabled() -> bool:
    return os.environ.get("MFQ_ENABLE_HYBRID_PORTFOLIO", "false").strip().lower() == "true"


def _server_side_factor_evidence_gate(row: dict[str, Any]) -> tuple[bool, str]:
    """Fail closed until each factor has a server-verified 1+1 evidence pair.

    Candidate-supplied URLs/domains are not proof of source ownership, role,
    rights clearance, or fact-level corroboration.
    """
    return False, (
        "Per-factor 1+1 source ownership, primary/control roles, rights and "
        "fact-level corroboration are not verified server-side by this endpoint."
    )


def _server_side_last20_gate(row: dict[str, Any]) -> tuple[bool, str]:
    """Fail closed until a server-verified exact 1+1 last-20 bundle is attached."""
    return False, (
        "No server-side verifier is connected for the exact 1+1 last-20 "
        "history bundle and opponent context; candidate input cannot assert this."
    )


class ProbabilityProvenance(BaseModel):
    """Auditable metadata for a separately calibrated sport/market probability."""

    source: str = Field(min_length=1, max_length=200)
    model_version: str = Field(min_length=1, max_length=80)
    calibration_method: str = Field(min_length=1, max_length=80)
    calibration_sample_size: int = Field(ge=100)
    validation_market: str = Field(min_length=1, max_length=80)
    calibration_artifact_sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    validation_brier_score: float = Field(ge=0, le=1)
    validation_log_loss: float = Field(gt=0, le=10)
    validation_window_start_utc: datetime
    validation_window_end_utc: datetime
    calibrated_at_utc: datetime

    @model_validator(mode="after")
    def validate_calibration_window(self):
        timestamps = (
            self.validation_window_start_utc,
            self.validation_window_end_utc,
            self.calibrated_at_utc,
        )
        if any(value.tzinfo is None for value in timestamps):
            raise ValueError("probability calibration timestamps must include timezone")
        if self.validation_window_start_utc >= self.validation_window_end_utc:
            raise ValueError("probability validation window start must precede its end")
        if self.validation_window_end_utc > self.calibrated_at_utc:
            raise ValueError("calibration must occur after its validation window")
        return self


class HybridCandidate(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    sport: str = Field(pattern=r"^(NHL|NBA|KHL|FOOTBALL|TENNIS)$")
    event_id: str = Field(min_length=1, max_length=120)
    event_start_utc: datetime
    captured_at_utc: datetime
    market: str = Field(min_length=1, max_length=80)
    selection: str = Field(min_length=1, max_length=120)
    odds: float = Field(gt=1, le=1000)
    classical_probability: float = Field(gt=0.001, lt=0.999)
    probability_uncertainty: float = Field(default=0.0, ge=0, lt=0.5)
    probability_provenance: ProbabilityProvenance | None = None
    variance: float = Field(gt=0, le=10)
    correlations: dict[str, float] = Field(default_factory=dict)
    factors: FactorScores | None = None
    upset_scenario: UpsetScenario | None = None
    evidence_refs: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_prematch_snapshot(self):
        if self.event_start_utc.tzinfo is None or self.captured_at_utc.tzinfo is None:
            raise ValueError("event_start_utc and captured_at_utc must include timezone")
        if self.captured_at_utc >= self.event_start_utc:
            raise ValueError("snapshot must be captured strictly before event start")
        if self.probability_provenance is not None:
            calibrated_at = self.probability_provenance.calibrated_at_utc
            if calibrated_at > self.captured_at_utc:
                raise ValueError("probability calibration cannot postdate the pre-match snapshot")
            if self.captured_at_utc - calibrated_at > timedelta(days=180):
                raise ValueError("probability calibration is stale; maximum age is 180 days")
        return self


class HybridAnalyzeRequest(BaseModel):
    candidates: list[HybridCandidate] = Field(min_length=1, max_length=12)
    max_picks: int = Field(default=3, ge=1, le=12)
    risk_aversion: float = Field(default=0.25, ge=0, le=10)
    reads: int = Field(default=30, ge=1, le=50)
    sweeps: int = Field(default=500, ge=1, le=2000)
    qaoa_grid_size: int = Field(default=6, ge=4, le=16)
    qaoa_shots: int = Field(default=512, ge=1, le=5000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


def analyze_hybrid(request: HybridAnalyzeRequest) -> dict[str, Any]:
    rows = [item.model_dump() for item in request.candidates]
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Candidate IDs must be unique")

    evaluated = []
    for row in rows:
        p = float(row["classical_probability"])
        uncertainty = float(row["probability_uncertainty"])
        conservative_p = max(0.001, p - uncertainty)
        ev = p * float(row["odds"]) - 1.0
        conservative_ev = conservative_p * float(row["odds"]) - 1.0
        classical = None
        if row.get("factors") is not None and row.get("upset_scenario") is not None:
            classical = score_candidate(ClassicalCandidate(
                id=row["id"], sport=row["sport"], event_id=row["event_id"],
                event_start_utc=row["event_start_utc"], captured_at_utc=row["captured_at_utc"],
                factors=row["factors"], upset_scenario=row["upset_scenario"],
                evidence_refs=row.get("evidence_refs") or {},
            ))
        factor_evidence_ready, factor_evidence_reason = _server_side_factor_evidence_gate(row)
        history_ready, history_reason = _server_side_last20_gate(row)
        classical_ready = bool(classical and classical["evidence_complete"])
        provenance = row.get("probability_provenance")
        artifact_hash = (
            str(provenance.get("calibration_artifact_sha256") or "").strip().lower()
            if isinstance(provenance, dict) else ""
        )
        artifact_approved = bool(
            artifact_hash and artifact_hash in _approved_calibration_hashes()
        )
        portfolio_enabled = _hybrid_portfolio_enabled()
        probability_ready = bool(
            provenance is not None and artifact_approved and portfolio_enabled
        )
        if provenance is None:
            probability_gate_reason = "Missing calibrated probability provenance."
        elif not artifact_approved:
            probability_gate_reason = (
                "Calibration artifact hash is not in the server-side independent-audit allowlist."
            )
        elif not portfolio_enabled:
            probability_gate_reason = (
                "Hybrid portfolio output is disabled by deployment configuration."
            )
        else:
            probability_gate_reason = (
                "Calibration hash is allowlisted; artifact bytes and independent audit "
                "records are not verified by this endpoint."
            )
        evaluated.append({
            **row,
            "classical_assessment": classical,
            "classical_gate": (
                "READY" if classical_ready and factor_evidence_ready
                else "BLOCKED" if classical_ready else "INCOMPLETE"
            ),
            "factor_evidence_gate": "READY" if factor_evidence_ready else "BLOCKED",
            "factor_evidence_gate_reason": factor_evidence_reason,
            "history_gate": "READY" if history_ready else "BLOCKED",
            "history_gate_reason": history_reason,
            "probability_gate": (
                "READY" if probability_ready else "INCOMPLETE" if provenance is None else "BLOCKED"
            ),
            "probability_gate_reason": probability_gate_reason,
            "fair_odds": round(1.0 / p, 4),
            "classical_ev": round(ev, 6),
            "conservative_probability": round(conservative_p, 6),
            "conservative_ev": round(conservative_ev, 6),
            "value_gate": "POSITIVE_CONSERVATIVE_EV" if conservative_ev > 0 else "PASS",
        })

    eligible = [
        row for row in evaluated
        if row["conservative_ev"] > 0
        and row["classical_gate"] == "READY"
        and row["factor_evidence_gate"] == "READY"
        and row["history_gate"] == "READY"
        and row["probability_gate"] == "READY"
    ]
    coverage = {
        sport: {
            "submitted": sum(row["sport"] == sport for row in evaluated),
            "eligible": sum(row["sport"] == sport for row in eligible),
        }
        for sport in SPORTS
    }
    if not eligible:
        return {
            "mode": "hybrid_classical_plus_local_qaoa",
            "status": "NO_BET",
            "coverage": coverage,
            "candidates": evaluated,
            "portfolio": [],
            "prediction_eligible": False,
            "research_only": True,
            "live_betting": False,
            "reason": (
                "No candidate passed every release gate: per-factor 1+1 evidence, "
                "server-verified 1+1 last-20 history, independently allowlisted "
                "calibration artifact, enabled portfolio configuration and positive "
                "conservative EV. Optimizer was not run."
            ),
            "probability_source": (
                "Operator-supplied probability; a server-side calibration allowlist "
                "is required, and this endpoint does not verify the artifact bytes."
            ),
            "quantum_role": "portfolio optimization and independent solver cross-check only",
            "hardware_qpu": False,
        }

    # max_picks is a ceiling, not a required portfolio size. Evaluate each
    # feasible cardinality and compare it with the empty portfolio (energy 0).
    # Exact enumeration is affordable here because the API caps candidates at 12.
    max_portfolio_size = min(request.max_picks, len(eligible))
    eligible_ids = {row["id"] for row in eligible}
    optimizer_rows = []
    for row in eligible:
        correlations = {
            other: value for other, value in (row.get("correlations") or {}).items()
            if other in eligible_ids and other != row["id"]
        }
        optimizer_rows.append({
            "id": row["id"],
            "ev": row["conservative_ev"],
            "variance": row["variance"],
            "correlations": correlations,
        })

    candidate_ids = [row["id"] for row in eligible]
    cardinality_results = [{
        "backend": "classical_exact",
        "selected": [],
        "energy": 0.0,
        "optimality": "empty portfolio baseline",
    }]
    cardinality_trials = [{
        "cardinality": 0,
        "energy": 0.0,
        "selected": [],
    }]
    for cardinality in range(1, max_portfolio_size + 1):
        trial_qubo, trial_offset = build_qubo(
            optimizer_rows, cardinality, request.risk_aversion
        )
        trial = exact_solve(
            trial_qubo, trial_offset, candidate_ids, cardinality
        )
        cardinality_results.append(trial)
        cardinality_trials.append({
            "cardinality": cardinality,
            "energy": round(float(trial["energy"]), 10),
            "selected": trial["selected"],
        })

    # Exact classical enumeration is authoritative for the final selection.
    # Annealing and local QAOA are diagnostics on the chosen cardinality only;
    # their approximate samples must never outvote the exact optimum.
    exact = min(
        cardinality_results,
        key=lambda result: (
            float(result["energy"]),
            len(result["selected"]),
            result["selected"],
        ),
    )
    selected_count = len(exact["selected"])
    if selected_count == 0:
        return {
            "mode": "hybrid_classical_plus_local_qaoa",
            "status": "NO_BET",
            "coverage": coverage,
            "candidate_count": len(evaluated),
            "eligible_count": len(eligible),
            "requested_max_picks": request.max_picks,
            "selected_count": 0,
            "candidates": evaluated,
            "portfolio": [],
            "cardinality_search": {
                "max_picks_cap": max_portfolio_size,
                "trials": cardinality_trials,
                "chosen_cardinality": 0,
            },
            "reason": (
                "Candidates passed the evidence and positive conservative-EV gates, "
                "but every non-empty portfolio had worse risk-adjusted objective "
                "than the empty portfolio. No selection is forced."
            ),
            "probability_source": "classical model input",
            "quantum_role": "portfolio cross-check only; no QAOA run is needed for NO_BET",
            "hardware_qpu": False,
        }

    qubo, offset = build_qubo(
        optimizer_rows, selected_count, request.risk_aversion
    )
    annealed = simulated_annealing(
        qubo, offset, candidate_ids, selected_count,
        reads=request.reads, sweeps=request.sweeps, seed=request.seed,
    )
    qaoa = local_qaoa_solve(
        qubo, offset, candidate_ids, selected_count,
        grid_size=request.qaoa_grid_size,
        shots=request.qaoa_shots,
        seed=request.seed,
    )
    exact_set = set(exact["selected"])
    annealed_set = set(annealed["selected"])
    qaoa_set = set(qaoa["selected"]) if qaoa["feasible"] else set()
    disagreement = sorted(exact_set ^ qaoa_set) if qaoa["feasible"] else None
    annealing_disagreement = sorted(exact_set ^ annealed_set)
    selected_ids = exact["selected"]

    selected_rows = []
    for row in evaluated:
        if row["id"] in selected_ids:
            selected_rows.append({
                "id": row["id"],
                "sport": row["sport"],
                "event_id": row["event_id"],
                "event_start_utc": row["event_start_utc"].isoformat(),
                "captured_at_utc": row["captured_at_utc"].isoformat(),
                "market": row["market"],
                "selection": row["selection"],
                "odds": row["odds"],
                "classical_probability": row["classical_probability"],
                "probability_provenance": row["probability_provenance"],
                "fair_odds": row["fair_odds"],
                "classical_ev": row["classical_ev"],
                "conservative_ev": row["conservative_ev"],
                "classical_score_100": row["classical_assessment"]["classical_score_100"],
                "upset_risk_100": row["classical_assessment"]["upset_risk_100"],
                "upset_risk_level": row["classical_assessment"]["upset_risk_level"],
                "annealing_agrees_with_exact": (row["id"] in annealed_set) == (row["id"] in exact_set),
                "qaoa_agrees_with_exact": (row["id"] in qaoa_set) == (row["id"] in exact_set) if qaoa["feasible"] else None,
            })

    return {
        "mode": "hybrid_classical_plus_local_qaoa",
        "status": "ANALYZED",
        "coverage": coverage,
        "candidate_count": len(evaluated),
        "eligible_count": len(eligible),
        "requested_max_picks": request.max_picks,
        "effective_max_picks": max_portfolio_size,
        "selected_count": selected_count,
        "cardinality_search": {
            "max_picks_cap": max_portfolio_size,
            "trials": cardinality_trials,
            "chosen_cardinality": selected_count,
        },
        "prediction_eligible": False,
        "research_only": True,
        "classical_probability_source": (
            "Operator-supplied probability; server-side calibration allowlist is "
            "required; artifact bytes and 1+1 last-20 bundle are not verified here."
        ),
        "classical_scoring": "six-factor 100-point diagnostic plus favorite-loss scenario; score is not converted into probability",
        "classical_value_gate": (
            "Per-factor 1+1 evidence, exact 1+1 last-20 history, independently "
            "allowlisted calibration artifact and positive conservative EV are all required."
        ),
        "portfolio": selected_rows,
        "solver_comparison": {
            "exact_classical": exact,
            "classical_simulated_annealing": annealed,
            "local_qaoa_statevector": qaoa,
            "qaoa_vs_exact_selection_disagreement": disagreement,
            "annealing_vs_exact_selection_disagreement": annealing_disagreement,
            "annealing_matches_exact": annealed_set == exact_set,
            "qaoa_matches_exact": qaoa_set == exact_set if qaoa["feasible"] else None,
            "final_selection_source": "classical_exact_global_optimum_across_0_to_max_picks",
        },
        "quantum_role": (
            "Local QAOA explores the same risk-adjusted QUBO at the cardinality "
            "chosen by exact classical enumeration. It is a diagnostic cross-check, "
            "not a vote that can replace the exact solution or change match probabilities."
        ),
        "hardware_qpu": False,
        "live_betting": False,
        "warning": (
            "Research/paper mode. The local QAOA is classical state-vector "
            "emulation, not a physical QPU and not evidence of quantum advantage. "
            "Missing sport coverage is shown explicitly."
        ),
    }


def create_hybrid_router(slot: BoundedSemaphore) -> APIRouter:
    router = APIRouter()

    @router.post("/api/hybrid/analyze")
    def hybrid_analyze(request: HybridAnalyzeRequest) -> dict[str, Any]:
        if not slot.acquire(blocking=False):
            raise HTTPException(
                status_code=429,
                detail="Quantum simulator is busy; retry shortly",
            )
        try:
            return analyze_hybrid(request)
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        finally:
            slot.release()

    return router
