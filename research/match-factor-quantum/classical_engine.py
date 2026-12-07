"""Transparent six-factor Match-Factor classical scoring layer.

Scores evidence quality and pre-match conditions; it does NOT convert a
heuristic score into a probability. Probability calibration remains a separate,
historically validated model responsibility.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator, model_validator

FACTOR_WEIGHTS = {
    "statistics_form": 25,
    "lineups_injuries": 20,
    "tactics_opponent": 15,
    "motivation_psychology": 20,
    "fatigue_schedule": 10,
    "odds_movement": 10,
}
SPORTS = ("NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB")


class EvidenceSourceRef(BaseModel):
    source_id: UUID
    upstream_owner_id: UUID
    captured_at_utc: datetime
    url: str = Field(min_length=12, max_length=2000)

    @model_validator(mode="after")
    def validate_capture_time(self):
        if self.captured_at_utc.tzinfo is None:
            raise ValueError("evidence capture timestamp must include timezone")
        return self

    @field_validator("url")
    @classmethod
    def validate_https_url(cls, value: str) -> str:
        parsed = urlsplit(value.strip())
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("evidence source URL must be HTTPS without embedded credentials")
        return value.strip()


class FactorScores(BaseModel):
    statistics_form: float = Field(ge=0, le=10)
    lineups_injuries: float = Field(ge=0, le=10)
    tactics_opponent: float = Field(ge=0, le=10)
    motivation_psychology: float = Field(ge=0, le=10)
    fatigue_schedule: float = Field(ge=0, le=10)
    odds_movement: float = Field(ge=0, le=10)


class UpsetScenario(BaseModel):
    opponent_scoring_routes: float = Field(ge=0, le=10)
    favorite_reaction_after_conceding: float = Field(ge=0, le=10)
    counterattack_vulnerability: float = Field(ge=0, le=10)
    substitutions_depth: float = Field(ge=0, le=10)
    favorite_not_scoring_first_risk: float = Field(ge=0, le=10)


class ClassicalCandidate(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    sport: str = Field(pattern=r"^(NHL|NBA|KHL|FOOTBALL|TENNIS|AMERICAN_FOOTBALL|VOLLEYBALL|MLB)$")
    event_id: str = Field(min_length=1, max_length=120)
    event_start_utc: datetime
    captured_at_utc: datetime
    factors: FactorScores
    upset_scenario: UpsetScenario
    evidence_refs: dict[str, list[EvidenceSourceRef]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_prematch_snapshot(self):
        if self.event_start_utc.tzinfo is None or self.captured_at_utc.tzinfo is None:
            raise ValueError("event_start_utc and captured_at_utc must include timezone")
        if self.captured_at_utc >= self.event_start_utc:
            raise ValueError("snapshot must be captured strictly before event start")
        for references in self.evidence_refs.values():
            for reference in references:
                if reference.captured_at_utc > self.captured_at_utc:
                    raise ValueError("evidence source capture cannot postdate the candidate snapshot")
        return self


def _valid_evidence_pair(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 2:
        return False
    source_ids = set()
    owner_ids = set()
    for reference in value:
        source_id = getattr(reference, "source_id", None)
        owner_id = getattr(reference, "upstream_owner_id", None)
        url = str(getattr(reference, "url", "")).strip()
        try:
            parsed = urlsplit(url)
        except ValueError:
            return False
        captured_at = getattr(reference, "captured_at_utc", None)
        if not source_id or not owner_id or captured_at is None or captured_at.tzinfo is None:
            return False
        if parsed.scheme != "https" or not parsed.hostname:
            return False
        if parsed.username or parsed.password:
            return False
        source_ids.add(str(source_id))
        owner_ids.add(str(owner_id))
    return len(source_ids) == 2 and len(owner_ids) == 2

def score_candidate(candidate: ClassicalCandidate) -> dict[str, Any]:
    factors = candidate.factors.model_dump()
    score = sum(factors[name] * weight for name, weight in FACTOR_WEIGHTS.items()) / 10.0

    scenario = candidate.upset_scenario
    # Higher values mean greater upset danger. Resilience and bench depth are
    # inverted because stronger recovery/depth reduce the risk.
    risk_components = {
        "opponent_scoring_routes": scenario.opponent_scoring_routes,
        "weak_reaction_after_conceding": 10.0 - scenario.favorite_reaction_after_conceding,
        "counterattack_vulnerability": scenario.counterattack_vulnerability,
        "weak_substitution_depth": 10.0 - scenario.substitutions_depth,
        "favorite_not_scoring_first_risk": scenario.favorite_not_scoring_first_risk,
    }
    upset_risk = sum(risk_components.values()) / len(risk_components) * 10.0
    missing_evidence = sorted(
        name for name in FACTOR_WEIGHTS
        if not _valid_evidence_pair(candidate.evidence_refs.get(name))
    )
    return {
        "id": candidate.id,
        "sport": candidate.sport,
        "event_id": candidate.event_id,
        "event_start_utc": candidate.event_start_utc.isoformat(),
        "captured_at_utc": candidate.captured_at_utc.isoformat(),
        "classical_score_100": round(score, 2),
        "factor_weights": FACTOR_WEIGHTS,
        "factor_scores": factors,
        "upset_risk_100": round(upset_risk, 2),
        "upset_risk_level": "HIGH" if upset_risk >= 60 else "MODERATE" if upset_risk >= 35 else "LOW",
        "upset_scenario_components": {k: round(v, 2) for k, v in risk_components.items()},
        "evidence_complete": not missing_evidence,
        "missing_evidence": missing_evidence,
        "evidence_refs": candidate.evidence_refs,
        "probability": None,
        "probability_note": (
            "A 0-100 diagnostic score is not a win probability. Supply a separately "
            "calibrated sport/market probability to the hybrid optimizer."
        ),
    }


class ClassicalScoreRequest(BaseModel):
    candidates: list[ClassicalCandidate] = Field(min_length=1, max_length=30)


def create_classical_router() -> APIRouter:
    router = APIRouter()

    @router.post("/api/classical/score")
    def classical_score(request: ClassicalScoreRequest) -> dict[str, Any]:
        ids = [candidate.id for candidate in request.candidates]
        if len(set(ids)) != len(ids):
            from fastapi import HTTPException
            raise HTTPException(status_code=422, detail="Candidate IDs must be unique")
        results = [score_candidate(candidate) for candidate in request.candidates]
        return {
            "mode": "classical_six_factor",
            "status": "SCORED",
            "candidate_count": len(results),
            "sports_coverage": {
                sport: sum(item["sport"] == sport for item in results)
                for sport in SPORTS
            },
            "candidates": results,
            "probability_generation": "disabled_without_calibrated_historical_model",
            "notice": (
                "Operator-supplied evidence ratings are scored transparently. "
                "No missing facts are inferred; incomplete evidence is flagged. "
                "This endpoint does not fetch live sports data or produce betting probabilities."
            ),
        }

    return router
