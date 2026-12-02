"""Bounded read-only NHL JSON adapter.

Fetches only fixed allow-listed NHL public API routes, parses responses in memory,
and never writes provider payloads to disk or persistent storage.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from typing import Any

BASE = "https://api-web.nhle.com/v1"
TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 5_000_000
USER_AGENT = "MFQ-Quantum-Lab/0.1 (read-only research)"


class UpstreamError(RuntimeError):
    pass


def _get_json(path: str) -> dict[str, Any]:
    # The caller supplies only fixed route templates with validated path tokens.
    if not path.startswith("/") or "://" in path or ".." in path:
        raise ValueError("invalid upstream route")
    request = urllib.request.Request(
        BASE + path,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise UpstreamError("NHL response exceeded the 5 MB safety limit")
        decoded = json.loads(payload.decode("utf-8"))
        if not isinstance(decoded, dict):
            raise UpstreamError("NHL returned an unexpected JSON shape")
        return decoded
    except urllib.error.HTTPError as exc:
        raise UpstreamError(f"NHL API returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise UpstreamError(f"NHL API connection failed: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise UpstreamError(f"NHL response could not be read: {exc}") from exc


def schedule(day: str) -> dict[str, Any]:
    try:
        parsed = date.fromisoformat(day)
    except ValueError as exc:
        raise ValueError("date must be YYYY-MM-DD") from exc
    if parsed.isoformat() != day:
        raise ValueError("date must be YYYY-MM-DD")
    return _get_json(f"/schedule/{day}")


def scores(day: str) -> dict[str, Any]:
    try:
        parsed = date.fromisoformat(day)
    except ValueError as exc:
        raise ValueError("date must be YYYY-MM-DD") from exc
    if parsed.isoformat() != day:
        raise ValueError("date must be YYYY-MM-DD")
    return _get_json(f"/score/{day}")


def game_data(game_id: int, kind: str) -> dict[str, Any]:
    if not 2000000000 <= game_id <= 2999999999:
        raise ValueError("game_id must be a valid 10-digit NHL game identifier")
    if kind not in {"boxscore", "play-by-play", "landing"}:
        raise ValueError("unsupported NHL game data type")
    return _get_json(f"/gamecenter/{game_id}/{kind}")


# SportScore public API: four sports, JSON only, attribution preserved.
SPORTSCORE_BASE = "https://sportscore.com"
SPORTSCORE_SPORTS = {"football", "basketball", "cricket", "tennis"}
SPORTSCORE_ATTRIBUTION = "Powered by SportScore — https://sportscore.com/"


def _sportscore_json(endpoint: str, params: dict[str, str]) -> dict[str, Any]:
    allowed = {
        "/api/widget/matches/",
        "/api/v1/fixtures/",
        "/api/widget/standings/",
        "/api/widget/match/",
    }
    if endpoint not in allowed:
        raise ValueError("unsupported SportScore endpoint")
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        SPORTSCORE_BASE + endpoint + "?" + query,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise UpstreamError("SportScore response exceeded the 5 MB safety limit")
        decoded = json.loads(payload.decode("utf-8"))
        if not isinstance(decoded, dict):
            raise UpstreamError("SportScore returned an unexpected JSON shape")
        return decoded
    except urllib.error.HTTPError as exc:
        raise UpstreamError(f"SportScore API returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise UpstreamError(f"SportScore API connection failed: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise UpstreamError(f"SportScore response could not be read: {exc}") from exc


def sportscore_matches(sport: str, limit: int = 20) -> dict[str, Any]:
    if sport not in SPORTSCORE_SPORTS:
        raise ValueError("sport must be football, basketball, cricket or tennis")
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return _sportscore_json("/api/widget/matches/", {"sport": sport, "limit": str(limit)})


def sportscore_fixtures(sport: str, day: str, limit: int = 50) -> dict[str, Any]:
    if sport not in SPORTSCORE_SPORTS:
        raise ValueError("sport must be football, basketball, cricket or tennis")
    try:
        parsed = date.fromisoformat(day)
    except ValueError as exc:
        raise ValueError("date must be YYYY-MM-DD") from exc
    if parsed.isoformat() != day:
        raise ValueError("date must be YYYY-MM-DD")
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return _sportscore_json("/api/v1/fixtures/", {
        "sport": sport, "date": day, "limit": str(limit),
    })


def sportscore_standings(sport: str, slug: str) -> dict[str, Any]:
    if sport not in SPORTSCORE_SPORTS:
        raise ValueError("sport must be football, basketball, cricket or tennis")
    if not re.fullmatch(r"[a-z0-9-]{1,100}", slug):
        raise ValueError("invalid competition slug")
    return _sportscore_json("/api/widget/standings/", {"sport": sport, "slug": slug})


def sportscore_match(sport: str, slug: str) -> dict[str, Any]:
    if sport not in SPORTSCORE_SPORTS:
        raise ValueError("sport must be football, basketball, cricket or tennis")
    if not re.fullmatch(r"[a-z0-9-]{1,120}", slug):
        raise ValueError("invalid match slug")
    return _sportscore_json("/api/widget/match/", {"sport": sport, "slug": slug})
