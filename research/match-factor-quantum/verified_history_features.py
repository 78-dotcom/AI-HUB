"""Last-20 features built only from explicit primary/control QC-verified history.

Raw rows and legacy two-owner views without role assignments and current QC
metadata are never promoted into verified history. Missing games are not imputed.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any

from provenance_contract import ProvenanceContractError, validate_primary_control_qc

SPORT_ALIASES = {
    "FOOTBALL": {"FOOTBALL", "MAJOR_FOOTBALL", "SOCCER"},
    "AMERICAN_FOOTBALL": {"AMERICAN_FOOTBALL", "AMERICAN_FOOTBALL_NFL_NCAA", "NFL", "NCAA_FOOTBALL"},
    "MLB": {"MLB", "BASEBALL"},
}


def _normalize_sport_label(value: Any) -> str:
    label = str(value or "").strip().upper()
    for canonical, aliases in SPORT_ALIASES.items():
        if label in aliases:
            return canonical
    return label


def _utc(value: Any) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("collected_at_utc must include timezone")
    return parsed.astimezone(timezone.utc)


def verified_history_rows(rows: list[dict[str, Any]], sport: str, cutoff_utc: str) -> list[dict[str, Any]]:
    """Return only server-produced rows with a valid primary/control pair and QC audit.

    Raw per-source observations are deliberately not assembled into a verified
    pair here. The database role-aware view must supply the explicit primary,
    control, rights and QC fields.
    """
    cutoff = _utc(cutoff_utc)
    sport_key = _normalize_sport_label(sport)
    groups: dict[tuple[str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)

    for row in rows:
        if not isinstance(row, dict):
            continue
        if _normalize_sport_label(row.get("sport")) != sport_key:
            continue
        if row.get("prediction_eligible") is not False:
            continue
        event_key = str(row.get("canonical_event_key") or "").strip()
        entity_key = str(row.get("canonical_entity_key") or "").strip()
        if not event_key or not entity_key:
            continue
        try:
            provenance = validate_primary_control_qc(row, cutoff)
            captured = _utc(row.get("latest_collected_at_utc"))
            match_day = date.fromisoformat(str(row.get("match_date"))[:10])
        except (ProvenanceContractError, TypeError, ValueError):
            continue
        if captured >= cutoff or match_day >= cutoff.date():
            continue
        required_fields = (
            "sport", "competition", "match_date", "entity_type", "entity_name",
            "opponent_name", "result", "score", "canonical_event_key",
            "canonical_entity_key",
        )
        if any(not str(row.get(field) or "").strip() for field in required_fields):
            continue
        allowed_entity_types = {"player", "athlete", "individual"} if sport_key == "TENNIS" else {"team"}
        if str(row.get("entity_type") or "").strip().lower() not in allowed_entity_types:
            continue
        # Surface is a material tennis condition. The role-aware SQL view must
        # expose it before tennis history can be used.
        if sport_key == "TENNIS" and not str(row.get("venue_or_surface") or "").strip():
            continue
        groups[(event_key, entity_key)].append((row, provenance))

    verified: list[dict[str, Any]] = []
    for (event_key, entity_key), candidates in groups.items():
        # The database view should return exactly one aggregated row for each
        # event/entity pair. Duplicate rows are ambiguous and fail closed.
        if len(candidates) != 1:
            continue
        selected, provenance = candidates[0]
        item = dict(selected)
        item.update(provenance)
        item["canonical_event_key"] = event_key
        item["canonical_entity_key"] = entity_key
        verified.append(item)

    return verified

def _normalize_football_team(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    aliases = {
        "1 fc heidenheim 1846": "heidenheim",
        "heidenheim": "heidenheim",
        "vfl wolfsburg": "wolfsburg",
        "wolfsburg": "wolfsburg",
        "1 fc union berlin": "union berlin",
        "fc union berlin": "union berlin",
        "union berlin": "union berlin",
        "fc st pauli 1910": "st pauli",
        "fc st pauli": "st pauli",
        "st pauli": "st pauli",
        "sc freiburg": "freiburg",
        "freiburg": "freiburg",
        "1 fsv mainz 05": "mainz",
        "mainz 05": "mainz",
        "mainz": "mainz",
        "sv werder bremen": "werder bremen",
        "werder bremen": "werder bremen",
        "1 fc koln": "koln",
        "fc koln": "koln",
        "koln": "koln",
        "bayer 04 leverkusen": "bayer leverkusen",
        "bayer leverkusen": "bayer leverkusen",
        "borussia m gladbach": "borussia monchengladbach",
        "borussia monchengladbach": "borussia monchengladbach",
        "fc bayern munchen": "bayern munchen",
        "bayern munchen": "bayern munchen",
        "bayern munich": "bayern munchen",
        "fc augsburg": "augsburg",
        "augsburg": "augsburg",
        "tsg 1899 hoffenheim": "tsg hoffenheim",
        "tsg hoffenheim": "tsg hoffenheim",
        "borussia dortmund": "borussia dortmund",
        "dortmund": "borussia dortmund",
        "eintracht frankfurt": "eintracht frankfurt",
        "frankfurt": "eintracht frankfurt",
        "hamburger sv": "hamburger sv",
        "hamburg": "hamburger sv",
        "hsv": "hamburger sv",
        "rb leipzig": "rb leipzig",
        "leipzig": "rb leipzig",
        "vfb stuttgart": "vfb stuttgart",
        "stuttgart": "vfb stuttgart",
    }
    return aliases.get(text, text)


def build_last20_verified_score_features(
    rows: list[dict[str, Any]], sport: str, entity_name: str,
    before_utc: str, n: int = 20,
) -> dict[str, Any]:
    """Build a score-only last-20 window from primary/control QC-verified rows."""
    if n < 1:
        raise ValueError("n must be >= 1")
    cutoff = _utc(before_utc)
    sport_key = _normalize_sport_label(sport)
    target = _normalize_football_team(entity_name)
    selected: list[tuple[dict[str, Any], dict[str, Any]]] = []

    if sport_key == "FOOTBALL":
        for row in rows:
            if not isinstance(row, dict) or row.get("prediction_eligible") is not False:
                continue
            if _normalize_sport_label(row.get("sport")) != "FOOTBALL":
                continue
            if str(row.get("entity_type", "")).lower() != "team":
                continue
            if _normalize_football_team(row.get("entity_name")) != target:
                continue
            try:
                provenance = validate_primary_control_qc(row, cutoff)
                captured = _utc(row.get("latest_collected_at_utc"))
                match_day = date.fromisoformat(str(row.get("match_date"))[:10])
            except (ProvenanceContractError, TypeError, ValueError):
                continue
            if captured >= cutoff or match_day >= cutoff.date():
                continue
            if not all(str(row.get(field) or "").strip() for field in (
                "competition", "season", "entity_name", "opponent_name", "result",
                "score", "canonical_event_key", "canonical_entity_key",
            )):
                continue
            selected.append((row, provenance))

    selected.sort(key=lambda pair: (
        str(pair[0].get("match_date")), str(pair[0].get("canonical_event_key"))
    ))
    games = selected[-n:]
    wins = sum(str(r.get("result", "")).upper() in {"W", "WIN", "WON"} for r, _ in games)
    draws = sum(str(r.get("result", "")).upper() in {"D", "DRAW", "TIE"} for r, _ in games)
    losses = sum(str(r.get("result", "")).upper() in {"L", "LOSS", "LOST"} for r, _ in games)
    scores = []
    for row, _ in games:
        match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*", str(row.get("score", "")))
        if match:
            scores.append((int(match.group(1)), int(match.group(2))))

    count = len(games)
    return {
        "sport": sport_key,
        "entity_name": entity_name,
        "before_utc": cutoff.isoformat(),
        "lookback": n,
        "sample_size": count,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "win_rate": round(wins / count, 4) if count else None,
        "mean_score_for": round(sum(x[0] for x in scores) / len(scores), 3) if scores else None,
        "mean_score_against": round(sum(x[1] for x in scores) / len(scores), 3) if scores else None,
        "score_sample_size": len(scores),
        "competition_scope": sorted({str(r.get("competition")) for r, _ in games}),
        "season_scope": sorted({str(r.get("season")) for r, _ in games}),
        "last_games": [{
            "date": str(row["match_date"]),
            "opponent": row["opponent_name"],
            "result": row["result"],
            "score": row["score"],
            "competition": row["competition"],
            "season": row["season"],
            "primary_source_id": provenance["primary_source_id"],
            "control_source_id": provenance["control_source_id"],
            "primary_upstream_owner_id": provenance["primary_upstream_owner_id"],
            "control_upstream_owner_id": provenance["control_upstream_owner_id"],
            "primary_dependency_key": provenance["primary_dependency_key"],
            "control_dependency_key": provenance["control_dependency_key"],
            "qc_audit_id": provenance["qc_audit_id"],
            "qc_policy_version": provenance["qc_policy_version"],
            "qc_sample_size": row["qc_sample_size"],
            "qc_match_count": row["qc_match_count"],
            "qc_discrepancy_count": row["qc_discrepancy_count"],
            "qc_unresolved_material_discrepancies": row["qc_unresolved_material_discrepancies"],
            "opponent_strength": row.get("opponent_strength"),
            "stats": row.get("stats") or {},
            "lineup_context": row.get("lineup_context") or {},
            "lineups_verified": False,
            "xg_available": False,
            "shots_available": False,
        } for row, provenance in games],
        "data_warning": (
            "Fewer than requested primary/control QC-verified completed matches; no missing games were imputed. "
            if count < n else ""
        ) + "Score-only history is not a complete performance model: opponent strength on match date, "
            "verified lineups/absences, xG, shots and player metrics are unavailable.",
        "context_gaps": [
            "opponent_strength_on_match_date",
            "verified_lineups_and_absences",
            "confirmed_starting_goalie_for_hockey",
            "sport_specific_metrics_where_applicable",
        ],
        "verification_rule": "exactly one primary plus one independent control with distinct dependency lineage, current rights and passing QC",
        "history_source": "server-verified primary/control dependency-lineage QC history",
        "most_recent_verified_match_date": str(games[-1][0]["match_date"]) if games else None,
        "current_form_complete": False,
        "scope_warning": (
            "Score-only history does not contain opponent-strength, xG, shots, player metrics "
            "or verified lineups; it remains research-only."
        ),
        "prediction_eligible": False,
    }

def choose_freshest_verified_history(
    verified_entity_result: dict[str, Any], verified_score_result: dict[str, Any]
) -> dict[str, Any]:
    """Choose the verified source whose sample ends latest before the cutoff."""
    def latest_match_date(features: dict[str, Any]) -> str:
        dates = [str(game.get("date") or "") for game in features.get("last_games", [])]
        return max(dates) if dates else ""

    score_latest = latest_match_date(verified_score_result)
    entity_latest = latest_match_date(verified_entity_result)
    if score_latest and score_latest >= entity_latest:
        selected = dict(verified_score_result)
        selected["history_source"] = "verified_score_history"
        return selected
    if entity_latest:
        selected = dict(verified_entity_result)
        selected["history_source"] = "verified_entity_match_history"
        return selected
    selected = dict(verified_entity_result)
    selected["history_source"] = "none"
    return selected


def build_last20_entity_features(
    rows: list[dict[str, Any]], sport: str, entity_name: str, before_utc: str, n: int = 20,
) -> dict[str, Any]:
    """Build entity form only from server-verified primary/control QC history."""
    if n < 1:
        raise ValueError("n must be >= 1")
    verified = verified_history_rows(rows, sport, before_utc)
    if _normalize_sport_label(sport) == "FOOTBALL":
        entity = _normalize_football_team(entity_name)
        selected = [
            r for r in verified
            if _normalize_football_team(r.get("entity_name")) == entity
        ]
    else:
        entity = entity_name.strip().casefold()
        selected = [
            r for r in verified
            if str(r.get("entity_name", "")).strip().casefold() == entity
        ]
    selected.sort(key=lambda r: (str(r.get("match_date")), str(r.get("canonical_event_key"))))
    games = selected[-n:]

    wins = sum(str(r.get("result", "")).upper() in {"W", "WIN", "WON"} for r in games)
    draws = sum(str(r.get("result", "")).upper() in {"D", "DRAW", "TIE"} for r in games)
    losses = sum(str(r.get("result", "")).upper() in {"L", "LOSS", "LOST"} for r in games)
    scores = []
    for row in games:
        match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*", str(row.get("score", "")))
        if match:
            scores.append((int(match.group(1)), int(match.group(2))))

    count = len(games)
    return {
        "sport": _normalize_sport_label(sport),
        "entity_name": entity_name,
        "before_utc": _utc(before_utc).isoformat(),
        "lookback": n,
        "sample_size": count,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "win_rate": round(wins / count, 4) if count else None,
        "mean_score_for": round(sum(x[0] for x in scores) / len(scores), 3) if scores else None,
        "mean_score_against": round(sum(x[1] for x in scores) / len(scores), 3) if scores else None,
        "score_sample_size": len(scores),
        "last_games": [{
            "date": str(r["match_date"]),
            "opponent": r["opponent_name"],
            "result": r["result"],
            "score": r["score"],
            "competition": r["competition"],
            "venue_or_surface": r.get("venue_or_surface"),
            "independent_owner_count": r["independent_owner_count"],
            "primary_source_id": r["primary_source_id"],
            "control_source_id": r["control_source_id"],
            "primary_upstream_owner_id": r["primary_upstream_owner_id"],
            "control_upstream_owner_id": r["control_upstream_owner_id"],
            "primary_dependency_key": r["primary_dependency_key"],
            "control_dependency_key": r["control_dependency_key"],
            "qc_audit_id": r["qc_audit_id"],
            "qc_policy_version": r["qc_policy_version"],
            "qc_sample_size": r["qc_sample_size"],
            "qc_match_count": r["qc_match_count"],
            "qc_discrepancy_count": r["qc_discrepancy_count"],
            "qc_unresolved_material_discrepancies": r["qc_unresolved_material_discrepancies"],
            "stats": r.get("stats") or {},
            "lineup_context": r.get("lineup_context") or {},
            "opponent_strength": r.get("opponent_strength"),
            "lineups_verified": False,
        } for r in games],
        "data_warning": (
            "Fewer than requested primary/control QC-verified completed matches; no missing games were imputed. "
            if count < n else ""
        ) + "History context is incomplete: opponent strength on match date, verified lineups/absences, "
            "and sport-specific performance metrics are not fully verified.",
        "context_gaps": [
            "opponent_strength_on_match_date",
            "verified_lineups_and_absences",
            "confirmed_starting_goalie_for_hockey",
            "sport_specific_metrics_where_applicable",
        ],
        "current_form_complete": False,
        "verification_rule": "exactly one primary plus one independent control with distinct dependency lineage, current rights and passing QC",
        "prediction_eligible": False,
    }
