"""Last-20 features built only from independently corroborated history rows.

A history group is admitted only when at least two distinct, enabled upstream
owners have verified provenance and agree on its canonical event/entity, date,
competition, participants, result and score. Unverified rows are ignored,
never imputed.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any

AGREEMENT_FIELDS = (
    "sport", "competition", "match_date", "entity_type", "entity_name",
    "opponent_name", "result", "score", "venue_or_surface",
)


def _utc(value: Any) -> datetime:
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("collected_at_utc must include timezone")
    return parsed.astimezone(timezone.utc)


def _field_signature(row: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(row.get(field) or "").strip() for field in AGREEMENT_FIELDS)


def verified_history_rows(rows: list[dict[str, Any]], sport: str, cutoff_utc: str) -> list[dict[str, Any]]:
    """Return one row per canonical entity-match group after 1+1 verification."""
    cutoff = _utc(cutoff_utc)
    sport_key = sport.strip().upper()
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for row in rows:
        if str(row.get("sport", "")).upper() != sport_key:
            continue
        if row.get("prediction_eligible") is not False:
            continue
        event_key = str(row.get("canonical_event_key") or "").strip()
        entity_key = str(row.get("canonical_entity_key") or "").strip()
        owner = str(row.get("owner_key") or "").strip()
        upstream_owner_id = str(row.get("upstream_owner_id") or "").strip()
        verification_basis = str(row.get("verification_basis") or "").strip()
        source_id = str(row.get("source_id") or "").strip()
        source_url = str(row.get("source_url") or "").strip()
        # Disabled sources and incomplete ownership provenance must never
        # corroborate a match, even if their rows happen to agree.
        if row.get("source_enabled") is not True:
            continue
        if not (event_key and entity_key and owner and upstream_owner_id
                and verification_basis and source_id and source_url):
            continue
        try:
            captured = _utc(row.get("collected_at_utc"))
            match_day = date.fromisoformat(str(row.get("match_date"))[:10])
        except (TypeError, ValueError):
            continue
        if captured >= cutoff or match_day >= cutoff.date():
            continue
        required_fields = AGREEMENT_FIELDS[:-1]
        if any(not str(row.get(field) or "").strip() for field in required_fields):
            continue
        # Venue is optional for team sports when both owners agree it is absent;
        # tennis surface is a material condition and must always be known.
        if sport_key == "TENNIS" and not str(row.get("venue_or_surface") or "").strip():
            continue
        groups[(event_key, entity_key)].append(row)

    verified: list[dict[str, Any]] = []
    for (event_key, entity_key), candidates in groups.items():
        owners = {str(r["owner_key"]).strip() for r in candidates}
        signatures = {_field_signature(r) for r in candidates}
        if len(owners) < 2 or len(signatures) != 1:
            continue
        # The newest copy is used only after all required fields agree.
        selected = max(candidates, key=lambda r: _utc(r["collected_at_utc"]))
        item = dict(selected)
        item["independent_owner_count"] = len(owners)
        item["corroborating_owner_keys"] = sorted(owners)
        item["canonical_event_key"] = event_key
        item["canonical_entity_key"] = entity_key
        verified.append(item)

    return verified


def build_last20_entity_features(
    rows: list[dict[str, Any]], sport: str, entity_name: str, before_utc: str, n: int = 20,
) -> dict[str, Any]:
    """Build entity form from verified history only, strictly before cutoff."""
    if n < 1:
        raise ValueError("n must be >= 1")
    verified = verified_history_rows(rows, sport, before_utc)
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
        # Only parse unambiguous single-period numeric score formats.
        match = re.fullmatch(r"\s*(\d+)\s*[-:]\s*(\d+)\s*", str(row.get("score", "")))
        if match:
            scores.append((int(match.group(1)), int(match.group(2))))

    count = len(games)
    return {
        "sport": sport.strip().upper(),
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
            "corroborating_owner_keys": r["corroborating_owner_keys"],
        } for r in games],
        "data_warning": (
            "Fewer than requested verified completed matches; no missing games were imputed."
            if count < n else None
        ),
        "verification_rule": "one primary plus one independent control source",
        "prediction_eligible": False,
    }
