"""Minimal stateless MCP client for the Render-hosted sports-leader-mcp service."""
from __future__ import annotations

import json
import os
import time
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.error
import urllib.request
from typing import Any

from fivb_vis import FIVBVisError, fetch_fivb_matches
from khl_webcaster import KHLWebcasterError, fetch_khl_matches

DEFAULT_MCP_URL = "https://match-factor-sports-data.onrender.com/mcp"
PROTOCOL_VERSION = "2026-07-28"


class SportsLeaderMCPError(RuntimeError):
    """Raised when the sports-leader MCP provider cannot return usable data."""


def sportsleader_rights_authorized() -> bool:
    """True only when provider use is explicitly enabled and written rights are cleared."""
    return (
        os.environ.get("MFQ_ENABLE_SPORTSLEADER_ESPN", "").strip().lower() == "true"
        and os.environ.get("MFQ_ESPN_RIGHTS_CLEARED", "").strip().lower() == "true"
    )


def nhl_official_rights_authorized() -> bool:
    """NHL.com requests require separate enablement and documented written rights."""
    return (
        os.environ.get("MFQ_ENABLE_NHL_COM_API", "").strip().lower() == "true"
        and os.environ.get("MFQ_NHL_RIGHTS_CLEARED", "").strip().lower() == "true"
    )


def nba_official_rights_authorized() -> bool:
    """NBA.com requests require separate enablement and documented written rights."""
    return (
        os.environ.get("MFQ_ENABLE_NBA_COM_API", "").strip().lower() == "true"
        and os.environ.get("MFQ_NBA_RIGHTS_CLEARED", "").strip().lower() == "true"
    )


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
    if not sportsleader_rights_authorized():
        raise SportsLeaderMCPError(
            "Sportsleader/ESPN provider calls are blocked until written rights clearance and explicit enablement are both configured."
        )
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
    payload = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = _decode_response(
                    response.read(),
                    response.headers.get("Content-Type", "application/json"),
                )
            break
        except urllib.error.HTTPError as exc:
            error_body = exc.read(1000)
            if exc.code == 429 and attempt < 2:
                retry_after = 0
                try:
                    retry_after = int(json.loads(error_body.decode("utf-8", errors="replace")).get("retryAfter", 0))
                except (ValueError, TypeError, json.JSONDecodeError):
                    retry_after = 0
                if not retry_after:
                    try:
                        retry_after = int(exc.headers.get("Retry-After", "0"))
                    except (ValueError, TypeError):
                        retry_after = 0
                backoff = max(retry_after + 1, 2 ** (attempt + 1))
                time.sleep(min(max(backoff, 1), 120))
                continue
            detail = error_body.decode("utf-8", errors="replace")
            raise SportsLeaderMCPError(f"Sports data MCP HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise SportsLeaderMCPError("Sports data MCP endpoint is unreachable.") from exc
    if payload is None:
        raise SportsLeaderMCPError("Sports data MCP request failed after retry.")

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


def get_game_preview(
    sport: str,
    league: str,
    event_id: str,
    include: list[str] | None = None,
) -> Any:
    return call_tool("get_game_preview", {
        "sport": sport,
        "league": league,
        "eventId": event_id,
        "include": include or ["injuries", "probables", "lineups", "markets"],
    })


def get_team_schedule(sport: str, league: str, team_id: str) -> Any:
    return call_tool("get_team", {
        "sport": sport,
        "league": league,
        "teamId": str(team_id),
        "view": "schedule",
    })


def get_athlete_gamelog(sport: str, league: str, athlete_id: str) -> Any:
    return call_tool("get_athlete_gamelog", {
        "sport": sport,
        "league": league,
        "athleteId": str(athlete_id),
    })


def get_team_game_stats(league: str, team: str, limit: int = 20) -> Any:
    if league not in {"mlb", "nba", "nfl", "nhl", "cfb", "cbb"}:
        raise ValueError(f"Team game stats are not supported for {league}.")
    return call_tool("get_team_game_stats", {
        "league": league,
        "team": team,
        "limit": min(max(int(limit), 1), 20),
        "order": "desc",
    })


def get_team_roster(sport: str, league: str, team_id: str) -> Any:
    return call_tool("get_team", {
        "sport": sport,
        "league": league,
        "teamId": str(team_id),
        "view": "roster",
    })


def _nba_tricode(value: str) -> str:
    aliases = {
        "TB": "TBL",
        "GS": "GSW",
        "NO": "NOP",
        "NY": "NYK",
        "SA": "SAS",
        "PHO": "PHX",
        "WSH": "WAS",
    }
    code = value.strip().upper()
    return aliases.get(code, code)


def get_nba_official_scoreboard(date: str) -> dict[str, Any]:
    if len(date) != 8 or not date.isdigit():
        raise ValueError("NBA.com scoreboard date must be YYYYMMDD")
    game_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
    headers = {
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Referer": "https://www.nba.com/",
        "Origin": "https://www.nba.com",
        "Accept-Language": "en-US,en;q=0.9",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token": "true",
    }
    url = f"https://stats.nba.com/stats/scoreboardv3?GameDate={game_date}&LeagueID=00"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise SportsLeaderMCPError(f"NBA.com stats scoreboard HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SportsLeaderMCPError(f"NBA.com stats scoreboard network error: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise SportsLeaderMCPError(f"NBA.com stats scoreboard response invalid: {exc}") from exc

    scoreboard = payload.get("scoreboard", {}) if isinstance(payload, dict) else {}
    games = scoreboard.get("games", []) if isinstance(scoreboard, dict) else []
    if not isinstance(games, list):
        raise SportsLeaderMCPError("NBA.com scoreboardv3 returned an unexpected games payload.")
    return {"source": "NBA.com stats.nba.com scoreboardv3", "games": [g for g in games if isinstance(g, dict)]}




def get_official_nhl_roster(team_abbrev: str) -> set[str]:
    aliases = {"NJ": "NJD", "TB": "TBL"}
    team = aliases.get(team_abbrev.upper(), team_abbrev.upper())
    url = f"https://api-web.nhle.com/v1/roster/{team}/current"
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "MatchFactorResearch/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        raise SportsLeaderMCPError(f"Official NHL roster unavailable for {team}.") from exc
    names: set[str] = set()
    for group in ("forwards", "defensemen", "goalies"):
        for player in payload.get(group, []) if isinstance(payload, dict) else []:
            first = player.get("firstName", {})
            last = player.get("lastName", {})
            first_name = first.get("default", "") if isinstance(first, dict) else str(first or "")
            last_name = last.get("default", "") if isinstance(last, dict) else str(last or "")
            full_name = " ".join(part for part in (first_name, last_name) if part).strip()
            if full_name:
                names.add(_normalize_person_name(full_name))
    if not names:
        raise SportsLeaderMCPError(f"Official NHL roster for {team} contained no player names.")
    return names


def get_teams(sport: str, league: str) -> Any:
    return call_tool("get_teams", {"sport": sport, "league": league})


def _normalize_person_name(value: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", ascii_name.lower())


def _collect_names(value: Any) -> set[str]:
    names: set[str] = set()
    if isinstance(value, dict):
        for key in ("name", "fullName", "displayName"):
            name = value.get(key)
            if isinstance(name, str) and name.strip():
                names.add(_normalize_person_name(name))
        first = value.get("firstName")
        last = value.get("lastName")
        first_name = first.get("default", "") if isinstance(first, dict) else str(first or "")
        last_name = last.get("default", "") if isinstance(last, dict) else str(last or "")
        if first_name or last_name:
            names.add(_normalize_person_name(" ".join(part for part in (first_name, last_name) if part)))
        for child in value.values():
            names.update(_collect_names(child))
    elif isinstance(value, list):
        for child in value:
            names.update(_collect_names(child))
    return names


def _extract_rows(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        for key in ("events", "games", "rows", "items", "results"):
            rows = value.get(key)
            if isinstance(rows, list):
                return [row for row in rows if isinstance(row, dict)]
    return []


def _row_date_key(row: dict[str, Any]) -> str:
    for key in ("date", "gameDate", "startDate", "eventDate", "game_date"):
        value = row.get(key)
        if isinstance(value, str):
            digits = re.sub(r"[^0-9]", "", value)
            if len(digits) >= 8:
                return digits[:8]
    return ""


def _row_is_completed(row: dict[str, Any]) -> bool:
    # Fail closed: a score/opponent field alone is not proof that an event is final.
    for key in ("isCompleted", "is_completed", "completed"):
        if row.get(key) is True:
            return True
        if row.get(key) is False:
            return False

    status = row.get("status")
    if isinstance(status, dict):
        status_type = status.get("type") or {}
        completed = status_type.get("completed")
        if completed is None:
            completed = status.get("completed")
        if completed is True:
            return True
        if completed is False:
            return False
        state = str(
            status_type.get("state")
            or status.get("state")
            or status.get("name")
            or status.get("detail")
            or ""
        ).strip().lower()
        return state in {"post", "final", "finished", "complete", "completed", "ft", "aet", "after extra time"}

    if isinstance(status, str):
        value = status.strip().lower()
        return value in {"post", "final", "finished", "complete", "completed", "ft", "aet", "after extra time"}
    return False


def _last20_completed_rows(value: Any, cutoff_date: str) -> list[dict[str, Any]]:
    rows = [
        row for row in _extract_rows(value)
        if _row_date_key(row) and _row_date_key(row) < cutoff_date and _row_is_completed(row)
    ]
    rows.sort(key=_row_date_key, reverse=True)
    return rows[:20]


def _collect_team_ids(value: Any) -> set[str]:
    if isinstance(value, dict):
        for key in ("teams", "items"):
            rows = value.get(key)
            if isinstance(rows, list):
                return {
                    str(row.get("id"))
                    for row in rows
                    if isinstance(row, dict) and row.get("id") is not None
                }
        ids: set[str] = set()
        display_keys = ("name", "abbrev", "displayName", "teamName")
        if value.get("id") is not None and any(value.get(key) for key in display_keys):
            ids.add(str(value["id"]))
        if value.get("teamId") is not None and any(value.get(key) for key in display_keys):
            ids.add(str(value["teamId"]))
        for child in value.values():
            ids.update(_collect_team_ids(child))
        return ids
    if isinstance(value, list):
        ids: set[str] = set()
        for child in value:
            ids.update(_collect_team_ids(child))
        return ids
    return set()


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


def get_eight_direction_slates(date: str, include_identity_checks: bool = True) -> dict[str, Any]:
    """Fetch one date's supported slates across the eight MFQ directions."""
    if len(date) != 8 or not date.isdigit():
        raise ValueError("date must be YYYYMMDD")

    sportsleader_enabled = sportsleader_rights_authorized()
    if sportsleader_enabled:
        catalog = list_sports_and_leagues()
        league_rows = catalog.get("leagues", []) if isinstance(catalog, dict) else []
    else:
        league_rows = []
    available = {
        (str(row.get("sport", "")).lower(), str(row.get("league", "")).lower())
        for row in league_rows if isinstance(row, dict)
    }

    tasks: dict[Any, tuple[str, str, str]] = {}
    output: dict[str, dict[str, Any]] = {}
    for direction, pairs in EIGHT_DIRECTION_SLATE_PLAN.items():
        if direction in {"KHL", "VOLLEYBALL"}:
            output[direction] = {
                "status": "pending_custom_feed",
                "leagues": [],
                "prediction_eligible": False,
            }
            continue
        if not sportsleader_enabled:
            output[direction] = {
                "status": "blocked_pending_rights_review",
                "source": "Sportsleader MCP / ESPN-origin data (not queried)",
                "scope_note": "Blocked pending express permission for automated collection, model training and commercial betting use.",
                "leagues": [],
                "last20_history_status": "not_collected",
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

    history_league_map = {
        ("NHL", "nhl"): "nhl",
        ("NBA", "nba"): "nba",
        ("AMERICAN_FOOTBALL", "nfl"): "nfl",
        ("AMERICAN_FOOTBALL", "college-football"): "cfb",
        ("MLB", "mlb"): "mlb",
    }
    preview_tasks: dict[tuple[str, str, str], tuple[dict[str, Any], str, str, str, str]] = {}
    team_history_tasks: dict[tuple[str, str], None] = {}
    team_schedule_tasks: dict[tuple[str, str, str], None] = {}
    athlete_log_tasks: dict[tuple[str, str, str], None] = {}
    for direction, result in output.items():
        for league_result in result.get("leagues", []):
            if league_result.get("status") != "ok":
                continue
            raw = league_result.get("data")
            games = raw.get("games", []) if isinstance(raw, dict) else []
            league = league_result["league"]
            sport = league_result["sport"]
            history_league = history_league_map.get((direction, league))
            for game in games if isinstance(games, list) else []:
                if not isinstance(game, dict) or not game.get("eventId"):
                    continue
                event_id = str(game["eventId"])
                preview_tasks[(sport, league, event_id)] = (game, direction, sport, league, event_id)
                if history_league:
                    for side in ("home", "away"):
                        team_obj = game.get(side) or {}
                        team = str(team_obj.get("abbrev") or team_obj.get("id") or "").strip()
                        team_obj["mfq_last20_history_status"] = "pending" if team else "missing_team_identifier"
                        if team:
                            team_history_tasks[(history_league, team)] = None
                if direction == "FOOTBALL":
                    for side in ("home", "away"):
                        team_obj = game.get(side) or {}
                        team_id = str(team_obj.get("id") or "").strip()
                        team_obj["mfq_last20_history_status"] = "pending" if team_id else "missing_team_identifier"
                        if team_id:
                            team_schedule_tasks[(sport, league, team_id)] = None
                if direction == "TENNIS":
                    competitors = game.get("competitors") or [
                        game.get("home") or {}, game.get("away") or {}
                    ]
                    for competitor in competitors:
                        if not isinstance(competitor, dict):
                            continue
                        athlete_id = str(
                            competitor.get("athleteId")
                            or competitor.get("playerId")
                            or competitor.get("id")
                            or ""
                        ).strip()
                        competitor["mfq_last20_history_status"] = "pending" if athlete_id else "missing_athlete_identifier"
                        if athlete_id:
                            athlete_log_tasks[(sport, league, athlete_id)] = None

    enrichment: dict[str, Any] = {
        "sportsleader_espn_status": "enabled_by_explicit_configuration" if sportsleader_enabled else "disabled_pending_rights_review",
        "previews_requested": len(preview_tasks),
        "previews_ok": 0,
        "team_histories_requested": len(team_history_tasks),
        "team_histories_ok": 0,
        "soccer_team_schedules_requested": len(team_schedule_tasks),
        "soccer_team_schedules_ok": 0,
        "tennis_player_logs_requested": len(athlete_log_tasks),
        "tennis_player_logs_ok": 0,
    }
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(
                get_game_preview, sport, league, event_id,
                ["injuries", "probables", "lineups", "markets"],
             ): ("preview", (sport, league, event_id))
            for (sport, league, event_id), (game, direction, sport, league, event_id) in preview_tasks.items()
        }
        futures.update({
            pool.submit(get_team_game_stats, league, team, 20): ("history", (league, team))
            for league, team in team_history_tasks
        })
        futures.update({
            pool.submit(get_team_schedule, sport, league, team_id): ("team_schedule", (sport, league, team_id))
            for sport, league, team_id in team_schedule_tasks
        })
        futures.update({
            pool.submit(get_athlete_gamelog, sport, league, athlete_id): ("athlete_log", (sport, league, athlete_id))
            for sport, league, athlete_id in athlete_log_tasks
        })
        for future in as_completed(futures):
            kind, key = futures[future]
            try:
                result_data = future.result()
                if kind == "preview":
                    game = preview_tasks[key][0]
                    game["mfq_provider_preview"] = result_data
                    game["mfq_preview_prediction_eligible"] = False
                    enrichment["previews_ok"] += 1
                elif kind == "history":
                    history_league, team = key
                    for game, direction, sport, league, event_id in preview_tasks.values():
                        if history_league_map.get((direction, league)) != history_league:
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            candidate = str(team_obj.get("abbrev") or team_obj.get("id") or "").strip()
                            if candidate == team:
                                recent_games = _last20_completed_rows(result_data, date)
                                team_obj["mfq_last20_team_games"] = {
                                    **result_data,
                                    "games": recent_games,
                                } if isinstance(result_data, dict) else {"games": recent_games}
                                team_obj["mfq_last20_team_game_count"] = len(recent_games)
                                team_obj["mfq_last20_history_status"] = "complete_20" if len(recent_games) == 20 else "insufficient_history"
                                team_obj["mfq_last20_history_complete"] = len(recent_games) == 20
                                team_obj["mfq_last20_prediction_eligible"] = False
                    enrichment["team_histories_ok"] += 1
                elif kind == "team_schedule":
                    sport, league, team_id = key
                    last20 = _last20_completed_rows(result_data, date)
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "FOOTBALL" or (game_sport, game_league) != (sport, league):
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("id") or "") == team_id:
                                team_obj["mfq_last20_team_games"] = last20
                                team_obj["mfq_last20_team_schedule_source"] = "sports-leader-mcp get_team schedule"
                                team_obj["mfq_last20_team_schedule_rows"] = len(last20)
                                team_obj["mfq_last20_history_status"] = "complete_20" if len(last20) == 20 else "insufficient_history"
                                team_obj["mfq_last20_history_complete"] = len(last20) == 20
                                team_obj["mfq_last20_prediction_eligible"] = False
                    enrichment["soccer_team_schedules_ok"] += 1
                else:
                    sport, league, athlete_id = key
                    last20 = _last20_completed_rows(result_data, date)
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "TENNIS" or (game_sport, game_league) != (sport, league):
                            continue
                        competitors = game.get("competitors") or [
                            game.get("home") or {}, game.get("away") or {}
                        ]
                        for competitor in competitors:
                            if not isinstance(competitor, dict):
                                continue
                            candidate = str(
                                competitor.get("athleteId")
                                or competitor.get("playerId")
                                or competitor.get("id")
                                or ""
                            ).strip()
                            if candidate == athlete_id:
                                competitor["mfq_last20_player_games"] = last20
                                competitor["mfq_last20_player_log_rows"] = len(last20)
                                competitor["mfq_last20_history_status"] = "complete_20" if len(last20) == 20 else "insufficient_history"
                                competitor["mfq_last20_history_complete"] = len(last20) == 20
                                competitor["mfq_last20_prediction_eligible"] = False
                    enrichment["tennis_player_logs_ok"] += 1
            except (SportsLeaderMCPError, ValueError) as exc:
                if kind == "preview":
                    game = preview_tasks[key][0]
                    game["mfq_provider_preview_error"] = str(exc)[:240]
                elif kind == "history":
                    history_league, team = key
                    for game, direction, sport, league, event_id in preview_tasks.values():
                        if history_league_map.get((direction, league)) != history_league:
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            candidate = str(team_obj.get("abbrev") or team_obj.get("id") or "").strip()
                            if candidate == team:
                                team_obj["mfq_last20_error"] = str(exc)[:240]
                                team_obj["mfq_last20_history_status"] = "provider_error"
                elif kind == "team_schedule":
                    sport, league, team_id = key
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "FOOTBALL" or (game_sport, game_league) != (sport, league):
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("id") or "") == team_id:
                                team_obj["mfq_last20_error"] = str(exc)[:240]
                                team_obj["mfq_last20_history_status"] = "provider_error"
                else:
                    sport, league, athlete_id = key
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "TENNIS" or (game_sport, game_league) != (sport, league):
                            continue
                        game["mfq_athlete_log_error"] = str(exc)[:240]
                        for competitor in game.get("competitors", []) or [game.get("home") or {}, game.get("away") or {}]:
                            if isinstance(competitor, dict) and str(competitor.get("athleteId") or competitor.get("playerId") or competitor.get("id") or "") == athlete_id:
                                competitor["mfq_last20_history_status"] = "provider_error"

    soccer_summary_tasks: dict[tuple[str, str, str], None] = {}
    # Two newest completed match summaries per team; all twenty schedule rows remain
    # attached for form/context, while detailed summaries stay within provider budget.
    for game, direction, sport, league, event_id in preview_tasks.values():
        if direction != "FOOTBALL":
            continue
        for side in ("home", "away"):
            team_obj = game.get(side) or {}
            for row in (team_obj.get("mfq_last20_team_games", []) or [])[:2]:
                if not isinstance(row, dict):
                    continue
                historical_event_id = str(row.get("id") or row.get("eventId") or "").strip()
                if historical_event_id:
                    soccer_summary_tasks[("soccer", league, historical_event_id)] = None

    enrichment["soccer_game_summaries_requested"] = len(soccer_summary_tasks)
    enrichment["soccer_game_summaries_ok"] = 0
    if soccer_summary_tasks:
        # Keep historical game-summary calls in their own provider rate window.
        time.sleep(65)
        with ThreadPoolExecutor(max_workers=4) as pool:
            summary_futures = {
                pool.submit(get_game_summary, sport, league, historical_event_id):
                    (sport, league, historical_event_id)
                for sport, league, historical_event_id in soccer_summary_tasks
            }
            for future in as_completed(summary_futures):
                sport, league, historical_event_id = summary_futures[future]
                try:
                    summary = future.result()
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "FOOTBALL" or game_league != league:
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            for row in team_obj.get("mfq_last20_team_games", []) or []:
                                if str(row.get("id") or row.get("eventId") or "") == historical_event_id:
                                    row["mfq_game_summary"] = summary
                                    row["mfq_game_summary_prediction_eligible"] = False
                    enrichment["soccer_game_summaries_ok"] += 1
                except (SportsLeaderMCPError, ValueError) as exc:
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "FOOTBALL" or game_league != league:
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            for row in team_obj.get("mfq_last20_team_games", []) or []:
                                if str(row.get("id") or row.get("eventId") or "") == historical_event_id:
                                    row["mfq_game_summary_error"] = str(exc)[:240]

    roster_tasks: dict[tuple[str, str, str], None] = {}
    nhl_roster_tasks: dict[str, None] = {}
    league_catalog_tasks: dict[tuple[str, str], None] = {}
    for game, direction, sport, league, event_id in (preview_tasks.values() if include_identity_checks else []):
        if direction == "NHL":
            for side in ("home", "away"):
                team_obj = game.get(side) or {}
                team_abbrev = str(team_obj.get("abbrev") or "").strip().upper()
                if team_abbrev and os.environ.get("MFQ_NHL_RIGHTS_CLEARED", "").strip().lower() == "true":
                    nhl_roster_tasks[team_abbrev] = None
                elif team_abbrev:
                    game["mfq_nhl_official_roster_validation"] = {
                        "status": "blocked_pending_rights_review",
                        "source": "NHL.com",
                        "prediction_eligible": False,
                    }
        elif direction == "NBA":
            for side in ("home", "away"):
                team_obj = game.get(side) or {}
                team_id = str(team_obj.get("id") or "").strip()
                if team_id:
                    roster_tasks[(sport, league, team_id)] = None
        elif direction == "FOOTBALL":
            league_catalog_tasks[(sport, league)] = None

    enrichment.update({
        "rosters_requested": len(roster_tasks),
        "rosters_ok": 0,
        "nhl_official_rosters_requested": len(nhl_roster_tasks),
        "nhl_official_rosters_ok": 0,
        "league_catalogs_requested": len(league_catalog_tasks),
        "league_catalogs_ok": 0,
        "identity_flags": 0,
        "identity_checks_skipped": not include_identity_checks,
        "nba_official_scoreboard_status": "pending",
    })
    nba_scoreboard_status = "not_requested"
    nba_scoreboard_error = None
    nba_games = [
        (game, direction, sport, league, event_id)
        for game, direction, sport, league, event_id in preview_tasks.values()
        if direction == "NBA"
    ]
    nba_rights_cleared = os.environ.get("MFQ_NBA_RIGHTS_CLEARED", "").strip().lower() == "true"
    if nba_games and not nba_rights_cleared:
        nba_scoreboard_status = "blocked_pending_rights_review"
        for game, direction, sport, league, event_id in nba_games:
            game["mfq_nba_official_scoreboard_validation"] = {
                "status": "blocked_pending_rights_review",
                "source": "NBA.com",
                "prediction_eligible": False,
            }
    elif nba_games:
        try:
            scoreboard = get_nba_official_scoreboard(date)
            official_games = scoreboard["games"]
            nba_scoreboard_source = scoreboard["source"]
            official_pairs = {
                frozenset({
                    str((row.get("homeTeam") or {}).get("teamTricode") or "").upper(),
                    str((row.get("awayTeam") or {}).get("teamTricode") or "").upper(),
                }): row
                for row in official_games
            }
            nba_scoreboard_status = "ok"
            for game, direction, sport, league, event_id in nba_games:
                home = _nba_tricode(str((game.get("home") or {}).get("abbrev") or ""))
                away = _nba_tricode(str((game.get("away") or {}).get("abbrev") or ""))
                official = official_pairs.get(frozenset({home, away}))
                game["mfq_nba_official_scoreboard_validation"] = {
                    "status": "match" if official else "not_found",
                    "source": nba_scoreboard_source,
                    "source_url": "https://stats.nba.com/stats/scoreboardv3",
                    "official_game_id": official.get("gameId") if official else None,
                    "official_game_time_utc": official.get("gameTimeUTC") if official else None,
                    "prediction_eligible": False,
                }
                if not official:
                    game.setdefault("mfq_data_qc_flags", []).append("NBA_GAME_NOT_IN_OFFICIAL_SCOREBOARD")
        except SportsLeaderMCPError as exc:
            nba_scoreboard_status = "unavailable"
            nba_scoreboard_error = str(exc)[:240]
            for game, direction, sport, league, event_id in nba_games:
                game["mfq_nba_official_scoreboard_validation"] = {
                    "status": "unavailable",
                    "source": "NBA.com",
                    "prediction_eligible": False,
                }

    enrichment["nba_official_scoreboard_status"] = nba_scoreboard_status
    enrichment["nba_official_scoreboard_error"] = nba_scoreboard_error
    if include_identity_checks and (roster_tasks or league_catalog_tasks):
        # Wait for the sports-leader shared request window to reset before
        # requesting provider rosters and league membership.
        time.sleep(65)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(get_team_roster, sport, league, team_id): ("nba_roster", (sport, league, team_id))
            for sport, league, team_id in roster_tasks
        }
        futures.update({
            pool.submit(get_official_nhl_roster, team_abbrev): ("nhl_roster", team_abbrev)
            for team_abbrev in nhl_roster_tasks
        })
        futures.update({
            pool.submit(get_teams, sport, league): ("league_catalog", (sport, league))
            for sport, league in league_catalog_tasks
        })
        for future in as_completed(futures):
            kind, key = futures[future]
            try:
                result_data = future.result()
                if kind == "nba_roster":
                    sport, league, team_id = key
                    names = _collect_names(result_data)
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "NBA" or (game_sport, game_league) != (sport, league):
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("id") or "") != team_id:
                                continue
                            flags = []
                            injury_checks = []
                            if len(names) >= 5:
                                injuries = list(team_obj.get("keyInjuries") or [])
                                preview = game.get("mfq_provider_preview") or {}
                                preview_injuries = (preview.get("injuries") or {}).get(side) or []
                                if isinstance(preview_injuries, list):
                                    injuries.extend(preview_injuries)
                                seen_injuries = set()
                                for injury in injuries:
                                    if not isinstance(injury, dict):
                                        continue
                                    player = str(injury.get("player") or injury.get("name") or "").strip()
                                    normalized = _normalize_person_name(player) if player else ""
                                    if not normalized or normalized in seen_injuries:
                                        continue
                                    seen_injuries.add(normalized)
                                    on_roster = normalized in names
                                    injury_checks.append({"player": player, "on_roster": on_roster})
                                    if not on_roster:
                                        flags.append("INJURY_PLAYER_NOT_ON_TEAM_ROSTER")
                            team_obj["mfq_roster_name_count"] = len(names)
                            team_obj["mfq_identity_validation"] = {
                                "roster_source": "sports-leader-mcp team roster",
                                "roster_status": "verified" if len(names) >= 5 else "insufficient_roster_data",
                                "injury_players": injury_checks,
                                "flags": sorted(set(flags)),
                                "prediction_eligible": False,
                            }
                            if flags:
                                game.setdefault("mfq_data_qc_flags", [])
                                game["mfq_data_qc_flags"].extend(flag for flag in flags if flag not in game["mfq_data_qc_flags"])
                            enrichment["identity_flags"] += len(flags)
                    enrichment["rosters_ok"] += 1
                elif kind == "nhl_roster":
                    team_abbrev = key
                    names = result_data
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "NHL":
                            continue
                        preview = game.get("mfq_provider_preview") or {}
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("abbrev") or "").strip().upper() != team_abbrev:
                                continue
                            probable = (preview.get("probables") or {}).get(side) or {}
                            goalie_name = str(probable.get("player") or probable.get("name") or "").strip()
                            explicit_status = str(probable.get("status") or probable.get("designation") or "").strip().lower()
                            confirmed = (
                                probable.get("confirmed") is True
                                or probable.get("isConfirmed") is True
                                or explicit_status in {"confirmed", "starting", "starter_confirmed", "confirmed_starter"}
                            )
                            goalie_status = "not_listed"
                            flags = []
                            if goalie_name:
                                on_roster = _normalize_person_name(goalie_name) in names
                                if not on_roster:
                                    goalie_status = "not_found_on_official_roster"
                                    flags.append("GOALIE_NOT_ON_OFFICIAL_NHL_ROSTER")
                                elif confirmed:
                                    goalie_status = "confirmed_on_official_roster"
                                else:
                                    goalie_status = "probable_only_not_confirmed"
                            if goalie_status != "confirmed_on_official_roster":
                                flags.append("NHL_STARTER_NOT_CONFIRMED")
                            injuries = list(team_obj.get("keyInjuries") or [])
                            preview_injuries = (preview.get("injuries") or {}).get(side) or []
                            if isinstance(preview_injuries, list):
                                injuries.extend(preview_injuries)
                            injury_checks = []
                            seen_injuries = set()
                            for injury in injuries:
                                if not isinstance(injury, dict):
                                    continue
                                player = str(injury.get("player") or injury.get("name") or "").strip()
                                normalized = _normalize_person_name(player) if player else ""
                                if not normalized or normalized in seen_injuries:
                                    continue
                                seen_injuries.add(normalized)
                                on_roster = normalized in names
                                injury_checks.append({"player": player, "on_official_roster": on_roster})
                                if not on_roster:
                                    flags.append("INJURY_PLAYER_NOT_ON_OFFICIAL_NHL_ROSTER")
                            team_obj["mfq_roster_name_count"] = len(names)
                            team_obj["mfq_roster_source_url"] = f"https://api-web.nhle.com/v1/roster/{team_abbrev}/current"
                            team_obj["mfq_identity_validation"] = {
                                "roster_source": "NHL official API",
                                "roster_status": "verified",
                                "starting_goalie": {"name": goalie_name, "status": goalie_status, "confirmed": confirmed if goalie_name else False},
                                "injury_players": injury_checks,
                                "flags": sorted(set(flags)),
                                "prediction_eligible": False,
                            }
                            if flags:
                                game.setdefault("mfq_data_qc_flags", [])
                                game["mfq_data_qc_flags"].extend(flag for flag in flags if flag not in game["mfq_data_qc_flags"])
                            enrichment["identity_flags"] += len(flags)
                    enrichment["nhl_official_rosters_ok"] += 1
                else:
                    sport, league = key
                    team_ids = _collect_team_ids(result_data)
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if (game_sport, game_league) != (sport, league):
                            continue
                        membership = {}
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            team_id = str(team_obj.get("id") or "")
                            membership[side] = team_id in team_ids if team_ids else None
                            if team_ids and not membership[side]:
                                game.setdefault("mfq_data_qc_flags", []).append("TEAM_NOT_IN_LEAGUE_CATALOG")
                        game["mfq_league_membership_validation"] = {
                            "team_ids_found": len(team_ids),
                            "home_away": membership,
                            "prediction_eligible": False,
                        }
                    enrichment["league_catalogs_ok"] += 1
            except (SportsLeaderMCPError, ValueError) as exc:
                if kind == "nba_roster":
                    sport, league, team_id = key
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "NBA" or (game_sport, game_league) != (sport, league):
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("id") or "") == team_id:
                                team_obj["mfq_roster_error"] = str(exc)[:240]
                elif kind == "nhl_roster":
                    team_abbrev = key
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if direction != "NHL":
                            continue
                        for side in ("home", "away"):
                            team_obj = game.get(side) or {}
                            if str(team_obj.get("abbrev") or "").strip().upper() == team_abbrev:
                                team_obj["mfq_roster_error"] = str(exc)[:240]
                else:
                    sport, league = key
                    for game, direction, game_sport, game_league, event_id in preview_tasks.values():
                        if (game_sport, game_league) == (sport, league):
                            game["mfq_league_membership_error"] = str(exc)[:240]

    # KHL Webcaster and FIVB VIS adapters are gated until commercial-use rights
    # and hosted-processing permission are documented. Do not fetch by default.
    khl_enabled = os.environ.get("MFQ_ENABLE_KHL_WEBCASTER", "").strip().lower() == "true"
    fivb_enabled = os.environ.get("MFQ_ENABLE_FIVB_VIS", "").strip().lower() == "true"

    if khl_enabled:
        try:
            khl_result = fetch_khl_matches(date)
            khl_matches = khl_result["matches"]
            output["KHL"] = {
                "status": "research_only_not_prediction_eligible" if khl_matches else "no_games_in_scope",
                "source": khl_result["source"],
                "source_url": khl_result["source_url"],
                "scope_note": khl_result["scope"],
                "season": khl_result["season"],
                "stage_id": khl_result["stage_id"],
                "tournament_id": khl_result["tournament_id"],
                "leagues": [{
                    "sport": "hockey",
                    "league": "KHL",
                    "status": "research_only" if khl_matches else "no_games",
                    "data": {"gameCount": len(khl_matches), "games": khl_matches},
                }],
                "last20_history_status": "not_implemented",
                "prediction_eligible": False,
            }
            enrichment["khl_webcaster_status"] = output["KHL"]["status"]
            enrichment["khl_webcaster_matches"] = len(khl_matches)
        except KHLWebcasterError as exc:
            output["KHL"] = {
                "status": "source_unavailable",
                "source": "KHL Webcaster official",
                "source_url": "https://khl.api.webcaster.pro/api/khl_mobile/events_v2.json",
                "scope_note": "KHL regular-season Webcaster schedule; internal research only",
                "error": str(exc)[:240],
                "leagues": [],
                "last20_history_status": "not_implemented",
                "prediction_eligible": False,
            }
            enrichment["khl_webcaster_status"] = "source_unavailable"
            enrichment["khl_webcaster_matches"] = 0
    else:
        output["KHL"] = {
            "status": "blocked_pending_rights_review",
            "source": "KHL Webcaster official (not queried)",
            "source_url": "https://khl.api.webcaster.pro/api/khl_mobile/events_v2.json",
            "scope_note": "No hosted fetch or model ingestion until owner-rights and sanctions review is documented.",
            "leagues": [],
            "last20_history_status": "not_implemented",
            "prediction_eligible": False,
        }
        enrichment["khl_webcaster_status"] = "blocked_pending_rights_review"
        enrichment["khl_webcaster_matches"] = 0

    if fivb_enabled:
        try:
            fivb_result = fetch_fivb_matches(date)
            fivb_matches = fivb_result["matches"]
            output["VOLLEYBALL"] = {
                "status": "research_only_not_prediction_eligible" if fivb_matches else "no_matches_in_fivb_scope",
                "source": fivb_result["source"],
                "source_url": fivb_result["source_url"],
                "scope_note": fivb_result["scope"],
                "leagues": [{
                    "sport": "volleyball",
                    "league": "FIVB VIS",
                    "status": "research_only" if fivb_matches else "no_matches",
                    "data": {"gameCount": len(fivb_matches), "games": fivb_matches},
                }],
                "last20_history_status": "not_implemented",
                "prediction_eligible": False,
            }
            enrichment["fivb_volleyball_status"] = output["VOLLEYBALL"]["status"]
            enrichment["fivb_volleyball_matches"] = len(fivb_matches)
        except FIVBVisError as exc:
            output["VOLLEYBALL"] = {
                "status": "source_unavailable",
                "source": "FIVB VIS official",
                "source_url": "https://www.fivb.org/VisSDK/VisWebService/Requests.html",
                "scope_note": "FIVB-organized competitions; not exhaustive for domestic leagues",
                "error": str(exc)[:240],
                "leagues": [],
                "last20_history_status": "not_implemented",
                "prediction_eligible": False,
            }
            enrichment["fivb_volleyball_status"] = "source_unavailable"
            enrichment["fivb_volleyball_matches"] = 0
    else:
        output["VOLLEYBALL"] = {
            "status": "blocked_pending_rights_review",
            "source": "FIVB VIS official (not queried)",
            "source_url": "https://www.fivb.org/VisSDK/VisWebService/Requests.html",
            "scope_note": "No hosted fetch or model ingestion until commercial-use rights are documented.",
            "leagues": [],
            "last20_history_status": "not_implemented",
            "prediction_eligible": False,
        }
        enrichment["fivb_volleyball_status"] = "blocked_pending_rights_review"
        enrichment["fivb_volleyball_matches"] = 0

    for direction, result in output.items():
        leagues = result.get("leagues", [])
        if result.get("source") in {"FIVB VIS official", "KHL Webcaster official"}:
            continue
        if result["status"] in {"not_supported_by_provider", "blocked_pending_rights_review"}:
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
        "enrichment": enrichment,
        "prediction_eligible": False,
    }
