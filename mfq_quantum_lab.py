"""Isolated MFQ Quantum Lab API and lightweight dashboard.

Research/paper-only service. It never fetches odds, predicts matches, or places bets.
All candidate EV/variance/correlation inputs must be supplied by the operator.
No quantum hardware calls are exposed by this service.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT / "research" / "match-factor-quantum"
DATA_HUB = ROOT / "research" / "data-hub"
sys.path.insert(0, str(RESEARCH))
sys.path.insert(0, str(DATA_HUB))

from quantum_optimizer import (  # noqa: E402
    build_qubo,
    exact_solve,
    simulated_annealing,
)
from engine import Candidate, metrics  # noqa: E402
from scan_sources import scan_all  # noqa: E402
from read_adapters import (  # noqa: E402
    UpstreamError, game_data, schedule, scores,
    SPORTSCORE_ATTRIBUTION, sportscore_fixtures, sportscore_match,
    sportscore_matches, sportscore_standings,
)

app = FastAPI(
    title="MFQ Quantum Lab",
    version="0.1.0",
    description=(
        "Isolated research lab for QUBO portfolio optimization. "
        "Classical exact and simulated-annealing baselines only; no live betting."
    ),
)


class CandidateInput(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    ev: float = Field(gt=0, le=5)
    variance: float = Field(default=0.0, ge=0, le=10)
    correlations: dict[str, float] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(min_length=1, max_length=5000)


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
    try:
        return {"source": "NHL public web API", "mode": "read-only-transient", "data": schedule(day)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/nhl/scores/{day}")
def read_nhl_scores(day: str) -> dict[str, Any]:
    """Fetch one NHL scores date transiently; no raw payload is persisted."""
    try:
        return {"source": "NHL public web API", "mode": "read-only-transient", "data": scores(day)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/nhl/game/{game_id}/{kind}")
def read_nhl_game(game_id: int, kind: str) -> dict[str, Any]:
    """Fetch a single NHL boxscore, play-by-play or landing page in memory."""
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


@app.get("/api/read/sportscore/matches")
def read_sportscore_matches(sport: str = "football", limit: int = 20) -> dict[str, Any]:
    try:
        return {"source": "SportScore", "attribution": SPORTSCORE_ATTRIBUTION,
                "mode": "read-only-transient", "data": sportscore_matches(sport, limit)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/sportscore/fixtures/{day}")
def read_sportscore_fixtures(day: str, sport: str = "football", limit: int = 50) -> dict[str, Any]:
    try:
        return {"source": "SportScore", "attribution": SPORTSCORE_ATTRIBUTION,
                "mode": "read-only-transient", "data": sportscore_fixtures(sport, day, limit)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/sportscore/standings/{sport}/{slug}")
def read_sportscore_standings(sport: str, slug: str) -> dict[str, Any]:
    try:
        return {"source": "SportScore", "attribution": SPORTSCORE_ATTRIBUTION,
                "mode": "read-only-transient", "data": sportscore_standings(sport, slug)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/read/sportscore/match/{sport}/{slug}")
def read_sportscore_match(sport: str, slug: str) -> dict[str, Any]:
    try:
        return {"source": "SportScore", "attribution": SPORTSCORE_ATTRIBUTION,
                "mode": "read-only-transient", "data": sportscore_match(sport, slug)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except UpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/status")
def status() -> dict[str, Any]:
    return {
        "name": "MFQ Quantum Lab",
        "version": app.version,
        "portfolio_optimizer": "QUBO",
        "backends": ["classical_exact", "classical_simulated_annealing"],
        "hardware_qpu": "disabled",
        "live_betting": "disabled",
        "prediction_engine": "not included; inputs are supplied by the operator",
        "limits": {"max_candidates": 30, "exact_solver_candidates": 18,
                   "max_picks": 18, "max_reads": 50, "max_sweeps": 2000},
    }


@app.post("/api/optimize")
def optimize(request: OptimizeRequest) -> dict[str, Any]:
    candidates = [item.model_dump() for item in request.candidates]
    if request.max_picks > len(candidates):
        raise HTTPException(status_code=422, detail="max_picks cannot exceed candidate count")
    ids = [str(c["id"]) for c in candidates]
    if len(set(ids)) != len(ids):
        raise HTTPException(status_code=422, detail="candidate IDs must be unique")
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
