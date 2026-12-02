from pathlib import Path
import sys

import pytest
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "match-factor-quantum"))

from sports_intelligence import SportsIntelligenceRequest, build_recommendations  # noqa: E402


def test_recommendations_are_limited_to_primary_plus_two_backups():
    rows = [
        {"id": "p3", "solver_votes": 2, "conservative_ev": 0.12, "upset_risk_100": 20},
        {"id": "p1", "solver_votes": 3, "conservative_ev": 0.08, "upset_risk_100": 30},
        {"id": "p2", "solver_votes": 2, "conservative_ev": 0.10, "upset_risk_100": 25},
        {"id": "p4", "solver_votes": 1, "conservative_ev": 0.40, "upset_risk_100": 10},
    ]
    result = build_recommendations({"status": "ANALYZED", "portfolio": rows})

    assert result["primary"]["id"] == "p1"
    assert [row["id"] for row in result["backups"]] == ["p3", "p2"]
    assert len(result["backups"]) == 2
    assert result["no_bet"] is False


def test_no_bet_has_no_primary_or_backups():
    result = build_recommendations({
        "status": "NO_BET",
        "reason": "No candidate passed the evidence and value gates.",
    })

    assert result["primary"] is None
    assert result["backups"] == []
    assert result["no_bet"] is True


def test_public_selector_rejects_more_than_three_picks():
    candidate = {
        "id": "nba-1",
        "sport": "NBA",
        "event_id": "event-1",
        "event_start_utc": "2027-01-01T20:00:00Z",
        "captured_at_utc": "2027-01-01T18:00:00Z",
        "market": "moneyline",
        "selection": "home",
        "odds": 1.8,
        "classical_probability": 0.62,
    }
    with pytest.raises(ValidationError):
        SportsIntelligenceRequest.model_validate({
            "candidates": [candidate],
            "max_picks": 4,
        })
