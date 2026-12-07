"""Minimal stateless MCP client for the Render-hosted sports-leader-mcp service."""
from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.error
import urllib.request
from typing import Any

DEFAULT_MCP_URL = "https://match-factor-sports-data.onrender.com/mcp"
PROTOCOL_VERSION = "2026-07-28"


class SportsLeaderMCPError(RuntimeError):
    """Raised when the sports-leader MCP provider cannot return usable data."""


def _endpoint() -> str:
    value = os.environ.get("SPORTS_LEADER_MCP_URL", DEFAULT_MCP_URL).strip()
    if not value.startswith("https://") or not value.endswith("/mcp"):
        raise SportsLeaderMCPError("SPORTS_LEADER_MCP_URL must be an HTTPS /mcp endpoint.")
    return value


def _decode_response(raw: bytes, content_type: str) -> dict[str, Any]:
    text = raw.decode("utf-8", errors="replace")
    candidates: list[str] = []
    if "text/event-stream" in content_type.lower():
        candidates = [
            line[5:].strip()
            for line in text.splitlines()
            if line.startswith("data:")
        ]
    else:
        candidates = [text]
    for candidate in reversed(candidates):
        if not candidate or candidate == "[DONE]":
            continue
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise SportsLeaderMCPError("MCP provider returned an unreadable JSON/SSE response.")


def _rpc(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    request_params = dict(params or {})
    request_params["_meta"] = {
        "io.modelcontextprotocol/protocolVersion": PROTOCOL_VERSION,
        "io.modelcontextprotocol/clientInfo": {
            "name": "match-factor-mfq",
            "version": "1.0.0",
        },
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": request_params,
    }).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": PROTOCOL_VERSION,
        "Mcp-Method": method,
    }
    if method == "tools/call" and request_params.get("name"):
        headers["Mcp-Name"] = str(request_params["name"])
    request = urllib.request.Request(
        _endpoint(),
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            payload = _decode_response(
                response.read(),
                response.headers.get("Content-Type", "application/json"),
            )
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise SportsLeaderMCPError(f"Sports data MCP HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SportsLeaderMCPError("Sports data MCP endpoint is unreachable.") from exc

    if payload.get("error"):
        error = payload["error"]
        raise SportsLeaderMCPError(
            f"Sports data MCP JSON-RPC error: {error.get('message', error)}"
        )
    result = payload.get("result")
    if not isinstance(result, dict):
        raise SportsLeaderMCPError("Sports data MCP response has no result object.")
    return result

def list_tools() -> list[dict[str, Any]]:
    result = _rpc("tools/list")
    tools = result.get("tools")
    if not isinstance(tools, list):
        raise SportsLeaderMCPError("Sports data MCP tools/list response is malformed.")
    return [item for item in tools if isinstance(item, dict)]


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    result = _rpc("tools/call", {"name": name, "arguments": arguments or {}})
    if result.get("isError") is True:
        blocks = result.get("content", [])
        detail = " ".join(
            str(block.get("text", ""))
            for block in blocks if isinstance(block, dict)
        )
        raise SportsLeaderMCPError(detail[:500] or f"MCP tool {name} failed.")

    if "structuredContent" in result:
        return result["structuredContent"]

    blocks = result.get("content", [])
    text_blocks = [
        str(block.get("text", ""))
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    if len(text_blocks) == 1:
        text = text_blocks[0]
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text
    if text_blocks:
        parsed = []
        for text in text_blocks:
            try:
                parsed.append(json.loads(text))
            except json.JSONDecodeError:
                parsed.append(text)
        return parsed
    return result


def list_sports_and_leagues() -> Any:
    return call_tool("list_sports_and_leagues", {})


def get_slate(sport: str, league: str, date: str) -> Any:
    if not sport or not league or not date or len(date) != 8 or not date.isdigit():
        raise ValueError("sport, league and date=YYYYMMDD are required.")
    return call_tool("get_slate", {
        "sport": sport,
        "league": league,
        "date": date,
        "includeInjuries": True,
    })


def get_game_odds(sport: str, league: str, event_id: str, provider_id: int | None = None) -> Any:
    args: dict[str, Any] = {"sport": sport, "league": league, "eventId": event_id}
    if provider_id is not None:
        args["providerId"] = provider_id
    return call_tool("get_game_odds", args)


def get_game_summary(sport: str, league: str, event_id: str) -> Any:
    return call_tool("get_game_summary", {
        "sport": sport,
        "league": league,
        "eventId": event_id,
    })


EIGHT_DIRECTION_SLATE_PLAN = {
    "NHL": [("hockey", "nhl")],
    "NBA": [("basketball", "nba")],
    "KHL": [],
    "FOOTBALL": [
        ("soccer", "eng.1"), ("soccer", "esp.1"), ("soccer", "ger.1"),
        ("soccer", "ita.1"), ("soccer", "fra.1"), ("soccer", "uefa.champions"),
    ],
    "TENNIS": [("tennis", "atp"), ("tennis", "wta")],
    "AMERICAN_FOOTBALL": [
        ("football", "nfl"), ("football", "college-football"),
    ],
    "VOLLEYBALL": [],
    "MLB": [("baseball", "mlb")],
}


def _event_count(value: Any) -> int | None:
    if isinstance(value, list):
        return len(value)
    if not isinstance(value, dict):
        return None
    game_count = value.get("gameCount")
    if isinstance(game_count, int) and not isinstance(game_count, bool):
        return game_count
    for key in ("events", "games", "fixtures", "matches"):
        rows = value.get(key)
        if isinstance(rows, list):
            return len(rows)
    scoreboard = value.get("scoreboard")
    if isinstance(scoreboard, dict):
        rows = scoreboard.get("events")
        if isinstance(rows, list):
            return len(rows)
    return None


def get_eight_direction_slates(date: str) -> dict[str, Any]:
    """Fetch one date's supported slates across the eight MFQ directions."""
    if len(date) != 8 or not date.isdigit():
        raise ValueError("date must be YYYYMMDD")

    catalog = list_sports_and_leagues()
    league_rows = catalog.get("leagues", []) if isinstance(catalog, dict) else []
    available = {
        (str(row.get("sport", "")).lower(), str(row.get("league", "")).lower())
        for row in league_rows if isinstance(row, dict)
    }

    tasks: dict[Any, tuple[str, str, str]] = {}
    output: dict[str, dict[str, Any]] = {}
    for direction, pairs in EIGHT_DIRECTION_SLATE_PLAN.items():
        if not pairs:
            output[direction] = {
                "status": "not_supported_by_provider",
                "leagues": [],
                "prediction_eligible": False,
            }
            continue
        supported = [(sport, league) for sport, league in pairs if (sport, league) in available]
        missing = [(sport, league) for sport, league in pairs if (sport, league) not in available]
        output[direction] = {
            "status": "pending" if supported else "not_supported_by_provider",
            "leagues": [],
            "missing_leagues": [f"{sport}/{league}" for sport, league in missing],
            "prediction_eligible": False,
        }
        for sport, league in supported:
            tasks[(direction, sport, league)] = (direction, sport, league)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(get_slate, sport, league, date): key
            for key, (direction, sport, league) in tasks.items()
        }
        for future in as_completed(futures):
            direction, sport, league = futures[future]
            try:
                data = future.result()
                output[direction]["leagues"].append({
                    "sport": sport,
                    "league": league,
                    "status": "ok",
                    "event_count": _event_count(data),
                    "data": data,
                    "prediction_eligible": False,
                })
            except (SportsLeaderMCPError, ValueError) as exc:
                output[direction]["leagues"].append({
                    "sport": sport,
                    "league": league,
                    "status": "provider_error",
                    "error": str(exc)[:240],
                    "prediction_eligible": False,
                })

    for direction, result in output.items():
        leagues = result.get("leagues", [])
        if result["status"] == "not_supported_by_provider":
            continue
        if leagues and all(item["status"] == "ok" for item in leagues):
            result["status"] = "ok"
        elif any(item["status"] == "ok" for item in leagues):
            result["status"] = "partial"
        else:
            result["status"] = "provider_error"
    return {
        "provider": "match-factor-sports-data",
        "date": date,
        "sports_directions": output,
        "prediction_eligible": False,
    }
