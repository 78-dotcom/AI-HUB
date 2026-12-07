"""Isolated MFQ Quantum Lab API and lightweight dashboard.

Research-only service. It can fetch external sports data and odds for analysis, but it never places bets.
All candidate EV/variance/correlation inputs must be supplied by the operator.
No quantum hardware calls are exposed by this service.
"""
from __future__ import annotations

import hmac
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from threading import BoundedSemaphore
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT / "research" / "match-factor-quantum"
DATA_HUB = ROOT / "research" / "data-hub"
sys.path.insert(0, str(RESEARCH))
sys.path.insert(0, str(DATA_HUB))

from statevector import simulate_circuit  # noqa: E402
from quantum_optimizer import (  # noqa: E402
    build_qubo,
    exact_solve,
    simulated_annealing,
    local_qaoa_solve,
)
from engine import Candidate, metrics  # noqa: E402
from scan_sources import scan_all  # noqa: E402
from read_adapters import UpstreamError, game_data, schedule, scores  # noqa: E402
from sportapi_adapter import create_sportapi_router  # noqa: E402
from hybrid_engine import create_hybrid_router  # noqa: E402
from classical_engine import create_classical_router  # noqa: E402
from probability_engine import create_probability_router  # noqa: E402
from sports_intelligence import create_sports_intelligence_router  # noqa: E402
from supabase_archive_api import create_archive_router  # noqa: E402
from supabase_archive_client import ArchiveClientError, archive_call, archive_configured  # noqa: E402
from dual_backend import simulate_dual_backend  # noqa: E402
from quantum_benchmarks import build_benchmark  # noqa: E402
from read_only_research_rpc import ResearchDataError, load_research_evidence_bundle  # noqa: E402
from verified_history_features import (  # noqa: E402
    build_last20_entity_features,
    build_last20_verified_score_features,
    choose_freshest_verified_history,
)
from sports_leader_mcp import (  # noqa: E402
    SportsLeaderMCPError, get_eight_direction_slates, get_game_odds, get_game_summary, get_slate,
    list_sports_and_leagues, list_tools as list_sports_data_tools,
    sportsleader_rights_authorized, nhl_official_rights_authorized,
)

QUANTUM_SLOT = BoundedSemaphore(1)  # serialize CPU/memory-heavy quantum jobs


def _require_sports_provider_rights() -> None:
    if not sportsleader_rights_authorized():
        raise HTTPException(
            status_code=403,
            detail="Sportsleader/ESPN provider access is blocked pending written rights clearance.",
        )

def _require_nhl_rights() -> None:
    if not nhl_official_rights_authorized():
        raise HTTPException(
            status_code=403,
            detail="NHL.com API access is disabled pending separate enablement and written rights clearance.",
        )


app = FastAPI(
    title="MFQ Quantum Lab",
    version="0.1.0",
    description=(
        "Isolated research lab with a dense state-vector quantum circuit simulator, "
        "local QAOA emulation and classical portfolio baselines. No live betting or QPU calls."
    ),
)
app.include_router(create_hybrid_router(QUANTUM_SLOT))
app.include_router(create_classical_router())
app.include_router(create_probability_router(QUANTUM_SLOT))
app.include_router(create_sports_intelligence_router(QUANTUM_SLOT))
app.include_router(create_archive_router())
app.include_router(create_sportapi_router())


@app.on_event("startup")
def _archive_connection_smoke_check() -> None:
    if not archive_configured():
        print("[archive] Supabase archive is not configured")
        return
    try:
        result = archive_call("health")
        print("[archive] Supabase connection:", bool(result.get("ok")),
              "counts:", {key: result.get(key) for key in ("predictions", "odds_snapshots", "settlements")})
    except ArchiveClientError as exc:
        print("[archive] Supabase connection failed:", exc.status_code)
    research_smoke = {}
    for sport in ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
                  "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"):
        for attempt in range(2):
            try:
                bundle = load_research_evidence_bundle(
                    sport, datetime.now(timezone.utc).isoformat(),
                    page_size=1, max_rows_per_table=1,
                )
                counts = bundle.get("counts", {})
                verified_score_rows = int(counts.get("verified_score_history", 0))
                verified_entity_rows = int(counts.get("verified_entity_match_history", 0))
                research_smoke[sport] = {
                    "rpc_available": True,
                    "bundle_validation_passed": True,
                    "sample_size_per_table": 1,
                    "verified_score_history_rows": verified_score_rows,
                    "verified_entity_history_rows": verified_entity_rows,
                    "verified_history_available": verified_entity_rows > 0,
                    "last20_ready": False,
                    "prediction_eligible": False,
                    "status": "RESEARCH_ONLY" if (verified_score_rows or verified_entity_rows) else "NO_VERIFIED_HISTORY",
                }
                break
            except Exception as exc:
                if attempt == 0:
                    time.sleep(0.25)
                    continue
                research_smoke[sport] = {
                    "rpc_available": None,
                    "bundle_validation_passed": False,
                    "last20_ready": False,
                    "prediction_eligible": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:180],
                }
    print("[research] Protected RPC eight-sport connectivity/data-readiness probe:", research_smoke)


class CandidateInput(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    ev: float = Field(gt=0, le=5)
    variance: float = Field(gt=0, le=10)
    correlations: dict[str, float] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=5000)


class QuantumSimulateRequest(BaseModel):
    backend: str = Field(default="auto", pattern="^(auto|numpy|python)$")
    qubits: int = Field(ge=1, le=20)
    gates: list[dict[str, Any]] = Field(default_factory=list, max_length=1000)
    shots: int = Field(default=1024, ge=1, le=10000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


class QuantumBenchmarkRequest(BaseModel):
    algorithm: str = Field(pattern="^(ghz|qft|grover)$")
    qubits: int = Field(ge=4, le=20)
    target: int = Field(default=0, ge=0, le=1048575)
    shots: int = Field(default=256, ge=1, le=10000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


class DualBackendRequest(BaseModel):
    qubits: int = Field(ge=1, le=18)
    gates: list[dict[str, Any]] = Field(default_factory=list, max_length=1000)
    shots: int = Field(default=1024, ge=1, le=10000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


class LocalQAOARequest(BaseModel):
    max_picks: int = Field(ge=1, le=12)
    candidates: list[CandidateInput] = Field(min_length=1, max_length=12)
    risk_aversion: float = Field(default=0.25, ge=0, le=10)
    grid_size: int = Field(default=10, ge=4, le=16)
    shots: int = Field(default=2048, ge=1, le=5000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


class OptimizeRequest(BaseModel):
    max_picks: int = Field(ge=1, le=18)
    candidates: list[CandidateInput] = Field(min_length=1, max_length=30)
    risk_aversion: float = Field(default=0.25, ge=0, le=10)
    reads: int = Field(default=20, ge=1, le=50)
    sweeps: int = Field(default=500, ge=1, le=2000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "mfq-quantum-lab", "mode": "research-paper-only"}


@app.get("/api/data-sources/scan")
def scan_data_sources() -> dict[str, Any]:
    """Read public source/release metadata only; never fetch dataset payloads."""
    try:
        return scan_all(delay=0.4)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Source scan failed: {exc}") from exc


@app.get("/api/read/nhl/schedule/{day}")
def read_nhl_schedule(day: str) -> dict[str, Any]:
    """Fetch one NHL schedule date transiently; no raw payload is persisted."""
    _require_nhl_rights()
    try:
        return {"source": "NHL public web API", "mode": "read-only-transient", "data": schedule(day)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/nhl/scores/{day}")
def read_nhl_scores(day: str) -> dict[str, Any]:
    """Fetch one NHL scores date transiently; no raw payload is persisted."""
    _require_nhl_rights()
    try:
        return {"source": "NHL public web API", "mode": "read-only-transient", "data": scores(day)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/nhl/game/{game_id}/{kind}")
def read_nhl_game(game_id: int, kind: str) -> dict[str, Any]:
    """Fetch a single NHL boxscore, play-by-play or landing page in memory."""
    _require_nhl_rights()
    try:
        return {
            "source": "NHL public web API",
            "mode": "read-only-transient",
            "data": game_data(game_id, kind),
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/research/bundle")
def research_bundle(
    sport: str,
    before_utc: str,
    page_size: int = 250,
    max_rows_per_table: int = 2000,
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Credential-gated, point-in-time research read; never a betting prediction."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Research access denied")
    try:
        return load_research_evidence_bundle(
            sport, before_utc, page_size=page_size,
            max_rows_per_table=max_rows_per_table,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ResearchDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/research/last20")
def research_last20_features(
    sport: str,
    entity_name: str,
    before_utc: str,
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Build last-20 only from server-verified primary/control QC history; raw rows are never features."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Research access denied")
    try:
        bundle = load_research_evidence_bundle(
            sport, before_utc, entity_names=[entity_name],
            page_size=500, max_rows_per_table=5000,
        )
        raw_history = bundle.get("entity_match_history", [])
        verified_entity_history = bundle.get("verified_entity_match_history", [])
        verified_scores = bundle.get("verified_score_history", [])
        verified_entity_result = build_last20_entity_features(
            verified_entity_history, sport, entity_name, before_utc, n=20
        )
        verified_score_result = build_last20_verified_score_features(
            verified_scores, sport, entity_name, before_utc, n=20
        )
        # Raw observations are diagnostics only; they are never used as features.
        result = choose_freshest_verified_history(verified_entity_result, verified_score_result)
        result["raw_history_rows_received_unverified"] = len(raw_history)
        result["verified_entity_history_rows_received"] = len(verified_entity_history)
        result["verified_entity_history_sample_size"] = verified_entity_result["sample_size"]
        result["verified_score_history_rows_received"] = len(verified_scores)
        result["verified_score_history_sample_size"] = verified_score_result["sample_size"]
        result["prediction_eligible"] = False
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ResearchDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/sports/provider/catalog")
def sports_provider_catalog(
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Return sports-leader MCP catalog through the credential-gated server."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Sports provider access denied")
    _require_sports_provider_rights()
    try:
        tools = list_sports_data_tools()
        catalog = list_sports_and_leagues()
        return {
            "provider": "match-factor-sports-data",
            "protocol": "2026-07-28",
            "tool_count": len(tools),
            "tools": sorted(str(item.get("name", "")) for item in tools if item.get("name")),
            "sports_and_leagues": catalog,
            "prediction_eligible": False,
        }
    except SportsLeaderMCPError as exc:
        raise HTTPException(status_code=502, detail=str(exc)[:300]) from exc


@app.get("/api/sports/provider/eight-direction-slate")
def sports_provider_eight_direction_slate(
    date: str,
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Fetch supported daily slates for all eight Match-Factor directions."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Sports provider access denied")
    if not re.fullmatch(r"\d{8}", date):
        raise HTTPException(status_code=422, detail="date must be YYYYMMDD")
    try:
        result = get_eight_direction_slates(date, include_identity_checks=False)
        result["retrieved_at_utc"] = datetime.now(timezone.utc).isoformat()
        return result
    except (ValueError, SportsLeaderMCPError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)[:300]) from exc


@app.get("/api/sports/provider/slate")
def sports_provider_slate(
    sport: str,
    league: str,
    date: str,
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Fetch one date/league slate from the connected sports data MCP."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Sports provider access denied")
    if not re.fullmatch(r"[a-z0-9.-]+", sport) or not re.fullmatch(r"[a-z0-9.-]+", league):
        raise HTTPException(status_code=422, detail="sport and league must be valid slugs")
    if not re.fullmatch(r"\d{8}", date):
        raise HTTPException(status_code=422, detail="date must be YYYYMMDD")
    _require_sports_provider_rights()
    try:
        data = get_slate(sport, league, date)
        return {
            "provider": "match-factor-sports-data",
            "sport": sport,
            "league": league,
            "date": date,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "data": data,
            "prediction_eligible": False,
        }
    except (ValueError, SportsLeaderMCPError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)[:300]) from exc


@app.get("/api/sports/provider/game")
def sports_provider_game(
    sport: str,
    league: str,
    event_id: str,
    provider_id: int | None = None,
    x_mfq_research_access: str | None = Header(default=None),
) -> dict[str, Any]:
    """Fetch game summary and bookmaker markets for one event."""
    expected = os.environ.get("MFQ_ARCHIVE_KEY", "")
    if not expected or not x_mfq_research_access or not hmac.compare_digest(
        expected, x_mfq_research_access
    ):
        raise HTTPException(status_code=401, detail="Sports provider access denied")
    if not re.fullmatch(r"[a-z0-9.-]+", sport) or not re.fullmatch(r"[a-z0-9.-]+", league):
        raise HTTPException(status_code=422, detail="sport and league must be valid slugs")
    if not event_id.strip():
        raise HTTPException(status_code=422, detail="event_id is required")
    _require_sports_provider_rights()
    try:
        summary = get_game_summary(sport, league, event_id)
        odds = get_game_odds(sport, league, event_id, provider_id)
        return {
            "provider": "match-factor-sports-data",
            "sport": sport,
            "league": league,
            "event_id": event_id,
            "summary": summary,
            "odds": odds,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "prediction_eligible": False,
        }
    except SportsLeaderMCPError as exc:
        raise HTTPException(status_code=502, detail=str(exc)[:300]) from exc


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {
        "name": "MFQ Quantum Lab",
        "version": app.version,
        "portfolio_optimizer": "QUBO",
        "backends": ["dense_statevector", "local_qaoa_statevector", "classical_exact", "classical_simulated_annealing"],
        "hardware_qpu": "disabled",
        "live_betting": "disabled",
        "prediction_engine": "sport probabilities require a separately calibrated model and verified inputs",
        "classical_scoring": "six-factor weighted score /100 plus favorite-loss scenario diagnostics",
        "classical_probability_models": "Poisson score Monte Carlo (NHL/KHL/football), normal-score Monte Carlo (NBA), serve-point Monte Carlo (tennis); supplied parameters only",
        "hybrid_engine": (
            "Research-only optimizer; candidate-supplied evidence is not sufficient. "
            "Per-factor 1+1 evidence, server-verified last-20 history and approved "
            "calibration are mandatory release gates."
        ),
        "supported_sports": ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"],
        "research_directions": ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"],
        "prediction_model_sports": ["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS"],
        "unsupported_prediction_model_sports": ["AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"],
        "prediction_eligible": False,
        "research_only": True,
        "deployed_commit": os.environ.get("RENDER_GIT_COMMIT", "unknown"),
        "deployed_branch": os.environ.get("RENDER_GIT_BRANCH", "unknown"),
        "limits": {
            "max_betting_recommendations": 3,
            "max_candidates": 30,
            "exact_solver_candidates": 18,
            "max_picks": 18,
            "max_reads": 50,
            "max_sweeps": 2000,
            "statevector_qubits": 20,
            "benchmark_qubits": [4, 6, 8, 10, 12, 14, 16, 18, 20],
            "dual_backend_qubits": 18,
            "sparse_validation_qubits": 20,
            "statevector_backend": "NumPy vectorized (auto) with pure-Python fallback",
            "statevector_gates": 1000,
            "statevector_shots": 10000,
            "qaoa_candidate_qubits": 12,
            "qaoa_grid_size": 16,
            "qaoa_shots": 5000,
        },
    }


@app.get("/api/quantum/self-test")
def quantum_self_test() -> dict[str, Any]:
    """Small deterministic smoke test for the live circuit and QAOA engines."""
    checks = []
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    try:
        hadamard = simulate_circuit(
            1, [{"gate": "H", "target": 0}], shots=512, seed=7
        )
        h_probs = {row["state"]: row["probability"] for row in hadamard["probabilities"]}
        import numpy as np
        backend_ok = hadamard.get("backend") == "numpy"
        checks.append({
            "name": "numpy_backend_selected",
            "passed": backend_ok,
            "backend": hadamard.get("backend"),
            "numpy_version": np.__version__,
        })
        h_ok = (
            abs(h_probs.get("0", 0.0) - 0.5) < 1e-10
            and abs(h_probs.get("1", 0.0) - 0.5) < 1e-10
        )
        checks.append({"name": "hadamard_superposition", "passed": h_ok})

        bell = simulate_circuit(
            2,
            [{"gate": "H", "target": 0},
             {"gate": "CNOT", "control": 0, "target": 1}],
            shots=512, seed=11,
        )
        bell_ok = set(bell["counts"]).issubset({"00", "11"}) and set(bell["counts"]) == {"00", "11"}
        checks.append({"name": "bell_entanglement", "passed": bell_ok})

        dual_result = simulate_dual_backend(
            qubits=2,
            gates=[
                {"gate": "H", "target": 0},
                {"gate": "CNOT", "control": 0, "target": 1},
            ],
            shots=512,
            seed=11,
        )
        dual_comparison = dual_result["comparison"]
        dual_ok = (
            dual_result["status"] == "MATCH"
            and dual_comparison["complete_distribution"] is True
            and dual_comparison["states_compared"] == 4
            and dual_comparison["max_probability_absolute_delta"] <= 1e-9
            and dual_comparison["state_norm_absolute_delta"] <= 1e-9
            and dual_comparison["probability_sum_absolute_delta"] <= 1e-9
            and dual_result["hardware_qpu"] is False
        )
        checks.append({
            "name": "dual_backend_bell_cross_validation",
            "passed": dual_ok,
            "status": dual_result["status"],
            "states_compared": dual_comparison["states_compared"],
            "max_probability_absolute_delta": dual_comparison["max_probability_absolute_delta"],
            "state_norm_absolute_delta": dual_comparison["state_norm_absolute_delta"],
            "probability_sum_absolute_delta": dual_comparison["probability_sum_absolute_delta"],
            "tolerance": dual_comparison["tolerance"],
            "numpy_seconds": dual_result["backends"]["numpy"]["seconds"],
            "python_seconds": dual_result["backends"]["python"]["seconds"],
        })

        sample_candidates = [
            {"id": "A", "ev": 0.20, "variance": 0.01},
            {"id": "B", "ev": 0.10, "variance": 0.01},
        ]
        qubo, offset = build_qubo(sample_candidates, 1, 0.25)
        exact = exact_solve(qubo, offset, ["A", "B"], 1)
        qaoa = local_qaoa_solve(
            qubo, offset, ["A", "B"], 1,
            grid_size=16, shots=5000, seed=7,
        )
        qaoa_ok = qaoa["feasible"] and qaoa["selected"] == exact["selected"]
        checks.append({
            "name": "qaoa_matches_exact_two_candidate_case",
            "passed": qaoa_ok,
            "exact_selection": exact["selected"],
            "qaoa_selection": qaoa["selected"],
            "energy_gap": (
                round(qaoa["energy"] - exact["energy"], 10)
                if qaoa["feasible"] else None
            ),
        })
        return {
            "status": "passed" if all(item["passed"] for item in checks) else "failed",
            "checks": checks,
            "note": "Deterministic smoke tests of classical quantum-state emulation; not a QPU test.",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Quantum self-test failed: {exc}") from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/quantum/qaoa")
def quantum_qaoa(request: LocalQAOARequest) -> dict[str, Any]:
    """Compare local state-vector QAOA against classical baselines."""
    candidates = [item.model_dump() for item in request.candidates]
    if request.max_picks > len(candidates):
        raise HTTPException(status_code=422, detail="max_picks cannot exceed candidate count")
    ids = [str(item["id"]) for item in candidates]
    if len(set(ids)) != len(ids):
        raise HTTPException(status_code=422, detail="candidate IDs must be unique")
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    try:
        qubo, offset = build_qubo(
            candidates, request.max_picks, request.risk_aversion
        )
        exact = exact_solve(qubo, offset, ids, request.max_picks)
        annealed = simulated_annealing(
            qubo, offset, ids, request.max_picks,
            reads=30, sweeps=500, seed=request.seed,
        )
        qaoa = local_qaoa_solve(
            qubo, offset, ids, request.max_picks,
            grid_size=request.grid_size, shots=request.shots, seed=request.seed,
        )
        return {
            "mode": "research-paper-only",
            "problem": "risk_adjusted_portfolio_selection",
            "candidate_count": len(candidates),
            "exact_classical": exact,
            "classical_simulated_annealing": annealed,
            "local_qaoa_statevector": qaoa,
            "qaoa_energy_gap_vs_exact": (
                round(qaoa["energy"] - exact["energy"], 10)
                if qaoa["feasible"] else None
            ),
            "notice": (
                "Local QAOA is a classical ideal state-vector simulation, not a QPU. "
                "Compare it with exact and annealing baselines; no predictive edge is implied."
            ),
        }
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/quantum/benchmark")
def quantum_benchmark(request: QuantumBenchmarkRequest) -> dict[str, Any]:
    """Run a named benchmark and cross-validate both classical backends."""
    if request.target >= (1 << request.qubits):
        raise HTTPException(status_code=422, detail="target is outside the selected register")
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    try:
        circuit = build_benchmark(request.algorithm, request.qubits, request.target)
        result = simulate_dual_backend(
            qubits=request.qubits, gates=circuit["gates"],
            shots=request.shots, seed=request.seed,
            include_amplitudes=request.qubits <= 18,
            full_distribution=request.qubits <= 18,
        )
        summary = result["distribution_summary"]
        expected = circuit["expected"]
        amplitudes = (
            [complex(*pair) for pair in result["amplitudes"]]
            if request.qubits <= 18 else None
        )
        if expected["type"] == "ghz" and request.qubits == 20:
            sparse = {row["state"]: row["probability"] for row in result["probabilities"]}
            zero_state, one_state = "0" * request.qubits, "1" * request.qubits
            validation = {
                "passed": summary["nonzero_states"] == 2
                    and set(sparse) == {zero_state, one_state}
                    and abs(sparse[zero_state] - 0.5) <= 1e-9
                    and abs(sparse[one_state] - 0.5) <= 1e-9,
                "rule": "sparse GHZ output contains only |0...0> and |1...1> at probability 0.5",
            }
        elif expected["type"] == "ghz":
            validation = {
                "passed": summary["nonzero_states"] == 2
                    and abs(amplitudes[0] - 2 ** -0.5) <= 1e-9
                    and abs(amplitudes[-1] - 2 ** -0.5) <= 1e-9,
                "rule": "only |0...0> and |1...1> have amplitude 1/sqrt(2)",
            }
        elif expected["type"] == "uniform":
            size = 1 << request.qubits
            expected_amplitudes = [
                complex(math.cos(2 * math.pi * index / size), math.sin(2 * math.pi * index / size))
                / math.sqrt(size)
                for index in range(size)
            ]
            phase = amplitudes[0] / expected_amplitudes[0]
            max_delta = max(abs(actual - phase * wanted)
                            for actual, wanted in zip(amplitudes, expected_amplitudes))
            validation = {
                "passed": max_delta <= 1e-8,
                "max_expected_amplitude_delta": max_delta,
                "rule": "QFT(|1>) amplitudes match the analytical phase ramp, up to global phase",
            }
        else:
            marked_amplitude = amplitudes[request.target]
            marked = abs(marked_amplitude) ** 2
            validation = {
                "passed": marked > 0.90,
                "marked_state_probability": marked,
                "rule": "marked Grover state probability exceeds 0.90",
            }
        return {
            "algorithm": request.algorithm, "qubits": request.qubits,
            "gate_count": len(circuit["gates"]), "expected": expected,
            "validation": validation, "cross_validation": result,
        }
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()



@app.get("/api/quantum/benchmark-suite")
def quantum_benchmark_suite(repeats: int = 3) -> dict[str, Any]:
    """Run bounded full-distribution benchmarks through 18 qubits and sparse GHZ at 20."""
    if not 1 <= repeats <= 3:
        raise HTTPException(status_code=422, detail="repeats must be between 1 and 3")
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    started = __import__("time").perf_counter()
    rows = []
    try:
        for qubits in (4, 6, 8, 10, 12, 14, 16, 18, 20):
            algorithms = ("ghz",) if qubits in {18, 20} else (("ghz", "qft") if qubits == 16 else ("ghz", "qft", "grover"))
            for algorithm in algorithms:
                circuit = build_benchmark(algorithm, qubits, 0)
                numpy_times, python_times, deltas = [], [], []
                cross_valid = True
                algorithm_valid = True
                case_repeats = 1 if qubits == 20 else repeats
                for repeat in range(case_repeats):
                    result = simulate_dual_backend(
                        qubits=qubits, gates=circuit["gates"], shots=32,
                        seed=7802 + repeat, include_amplitudes=qubits <= 18,
                        full_distribution=qubits <= 18,
                    )
                    numpy_times.append(result["backends"]["numpy"]["seconds"])
                    python_times.append(result["backends"]["python"]["seconds"])
                    amplitude_delta = result["comparison"]["max_amplitude_absolute_delta"]
                    if amplitude_delta is not None:
                        deltas.append(amplitude_delta)
                    cross_valid = cross_valid and result["status"] == "MATCH"

                    # Agreement between backends is necessary but not sufficient:
                    # validate each output against the algorithm's expected state.
                    amplitudes = (
                        [complex(*pair) for pair in result["amplitudes"]]
                        if qubits <= 18 else None
                    )
                    expected = circuit["expected"]
                    if expected["type"] == "ghz" and qubits == 20:
                        sparse = {row["state"]: row["probability"] for row in result["probabilities"]}
                        zero_state, one_state = "0" * qubits, "1" * qubits
                        case_valid = (
                            result["distribution_summary"]["nonzero_states"] == 2
                            and set(sparse) == {zero_state, one_state}
                            and abs(sparse[zero_state] - 0.5) <= 1e-9
                            and abs(sparse[one_state] - 0.5) <= 1e-9
                        )
                    elif expected["type"] == "ghz":
                        case_valid = (
                            result["distribution_summary"]["nonzero_states"] == 2
                            and abs(amplitudes[0] - 2 ** -0.5) <= 1e-9
                            and abs(amplitudes[-1] - 2 ** -0.5) <= 1e-9
                        )
                    elif expected["type"] == "uniform":
                        size = 1 << qubits
                        expected_amplitudes = [
                            complex(math.cos(2 * math.pi * index / size),
                                    math.sin(2 * math.pi * index / size))
                            / math.sqrt(size)
                            for index in range(size)
                        ]
                        phase = amplitudes[0] / expected_amplitudes[0]
                        max_expected_delta = max(
                            abs(actual - phase * wanted)
                            for actual, wanted in zip(amplitudes, expected_amplitudes)
                        )
                        case_valid = max_expected_delta <= 1e-8
                    else:
                        target_index = circuit["target"]
                        case_valid = (
                            abs(amplitudes[target_index]) ** 2 > 0.90
                            and abs(abs(amplitudes[target_index]) ** 2
                                    - expected["success_probability"]) <= 1e-8
                        )
                    algorithm_valid = algorithm_valid and case_valid

                rows.append({
                    "algorithm": algorithm, "qubits": qubits,
                    "gate_count": len(circuit["gates"]),
                    "states_compared": result["comparison"]["states_compared"],
                    "complete_distribution_compared": result["comparison"]["complete_distribution"],
                    "repeats": case_repeats,
                    "cross_validation_passed": cross_valid,
                    "algorithm_validation_passed": algorithm_valid,
                    "passed": cross_valid and algorithm_valid,
                    "numpy_median_seconds": sorted(numpy_times)[len(numpy_times) // 2],
                    "python_median_seconds": sorted(python_times)[len(python_times) // 2],
                    "max_amplitude_delta": max(deltas) if deltas else None,
                })
        return {
            "suite": "MFQ bounded cross-backend performance sweep",
            "sizes": [4, 6, 8, 10, 12, 14, 16, 18, 20], "algorithms": ["ghz", "qft", "grover"],
            "deferred_cases": [
                {"qubits": 16, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
                {"qubits": 18, "algorithm": "qft", "reason": "exceeds current CPU work budget"},
                {"qubits": 18, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
                {"qubits": 20, "algorithm": "qft", "reason": "exceeds current CPU work budget"},
                {"qubits": 20, "algorithm": "grover", "reason": "exceeds current CPU work budget"},
            ],
            "repeats": repeats, "cases": len(rows),
            "total_executions": sum(row["repeats"] for row in rows),
            "all_passed": all(row["passed"] for row in rows),
            "total_elapsed_seconds": round(__import__("time").perf_counter() - started, 6),
            "results": rows,
            "hardware_qpu": False,
            "note": "CPU timings are measured on this Render instance; both backends run sequentially.",
        }
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/quantum/dual-backend")
def quantum_dual_backend(request: DualBackendRequest) -> dict[str, Any]:
    """Cross-validate NumPy and pure-Python state-vector engines on one circuit."""
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    try:
        return simulate_dual_backend(
            qubits=request.qubits,
            gates=request.gates,
            shots=request.shots,
            seed=request.seed,
        )
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/quantum/simulate")
def quantum_simulate(request: QuantumSimulateRequest) -> dict[str, Any]:
    """Run a bounded ideal state-vector circuit in classical memory."""
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum simulator is busy; retry shortly")
    try:
        return simulate_circuit(
            qubits=request.qubits,
            gates=request.gates,
            shots=request.shots,
            seed=request.seed,
            backend=request.backend,
        )
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/optimize")
def optimize(request: OptimizeRequest) -> dict[str, Any]:
    candidates = [item.model_dump() for item in request.candidates]
    if request.max_picks > len(candidates):
        raise HTTPException(status_code=422, detail="max_picks cannot exceed candidate count")
    ids = [str(c["id"]) for c in candidates]
    if len(set(ids)) != len(ids):
        raise HTTPException(status_code=422, detail="candidate IDs must be unique")
    # Keep classical portfolio optimization within the same single-job budget
    # as state-vector and QAOA work on the small Render instance.
    if not QUANTUM_SLOT.acquire(blocking=False):
        raise HTTPException(status_code=429, detail="Quantum/optimization engine is busy; retry shortly")
    try:
        qubo, offset = build_qubo(
            candidates,
            max_picks=request.max_picks,
            risk_aversion=request.risk_aversion,
        )
        annealed = simulated_annealing(
            qubo, offset, ids, request.max_picks,
            reads=request.reads, sweeps=request.sweeps, seed=request.seed,
        )
        exact = None
        if len(candidates) <= 18:
            exact = exact_solve(qubo, offset, ids, request.max_picks)
        return {
            "mode": "research-paper-only",
            "candidate_count": len(candidates),
            "required_picks": request.max_picks,
            "qubo_variables": len(ids),
            "exact": exact,
            "classical_simulated_annealing": annealed,
            "same_solution": bool(exact and exact["selected"] == annealed["selected"]),
            "notice": (
                "This optimizes supplied estimates only. It does not predict matches, "
                "verify data rights, fetch odds, or place bets. No QPU was contacted."
            ),
        }
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        QUANTUM_SLOT.release()


@app.post("/api/evaluate")
def evaluate(request: EvaluationRequest) -> dict[str, Any]:
    """Validate pre-match snapshots and score settled historical forecasts."""
    parsed = []
    try:
        for index, row in enumerate(request.rows):
            candidate = Candidate(**row)
            candidate.validate()
            parsed.append(candidate)
    except (TypeError, ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid row {len(parsed) + 1}: {exc}",
        ) from exc

    settled = sum(item.outcome is not None for item in parsed)
    response: dict[str, Any] = {
        "mode": "research-paper-only",
        "rows_received": len(parsed),
        "settled_rows": settled,
        "unsettled_rows": len(parsed) - settled,
        "metrics": metrics(parsed) if settled else None,
        "candidates": [
            {
                "event_id": item.event_id,
                "sport": item.sport,
                "market": item.market,
                "selection": item.selection,
                "odds": item.odds,
                "model_probability": item.probability,
                "fair_odds": round(item.fair_odds, 4),
                "raw_ev": round(item.ev, 6),
                "conservative_probability": round(item.conservative_probability, 6),
                "conservative_ev": round(item.conservative_ev, 6),
                "eligible_by_conservative_ev": item.conservative_ev > 0,
            }
            for item in parsed
        ],
        "notice": (
            "Historical metrics are descriptive, not proof of predictive edge. "
            "Snapshots at or after event start are rejected. No data is fetched "
            "and no bets are placed."
        ),
    }
    return response


@app.head("/")
def dashboard_head() -> Response:
    """Return a successful empty response for platform HEAD health probes."""
    return Response(status_code=200)


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MFQ Quantum Lab</title><style>
:root{color-scheme:dark}body{font:15px system-ui;margin:0;background:#101522;color:#edf2fa}
main{max-width:900px;margin:32px auto;padding:0 18px}h1{margin-bottom:4px}
p,small{color:#aab8ca}.panel{background:#192235;border:1px solid #2b3b55;border-radius:12px;padding:16px;margin:16px 0}
textarea{width:100%;min-height:230px;box-sizing:border-box;background:#0d1421;color:#e8f0fb;border:1px solid #344763;border-radius:8px;padding:12px;font:13px ui-monospace,monospace}
button{background:#8bb7ff;color:#081321;border:0;border-radius:8px;padding:11px 18px;font-weight:700}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#0d1421;padding:14px;border-radius:8px}
.tag{display:inline-block;border:1px solid #59708d;border-radius:20px;padding:4px 9px;margin:4px 5px 4px 0;font-size:12px}
</style></head><body><main>
<h1>MFQ Quantum Lab</h1><p>Изолированная исследовательская лаборатория оптимизации портфеля.</p>
<div class="panel"><span class="tag">QUBO</span><span class="tag">Classical exact</span><span class="tag">Simulated annealing</span><span class="tag">QPU disabled</span>
<p>Вставьте проверенные оценки EV, дисперсии и корреляций. Лаборатория сравнит классические методы на одной задаче.</p>
<textarea id="payload">{
  "max_picks": 2,
  "candidates": [
    {"id":"candidate-A","ev":0.08,"variance":0.15,"correlations":{"candidate-B":0.75}},
    {"id":"candidate-B","ev":0.10,"variance":0.20,"correlations":{"candidate-A":0.75}},
    {"id":"candidate-C","ev":0.06,"variance":0.10,"correlations":{}}
  ]
}</textarea><p><button onclick="run()">Запустить сравнение</button></p><pre id="result">Ожидаю входные данные…</pre></div>
<div class="panel"><b>Ограничения</b><p>Не предсказывает матчи и не получает коэффициенты. Не отправляет ставки. Не использует квантовое оборудование и не запускает платные QPU-задачи. Результат зависит от качества входных оценок.</p></div>
<script>
async function run(){const out=document.getElementById('result');out.textContent='Вычисление…';try{
const body=JSON.parse(document.getElementById('payload').value);
const r=await fetch('/api/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
const data=await r.json();out.textContent=JSON.stringify(data,null,2);
}catch(e){out.textContent='Ошибка: '+e.message}}
</script></main></body></html>"""


if __name__ == "__main__":
    import os
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
