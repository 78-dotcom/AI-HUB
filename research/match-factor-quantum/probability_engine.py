"""Bounded sport-specific Monte Carlo probability API.

Conditional probability models currently exist for NHL, KHL, football, NBA
and tennis only. NFL, volleyball and MLB are accepted by the broader Match-Factor
research/portfolio layers but remain blocked here until their sport-specific
distributions and out-of-sample calibration are implemented.
The endpoint uses operator-supplied pre-match parameters; it does not collect
sports data or infer missing rates/serve statistics.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from monte_carlo import simulate as simulate_low_scoring
from sport_models import simulate_nba, simulate_tennis

SPORTS = ("NHL", "KHL", "FOOTBALL", "NBA", "TENNIS")


class ProbabilityRequest(BaseModel):
    sport: str = Field(pattern=r"^(NHL|KHL|FOOTBALL|NBA|TENNIS)$")
    event_id: str = Field(min_length=1, max_length=120)
    event_start_utc: datetime
    captured_at_utc: datetime
    home_rate: float | None = Field(default=None, gt=0, le=10)
    away_rate: float | None = Field(default=None, gt=0, le=10)
    home_mean: float | None = Field(default=None, gt=0, le=200)
    away_mean: float | None = Field(default=None, gt=0, le=200)
    home_sd: float = Field(default=12.0, gt=0, le=40)
    away_sd: float = Field(default=12.0, gt=0, le=40)
    player1_serve_point_win: float | None = Field(default=None, gt=0.01, lt=0.99)
    player2_serve_point_win: float | None = Field(default=None, gt=0.01, lt=0.99)
    best_of: Literal[3, 5] = 3
    iterations: int = Field(default=20000, ge=1000, le=50000)
    seed: int = Field(default=7802, ge=0, le=2**31 - 1)

    @model_validator(mode="after")
    def validate_inputs(self):
        if self.event_start_utc.tzinfo is None or self.captured_at_utc.tzinfo is None:
            raise ValueError("event_start_utc and captured_at_utc must include timezone")
        if self.captured_at_utc >= self.event_start_utc:
            raise ValueError("snapshot must be captured strictly before event start")
        if self.sport in ("NHL", "KHL", "FOOTBALL"):
            if self.home_rate is None or self.away_rate is None:
                raise ValueError("home_rate and away_rate are required for NHL/KHL/FOOTBALL")
        elif self.sport == "NBA":
            if self.home_mean is None or self.away_mean is None:
                raise ValueError("home_mean and away_mean are required for NBA")
        elif self.sport == "TENNIS":
            if self.player1_serve_point_win is None or self.player2_serve_point_win is None:
                raise ValueError("both serve-point probabilities are required for TENNIS")
            if self.best_of not in (3, 5):
                raise ValueError("best_of must be 3 or 5")
        return self


def calculate_probability(request: ProbabilityRequest) -> dict[str, Any]:
    common = {
        "sport": request.sport,
        "event_id": request.event_id,
        "event_start_utc": request.event_start_utc.isoformat(),
        "captured_at_utc": request.captured_at_utc.isoformat(),
        "iterations": request.iterations,
        "seed": request.seed,
    }
    if request.sport in ("NHL", "KHL", "FOOTBALL"):
        result = simulate_low_scoring(
            request.home_rate, request.away_rate,
            iterations=request.iterations, seed=request.seed,
        )
        result["inputs"] = {"home_rate": request.home_rate, "away_rate": request.away_rate}
        result["model"] = "independent Poisson score Monte Carlo"
    elif request.sport == "NBA":
        result = simulate_nba(
            request.home_mean, request.away_mean,
            request.home_sd, request.away_sd,
            iterations=request.iterations, seed=request.seed,
        )
        result["inputs"] = {
            "home_mean": request.home_mean, "away_mean": request.away_mean,
            "home_sd": request.home_sd, "away_sd": request.away_sd,
        }
        result["model"] = "normal-score Monte Carlo approximation"
    else:
        result = simulate_tennis(
            request.player1_serve_point_win, request.player2_serve_point_win,
            best_of=request.best_of, iterations=request.iterations, seed=request.seed,
        )
        result["model"] = "point-level serve Monte Carlo"
    result.update(common)
    result["probability_source"] = "sport-specific simulation from supplied parameters"
    result["warning"] = (
        "This is a conditional simulation, not an automatically data-fed forecast. "
        "Rates, expected scores and serve-point inputs must come from verified "
        "pre-match data. Model calibration and out-of-sample validation are required."
    )
    return result


def create_probability_router(slot) -> APIRouter:
    router = APIRouter()

    @router.post("/api/classical/probability")
    def classical_probability(request: ProbabilityRequest) -> dict[str, Any]:
        if not slot.acquire(blocking=False):
            raise HTTPException(status_code=429, detail="Simulation engine is busy; retry shortly")
        try:
            return calculate_probability(request)
        except (ValueError, ArithmeticError, KeyError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        finally:
            slot.release()

    return router
