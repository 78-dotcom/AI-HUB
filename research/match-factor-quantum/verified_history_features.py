"""Last-20 features built only from two-source (1+1), rights-cleared history rows.

A history group is admitted only when exactly two distinct, enabled and rights-cleared upstream
owners have verified provenance and agree on its canonical event/entity, date,
competition, participants, result and score. Unverified rows are ignored,
never imputed.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any
from urllib.parse import urlparse

AGREEMENT_FIELDS = (
    "sport", "competition", "match_date", "entity_type", "entity_name",
    "opponent_name", "result", "score", "venue_or_surface",
)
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


def _field_signature(row: dict[str, Any]) -> tuple[str, ...]:
    return tuple(_normalize_sport_label(row.get(field)) if field == "sport" else str(row.get(field) or "").strip() for field in AGREEMENT_FIELDS)


def _source_url_matches_base_url(row: dict[str, Any]) -> bool:
    source_url = str(row.get("source_url") or "").strip()
    base_url = str(row.get("base_url") or "").strip()
    try:
        source = urlparse(source_url)
        base = urlparse(base_url)
    except ValueError:
        return False
    if source.scheme != "https" or not source.hostname or base.scheme not in {"https", "http"} or not base.hostname:
        return False
    source_host = source.hostname.lower().removeprefix("www.")
    base_host = base.hostname.lower().removeprefix("www.")
    return source_host == base_host or source_host.endswith("." + base_host) or (base_host == "github.com" and source_host == "raw.githubusercontent.com")


def verified_history_rows(rows: list[dict[str, Any]], sport: str, cutoff_utc: str) -> list[dict[str, Any]]:
    """Return one row per canonical entity-match group after 1+1 verification."""
    cutoff = _utc(cutoff_utc)
    sport_key = _normalize_sport_label(sport)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for row in rows:
        if _normalize_sport_label(row.get("sport")) != sport_key:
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
        rights_reviewed_at = str(row.get("rights_reviewed_at_utc") or "").strip()
        rights_notes = str(row.get("rights_notes") or "").strip()
        # Disabled, unlicensed or undocumented-rights sources must never
        # corroborate a match, even if their rows happen to agree.
        if row.get("source_enabled") is not True or row.get("source_rights_cleared") is not True:
            continue
        if not (event_key and entity_key and owner and upstream_owner_id
                and verification_basis and source_id and source_url
                and rights_reviewed_at and rights_notes):
            continue
        if not _source_url_matches_base_url(row):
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
        # Venue is optional for team sports when both independent owners agree it is absent;
        # tennis surface is a material condition and must always be known.
        if sport_key == "TENNIS" and not str(row.get("venue_or_surface") or "").strip():
            continue
        groups[(event_key, entity_key)].append(row)

    verified: list[dict[str, Any]] = []
    for (event_key, entity_key), candidates in groups.items():
        # Independence is defined by the canonical upstream owner ID, not
        # by a display/key alias. Multiple registry keys for one upstream
        # provider must never satisfy the 1+1 verification threshold.
        # Select only the reviewed primary and independent control. Any
        # additional candidate without one of these two reviewed roles is
        # ignored; it is neither fetched as a requirement nor counted.
        primary_rows = [r for r in candidates if str(r.get("source_role") or "").strip().lower() == "primary"]
        control_rows = [r for r in candidates if str(r.get("source_role") or "").strip().lower() == "control"]
        if len(primary_rows) != 1 or len(control_rows) != 1:
            continue
        pair = [primary_rows[0], control_rows[0]]
        upstream_owners = {
            str(r["upstream_owner_id"]).strip()
            for r in pair
            if str(r.get("upstream_owner_id") or "").strip()
        }
        owner_keys = {str(r["owner_key"]).strip() for r in pair}
        source_ids = {str(r["source_id"]).strip() for r in pair}
        signatures = {_field_signature(r) for r in pair}
        if (
            len(source_ids) != 2
            or len(upstream_owners) != 2
            or len(owner_keys) != 2
            or len(signatures) != 1
        ):
            continue
        source_roles = ["primary", "control"]
        # The newest copy is used only after the selected pair agrees.
        selected = max(pair, key=lambda r: _utc(r["collected_at_utc"]))
        item = dict(selected)
        item["independent_owner_count"] = len(upstream_owners)
        item["corroborating_owner_keys"] = sorted(owner_keys)
        item["corroborating_upstream_owner_ids"] = sorted(upstream_owners)
        item["corroborating_source_ids"] = sorted(source_ids)
        item["corroborating_source_roles"] = sorted(source_roles)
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
    """Build last-20 from the pre-verified 1+1 final-score view."""
    if n < 1:
        raise ValueError("n must be >= 1")
    cutoff = _utc(before_utc)
    sport_key = sport.strip().upper()
    target = _normalize_football_team(entity_name)
    selected: list[dict[str, Any]] = []

    if sport_key == "FOOTBALL":
        for row in rows:
            if not isinstance(row, dict) or row.get("prediction_eligible") is not False:
                continue
            if str(row.get("sport", "")).upper() != "FOOTBALL":
                continue
            if str(row.get("entity_type", "")).lower() != "team":
                continue
            if _normalize_football_team(row.get("entity_name")) != target:
                continue
            try:
                captured = _utc(row.get("latest_collected_at_utc"))
                match_day = date.fromisoformat(str(row.get("match_date"))[:10])
                owner_count = int(row.get("independent_owner_count") or 0)
            except (TypeError, ValueError):
                continue
            owner_names = row.get("corroborating_sources")
            owner_ids = row.get("corroborating_upstream_owner_ids")
            owner_keys = row.get("corroborating_owner_keys")
            source_ids = row.get("corroborating_source_ids")
            source_roles = row.get("corroborating_source_roles")
            if captured >= cutoff or match_day >= cutoff.date():
                continue
            if (
                owner_count != 2
                or not all(isinstance(value, list) for value in (owner_names, owner_ids, owner_keys, source_ids, source_roles))
                or any(len(value) != 2 for value in (owner_names, owner_ids, owner_keys, source_ids, source_roles))
                or sorted(str(value).strip().lower() for value in source_roles) != ["control", "primary"]
            ):
                continue
            unique_owner_ids = {str(x).strip() for x in owner_ids if str(x).strip()}
            unique_owner_keys = {str(x).strip() for x in owner_keys if str(x).strip()}
            unique_source_ids = {str(x).strip() for x in source_ids if str(x).strip()}
            unique_source_names = {str(x).strip() for x in owner_names if str(x).strip()}
            if not all(len(values) == 2 for values in (
                unique_owner_ids, unique_owner_keys, unique_source_ids, unique_source_names
            )) or len(unique_owner_ids) != owner_count:
                continue
            if not all(str(row.get(field) or "").strip() for field in (
                "competition", "season", "entity_name", "opponent_name", "result", "score",
                "canonical_event_key", "canonical_entity_key",
            )):
                continue
            selected.append(row)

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
        "competition_scope": sorted({str(r.get("competition")) for r in games}),
        "season_scope": sorted({str(r.get("season")) for r in games}),
        "last_games": [{
            "date": str(r["match_date"]),
            "opponent": r["opponent_name"],
            "result": r["result"],
            "score": r["score"],
            "competition": r["competition"],
            "season": r["season"],
            "venue_or_surface": None,
            "home_away": (
                (r.get("lineup_context") or {}).get("home_away")
                if isinstance(r.get("lineup_context"), dict) else None
            ),
            "independent_owner_count": int(r["independent_owner_count"]),
            "corroborating_sources": sorted({str(x) for x in r.get("corroborating_sources", [])}),
            "corroborating_upstream_owner_ids": sorted({str(x) for x in r["corroborating_upstream_owner_ids"]}),
            "lineups_verified": False,
            "xg_available": False,
            "shots_available": False,
        } for r in games],
        "data_warning": (
            "Fewer than requested verified completed matches; no missing games were imputed."
            if count < n else
            "Twenty matches are available only within the verified Bundesliga 2025/2026 dataset; this is not the latest 20 across the current 2026/2027 season or all competitions."
        ),
        "verification_rule": "exactly two independent upstream owners (1+1)",
        "history_source": "mfq.verified_score_history",
        "most_recent_verified_match_date": str(games[-1]["match_date"]) if games else None,
        "current_form_complete": False,
        "scope_warning": "This verified history currently covers Bundesliga (Germany), season 2025/2026 only; current-season 2026/2027 results and cup competitions are not included.",
        "prediction_eligible": False,
    }


def choose_freshest_verified_history(
    raw_result: dict[str, Any], verified_score_result: dict[str, Any]
) -> dict[str, Any]:
    """Choose the source whose verified sample ends latest before cutoff."""
    def latest_match_date(features: dict[str, Any]) -> str:
        dates = [str(game.get("date") or "") for game in features.get("last_games", [])]
        return max(dates) if dates else ""

    score_latest = latest_match_date(verified_score_result)
    raw_latest = latest_match_date(raw_result)
    return verified_score_result if score_latest and score_latest >= raw_latest else raw_result


def build_last20_entity_features(
    rows: list[dict[str, Any]], sport: str, entity_name: str, before_utc: str, n: int = 20,
) -> dict[str, Any]:
    """Build entity form from verified history only, strictly before cutoff."""
    if n < 1:
        raise ValueError("n must be >= 1")
    verified = verified_history_rows(rows, sport, before_utc)
    if sport.strip().upper() == "FOOTBALL":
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
            "corroborating_upstream_owner_ids": r["corroborating_upstream_owner_ids"],
        } for r in games],
        "data_warning": (
            "Fewer than requested verified completed matches; no missing games were imputed."
            if count < n else None
        ),
        "verification_rule": "exactly two independent upstream owners (1+1)",
        "prediction_eligible": False,
    }
