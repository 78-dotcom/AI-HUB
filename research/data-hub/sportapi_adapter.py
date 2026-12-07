"""Read-only SportAPI adapter for NHL, NBA and major football fixtures.

The adapter uses the provider's documented X-Api-Key header, bounded GET-only
routes, response-size/time limits and transient in-memory parsing. It does not
persist raw payloads or fetch betting odds. KHL and tennis are intentionally
not mapped to this provider because its published coverage does not include
those competitions.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from typing import Any

BASE_URL = "https://sportapi.ai/api"
TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 5_000_000
USER_AGENT = "MFQ-Sports-Intelligence/1.0 (read-only research)"
SPORT_PATHS = {
    "FOOTBALL": "fixtures",
    "NBA": "basketball/games",
    "NHL": "hockey/games",
}
GAME_KINDS = {
    "FOOTBALL": {"game": "", "stats": "/stats", "lineups": "/lineups", "events": "/events"},
    "NBA": {"game": "", "stats": "/stats", "players": "/players"},
    "NHL": {"game": "", "stats": "/stats", "players": "/players", "events": "/events", "plays": "/plays"},
}


class SportAPIError(RuntimeError):
    """Provider, transport or response validation failure."""


class SportAPIRightsError(SportAPIError):
    """Provider access is blocked until rights are documented and explicitly enabled."""


def sportapi_rights_authorized() -> bool:
    return (
        os.environ.get("MFQ_ENABLE_SPORTAPI", "").strip().lower() == "true"
        and os.environ.get("MFQ_SPORTAPI_RIGHTS_CLEARED", "").strip().lower() == "true"
    )


def _require_sportapi_rights() -> None:
    if not sportapi_rights_authorized():
        raise SportAPIRightsError(
            "SportAPI access is disabled pending documented commercial and automated-use rights."
        )


def validate_day(day: str) -> str:
    try:
        parsed = date.fromisoformat(day)
    except (TypeError, ValueError) as exc:
        raise ValueError("date must be YYYY-MM-DD") from exc
    if parsed.isoformat() != day:
        raise ValueError("date must be YYYY-MM-DD")
    return day


def games_route(sport: str, day: str) -> tuple[str, dict[str, str]]:
    sport = sport.upper()
    if sport not in SPORT_PATHS:
        raise ValueError("supported SportAPI sports are FOOTBALL, NBA and NHL; KHL and TENNIS are not covered")
    validate_day(day)
    if sport == "FOOTBALL":
        return f"/fixtures/date/{day}", {}
    league = "nba" if sport == "NBA" else "nhl"
    return f"/{SPORT_PATHS[sport]}/date/{day}", {"tz": "UTC", "league": league}


def game_route(sport: str, game_id: int, kind: str) -> str:
    sport = sport.upper()
    if sport not in GAME_KINDS:
        raise ValueError("supported SportAPI sports are FOOTBALL, NBA and NHL")
    if not isinstance(game_id, int) or isinstance(game_id, bool) or not 1 <= game_id <= 2_147_483_647:
        raise ValueError("game_id must be a positive 32-bit integer")
    if kind not in GAME_KINDS[sport]:
        raise ValueError(f"unsupported {sport} game data type: {kind}")
    prefix = f"/{SPORT_PATHS[sport]}/{game_id}"
    return prefix + GAME_KINDS[sport][kind]


def _fetch_json(path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    api_key = os.environ.get("SPORTAPI_API_KEY", "").strip()
    if not api_key:
        raise SportAPIError("SPORTAPI_API_KEY is not configured; no provider request was made")
    if not path.startswith("/") or "://" in path or ".." in path:
        raise ValueError("invalid SportAPI route")
    query = urllib.parse.urlencode(params or {})
    url = BASE_URL + path + (f"?{query}" if query else "")
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "X-Api-Key": api_key,
            "User-Agent": USER_AGENT,
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
        if len(payload) > MAX_RESPONSE_BYTES:
            raise SportAPIError("SportAPI response exceeded the 5 MB safety limit")
        decoded = json.loads(payload.decode("utf-8"))
        if not isinstance(decoded, dict) or decoded.get("success") is not True:
            raise SportAPIError("SportAPI returned an unsuccessful or unexpected JSON response")
        return decoded
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise SportAPIError("SportAPI free-plan quota reached; retry after provider reset") from exc
        if exc.code in (401, 403):
            raise SportAPIError("SportAPI rejected the API key or account permissions") from exc
        raise SportAPIError(f"SportAPI returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise SportAPIError(f"SportAPI connection failed: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SportAPIError(f"SportAPI response could not be read: {exc}") from exc


def _envelope(sport: str, path: str, params: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "provider": "SportAPI",
        "sport": sport,
        "mode": "read-only-transient",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_path": path,
        "source_params": params,
        "data": payload,
        "decision_warning": (
            "Provider data must be independently cross-checked before betting; "
            "it is not a standalone betting decision source and contains no odds."
        ),
    }


def fetch_games(sport: str, day: str) -> dict[str, Any]:
    _require_sportapi_rights()
    sport = sport.upper()
    path, params = games_route(sport, day)
    return _envelope(sport, path, params, _fetch_json(path, params))


def fetch_game(sport: str, game_id: int, kind: str) -> dict[str, Any]:
    _require_sportapi_rights()
    sport = sport.upper()
    path = game_route(sport, game_id, kind)
    return _envelope(sport, path, {}, _fetch_json(path))


def create_sportapi_router():
    from fastapi import APIRouter, HTTPException

    router = APIRouter()

    @router.get("/api/read/sportapi/status")
    def sportapi_status() -> dict[str, Any]:
        return {
            "provider": "SportAPI",
            "configured": bool(os.environ.get("SPORTAPI_API_KEY", "").strip()),
            "enabled": os.environ.get("MFQ_ENABLE_SPORTAPI", "").strip().lower() == "true",
            "rights_cleared": os.environ.get("MFQ_SPORTAPI_RIGHTS_CLEARED", "").strip().lower() == "true",
            "eligible": sportapi_rights_authorized() and bool(os.environ.get("SPORTAPI_API_KEY", "").strip()),
            "supported_sports": ["NHL", "NBA", "FOOTBALL"],
            "unsupported_sports": ["KHL", "TENNIS"],
            "odds_available": False,
            "free_plan_reference": "1000 requests/day and 7000/month; provider terms may change",
        }

    @router.get("/api/read/sportapi/{sport}/games/{day}")
    def sportapi_games(sport: str, day: str) -> dict[str, Any]:
        try:
            return fetch_games(sport, day)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except SportAPIRightsError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except SportAPIError as exc:
            status = 503 if "not configured" in str(exc) else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    @router.get("/api/read/sportapi/{sport}/game/{game_id}/{kind}")
    def sportapi_game(sport: str, game_id: int, kind: str) -> dict[str, Any]:
        try:
            return fetch_game(sport, game_id, kind)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except SportAPIRightsError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except SportAPIError as exc:
            status = 503 if "not configured" in str(exc) else 502
            raise HTTPException(status_code=status, detail=str(exc)) from exc

    return router
