"""Authenticated Tavily search and Match-Factor discovery ingestion."""
from __future__ import annotations

import asyncio
import os
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/search", tags=["Web Search"])
TAVILY_URL = "https://api.tavily.com/search"
MAX_QUERY_LENGTH = 500
MAX_RESULTS = 8
DISCOVERY_DIRECTIONS = (
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB",
)
DISCOVERY_QUERY_VERSION = "open-license-and-rights-v2"

DISCOVERY_QUERIES: dict[str, tuple[str, str]] = {
    "NHL": (
        "NHL",
        "NHL.com official statistics terms of use plus open-license hockey historical game logs, box scores and play-by-play datasets with commercial reuse rights",
    ),
    "NBA": (
        "NBA",
        "NBA.com official stats archive terms plus open-license basketball historical game logs and box-score datasets CC0 CC-BY commercial reuse",
    ),
    "KHL": (
        "KHL",
        "KHL.ru official statistics terms plus independently maintained open-license KHL historical game results and player team statistics",
    ),
    "FOOTBALL": (
        "FOOTBALL",
        "OpenFootball CC0 OpenLigaDB ODbL and other open-license major football league historical fixtures results match statistics commercial reuse",
    ),
    "TENNIS": (
        "TENNIS",
        "ATP WTA ITF official statistics terms plus open-license tennis match results and player statistics datasets CC-BY commercial reuse",
    ),
    "AMERICAN_FOOTBALL": (
        "NFL_NCAA",
        "nflverse CC-BY 4.0 NFL play-by-play player game statistics and open-license NCAA college football historical datasets commercial reuse",
    ),
    "VOLLEYBALL": (
        "VOLLEYBALL",
        "FIVB Volleyball World NCAA official statistics terms plus open-license volleyball historical match results and player statistics datasets",
    ),
    "MLB": (
        "MLB",
        "Retrosheet commercial-use data license attribution MLB historical game logs box scores play-by-play CSV plus independent open-license baseball datasets",
    ),
}


def _require_session(request: Request) -> None:
    from web_app import require_session
    require_session(request)


def _api_key() -> str:
    return os.getenv("TAVILY_API_KEY", "").strip()


def _bridge_config() -> tuple[str, str, str]:
    base = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    api_key = os.getenv("SUPABASE_ANON_KEY", "").strip()
    token = os.getenv("AI_HUB_DB_BRIDGE_TOKEN", "").strip()
    if not base or not api_key or len(token) != 64:
        raise HTTPException(
            status_code=503,
            detail="Match-Factor discovery storage is not configured.",
        )
    return base, api_key, token


class SearchBody(BaseModel):
    query: str = Field(min_length=2, max_length=MAX_QUERY_LENGTH)
    max_results: int = Field(default=5, ge=1, le=MAX_RESULTS)
    search_depth: str = Field(default="basic", pattern="^(basic|advanced)$")


class DiscoveryBody(BaseModel):
    # The public discovery endpoint is always a full eight-direction sweep.
    # Clients cannot narrow this request to a partial sports subset.
    max_results: int = Field(default=5, ge=1, le=MAX_RESULTS)
    search_depth: str = Field(default="advanced", pattern="^(basic|advanced)$")


def _normalize_result(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    url = item.get("url")
    if not isinstance(url, str):
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    return {
        "title": str(item.get("title") or "").strip()[:500],
        "url": url.strip()[:2048],
        "content": str(item.get("content") or "").strip()[:6000],
        "score": item.get("score") if isinstance(item.get("score"), (int, float)) else None,
        "published_date": str(item.get("published_date") or "").strip()[:80],
    }


async def _search_tavily(
    client: httpx.AsyncClient, api_key: str, query: str,
    max_results: int, search_depth: str,
) -> tuple[list[dict[str, Any]], str | None]:
    payload = {
        "api_key": api_key,
        "query": query,
        "search_depth": search_depth,
        "topic": "general",
        "max_results": max_results,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }
    try:
        response = await client.post(TAVILY_URL, json=payload)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            return [], "Tavily rejected the configured API key."
        if status == 429:
            return [], "Tavily request quota reached."
        return [], f"Tavily returned HTTP {status}."
    except (httpx.HTTPError, ValueError):
        return [], "Tavily search request failed."
    raw = data.get("results", []) if isinstance(data, dict) else []
    results = [
        normalized for item in raw
        if (normalized := _normalize_result(item)) is not None
    ] if isinstance(raw, list) else []
    return results[:max_results], None


async def _persist_discoveries(
    client: httpx.AsyncClient, base: str, api_key: str, token: str,
    direction: str, competition_code: str, query: str,
    results: list[dict[str, Any]],
) -> dict[str, int]:
    response = await client.post(
        f"{base}/functions/v1/mfq-tavily-ingest",
        headers={
            "apikey": api_key,
            "Authorization": f"Bearer {api_key}",
            "x-ai-hub-db-token": token,
            "Content-Type": "application/json",
        },
        json={
            "direction": direction,
            "competition_code": competition_code,
            "query": query,
            "results": results,
        },
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not data.get("ok"):
        raise ValueError("Discovery storage returned an unexpected response.")
    return {
        "inserted": int(data.get("inserted", 0)),
        "duplicates": int(data.get("duplicates", 0)),
    }


@router.get("/status")
async def search_status(request: Request) -> dict[str, Any]:
    _require_session(request)
    return {
        "provider": "Tavily",
        "configured": bool(_api_key()),
        "max_results": MAX_RESULTS,
        "match_factor_discovery_directions": len(DISCOVERY_DIRECTIONS),
    }


@router.post("")
async def search(body: SearchBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    api_key = _api_key()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Web search is not configured. Add TAVILY_API_KEY in Render environment settings.",
        )
    payload = {
        "api_key": api_key,
        "query": body.query.strip(),
        "search_depth": body.search_depth,
        "topic": "general",
        "max_results": body.max_results,
        "include_answer": True,
        "include_raw_content": False,
        "include_images": False,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=8.0)) as client:
            response = await client.post(TAVILY_URL, json=payload)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status in (401, 403):
            detail = "Tavily rejected the configured API key. Check TAVILY_API_KEY in Render."
        elif status == 429:
            detail = "Tavily request limit reached. Check the Tavily account quota."
        else:
            detail = f"Tavily returned HTTP {status}."
        raise HTTPException(status_code=502, detail=detail) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not reach Tavily. Please try again.") from exc

    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="Tavily returned an unexpected response.")
    raw_results = data.get("results", [])
    results = [
        normalized for item in raw_results
        if (normalized := _normalize_result(item)) is not None
    ] if isinstance(raw_results, list) else []
    answer = data.get("answer")
    return {
        "provider": "Tavily",
        "query": body.query.strip(),
        "answer": str(answer).strip()[:8000] if isinstance(answer, str) and answer.strip() else None,
        "results": results[:body.max_results],
        "response_time": data.get("response_time"),
    }


async def run_match_factor_discovery(
    directions: list[str] | None = None,
    max_results: int = 5,
    search_depth: str = "advanced",
) -> dict[str, Any]:
    """Server-side discovery worker; callers must enforce their own authorization."""
    api_key = _api_key()
    if not api_key:
        raise HTTPException(status_code=503, detail="Tavily is not configured.")
    base, supabase_key, bridge_token = _bridge_config()
    selected = [value.strip().upper() for value in (directions or list(DISCOVERY_DIRECTIONS))]
    if not selected or len(set(selected)) != len(selected) or any(
        direction not in DISCOVERY_QUERIES for direction in selected
    ):
        raise HTTPException(status_code=400, detail="Directions must be unique supported Match-Factor directions.")
    if not 1 <= max_results <= MAX_RESULTS or search_depth not in {"basic", "advanced"}:
        raise HTTPException(status_code=400, detail="Invalid discovery search limits.")

    semaphore = asyncio.Semaphore(2)
    async with httpx.AsyncClient(timeout=httpx.Timeout(35.0, connect=8.0)) as client:
        async def run_direction(direction: str) -> dict[str, Any]:
            competition_code, query = DISCOVERY_QUERIES[direction]
            async with semaphore:
                results, error = await _search_tavily(client, api_key, query, max_results, search_depth)
            if error:
                return {"direction": direction, "competition_code": competition_code, "query": query,
                        "found": 0, "inserted": 0, "duplicates": 0, "status": "search_failed", "error": error}
            try:
                stored = await _persist_discoveries(
                    client, base, supabase_key, bridge_token, direction, competition_code, query, results
                ) if results else {"inserted": 0, "duplicates": 0}
            except (httpx.HTTPError, ValueError):
                return {"direction": direction, "competition_code": competition_code, "query": query,
                        "found": len(results), "inserted": 0, "duplicates": 0, "status": "storage_failed",
                        "error": "Could not save discovery candidates to Supabase."}
            return {"direction": direction, "competition_code": competition_code, "query": query,
                    "found": len(results), **stored,
                    "status": "saved" if stored["inserted"] or stored["duplicates"] else "no_results"}

        outcomes = await asyncio.gather(*(run_direction(direction) for direction in selected))
    return {
        "provider": "Tavily", "mode": "discovery_only",
        "query_version": DISCOVERY_QUERY_VERSION,
        "directions_requested": len(selected),
        "directions": list(outcomes),
        "totals": {
            "found": sum(item["found"] for item in outcomes),
            "inserted": sum(item["inserted"] for item in outcomes),
            "duplicates": sum(item["duplicates"] for item in outcomes),
            "failed": sum(item["status"].endswith("_failed") for item in outcomes),
        },
        "eligibility_note": (
            "These are discovery candidates only. Tavily is not the underlying sports data owner; "
            "no candidate is rights-approved, independently QC-verified, or eligible for predictions/backtests."
        ),
    }


@router.post("/mfq-discover")
async def match_factor_discover(body: DiscoveryBody, request: Request) -> dict[str, Any]:
    """Search all eight directions and append discoveries to the candidate-only ledger."""
    _require_session(request)
    return await run_match_factor_discovery(
        list(DISCOVERY_DIRECTIONS), body.max_results, body.search_depth
    )
