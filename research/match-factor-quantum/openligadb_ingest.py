"""Conservative OpenLigaDB season importer.

OpenLigaDB is a community-entered ODbL database, not an authoritative feed.
This adapter is for low-frequency historical football corroboration only.
It deliberately does not fetch logos, live odds, lineups or player statistics.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from data_ingest import save_batch, utc_now, parse_utc
    from source_audit import check_source_rights, load_rights_registry
except ImportError:  # package-style test/import
    from .data_ingest import save_batch, utc_now, parse_utc
    from .source_audit import check_source_rights, load_rights_registry

BASE_URL = "https://api.openligadb.de"
SOURCE = "OpenLigaDB Community Match Results"
LICENSE_NAME = "Open Data Commons Open Database License 1.0"
LICENSE_URL = "https://openligadb.de/en/license"
TERMS_URL = "https://www.openligadb.de/en/terms-of-use"


def _request_json(url: str) -> tuple[Any, int]:
    request = urllib.request.Request(
        url, headers={"User-Agent": "Match-Factor-Research/0.1 (+https://github.com/78-dotcom/AI-HUB/issues)", "Accept": "application/json"}
    )
    max_attempts = 4
    for attempt in range(max_attempts):
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                return json.loads(response.read().decode("utf-8")), response.status
        except urllib.error.HTTPError as exc:
            detail = exc.read(500).decode("utf-8", errors="replace")
            if exc.code == 429 or exc.code >= 500:
                if attempt == max_attempts - 1:
                    raise RuntimeError(f"OpenLigaDB temporary HTTP {exc.code} after {max_attempts} attempts: {detail}") from exc
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    delay = float(retry_after) if retry_after is not None else float(2 ** attempt)
                except (TypeError, ValueError):
                    delay = float(2 ** attempt)
                time.sleep(max(1.0, min(delay, 60.0)))
                continue
            raise RuntimeError(f"OpenLigaDB HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == max_attempts - 1:
                raise RuntimeError(f"OpenLigaDB network error after {max_attempts} attempts: {exc}") from exc
            time.sleep(float(min(2 ** attempt, 30)))
    raise RuntimeError("OpenLigaDB request exhausted retries")


def _full_time_result(match: dict[str, Any]) -> tuple[int | None, int | None]:
    results = match.get("matchResults") or []
    if not isinstance(results, list):
        return None, None
    # Current API defines resultTypeKind as the stable semantic field.
    # Do not guess from array order, resultTypeID or a penalty shootout score.
    candidates = [
        item for item in results
        if isinstance(item, dict) and item.get("resultTypeKind") == "After90Minutes"
    ]
    if len(candidates) != 1:
        return None, None
    result = candidates[0]
    home, away = result.get("pointsTeam1"), result.get("pointsTeam2")
    if not isinstance(home, int) or not isinstance(away, int):
        return None, None
    return home, away


def normalize_match(match: dict[str, Any], captured_at_utc: str) -> dict[str, Any]:
    match_id = match.get("matchID")
    if not isinstance(match_id, int):
        raise ValueError("OpenLigaDB match has no integer matchID")
    home = match.get("team1") or {}
    away = match.get("team2") or {}
    home_name, away_name = home.get("teamName"), away.get("teamName")
    if not isinstance(home_name, str) or not home_name.strip():
        raise ValueError(f"OpenLigaDB match {match_id} has no home team name")
    if not isinstance(away_name, str) or not away_name.strip():
        raise ValueError(f"OpenLigaDB match {match_id} has no away team name")
    # Prefer the explicit UTC field. Local timestamps without an offset are
    # intentionally rejected rather than guessed from Windows time-zone labels.
    kickoff = match.get("matchDateTimeUTC")
    if kickoff:
        kickoff_utc = parse_utc(kickoff)
    else:
        local_value = match.get("matchDateTime")
        if local_value:
            try:
                kickoff_utc = parse_utc(local_value)
            except ValueError as exc:
                raise ValueError(
                    f"OpenLigaDB match {match_id} lacks an offset-aware UTC timestamp"
                ) from exc
        else:
            kickoff_utc = None
    home_score, away_score = _full_time_result(match)
    finished = match.get("matchIsFinished") is True
    status = "FINISHED" if finished else "SCHEDULED"
    if finished and (home_score is None or away_score is None):
        status = "FINISHED_SCORE_UNRESOLVED"
    return {
        "event_id": f"FOOTBALL:openligadb:{match_id}",
        "sport": "FOOTBALL",
        "start_time_utc": kickoff_utc,
        "home_name": home_name.strip(),
        "away_name": away_name.strip(),
        "status": status,
        "home_score": home_score,
        "away_score": away_score,
        "competition": match.get("leagueName"),
        "season": str(match.get("leagueSeason") or ""),
        "source": SOURCE,
        "source_event_id": str(match_id),
        "captured_at_utc": captured_at_utc,
        "raw": match,
    }


def normalize_season(payload: Any, captured_at_utc: str | None = None) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        raise ValueError("OpenLigaDB season response must be a JSON array")
    captured = captured_at_utc or utc_now()
    rows = []
    seen: set[int] = set()
    for match in payload:
        if not isinstance(match, dict):
            raise ValueError("OpenLigaDB season response contains a non-object match")
        row = normalize_match(match, captured)
        source_id = int(row["source_event_id"])
        if source_id in seen:
            raise ValueError(f"Duplicate OpenLigaDB matchID: {source_id}")
        seen.add(source_id)
        rows.append(row)
    return rows


def sync_season(
    league_shortcut: str,
    season: int,
    db_path: str | Path,
    *,
    rights_registry: dict[str, dict[str, Any]] | None = None,
) -> int:
    eligible, reason, _ = check_source_rights(SOURCE, 'primary', rights_registry)
    if not eligible:
        raise PermissionError(f'OpenLigaDB ingestion is blocked by the structured source-rights gate: {reason}')
    shortcut = league_shortcut.strip().lower()
    if not shortcut or not shortcut.replace("-", "").isalnum():
        raise ValueError("Invalid league shortcut")
    if season < 1900 or season > datetime.now(timezone.utc).year + 1:
        raise ValueError("Season is outside the accepted range")
    # This command is intended for a one-off historical-season pilot, not live polling.
    url = f"{BASE_URL}/getmatchdata/{urllib.parse.quote(shortcut, safe='')}/{season}"
    payload, status = _request_json(url)
    rows = normalize_season(payload)
    return save_batch(db_path, SOURCE, url, payload, rows, status, rights_registry=rights_registry)


def main() -> None:
    parser = argparse.ArgumentParser(description="Low-frequency OpenLigaDB football history import")
    parser.add_argument("--league", required=True, help="OpenLigaDB league shortcut, e.g. bl1")
    parser.add_argument("--season", required=True, type=int, help="Season start year, e.g. 2025")
    parser.add_argument("--db", default="data/match_factor.sqlite")
    args = parser.parse_args()
    count = sync_season(args.league, args.season, args.db)
    print(f"Stored {count} OpenLigaDB matches in {args.db}")
    print("Source: OpenLigaDB (ODbL 1.0); community-entered, requires independent corroboration.")


if __name__ == "__main__":
    main()
