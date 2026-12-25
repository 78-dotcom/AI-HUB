"""Authenticated Tavily web search for AI HUB."""
from __future__ import annotations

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
def _require_session(request: Request) -> None:
    from web_app import require_session
    require_session(request)


def _api_key() -> str:
    return os.getenv("TAVILY_API_KEY", "").strip()


class SearchBody(BaseModel):
    query: str = Field(min_length=2, max_length=MAX_QUERY_LENGTH)
    max_results: int = Field(default=5, ge=1, le=MAX_RESULTS)
    search_depth: str = Field(default="basic", pattern="^(basic|advanced)$")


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


@router.get("/status")
async def search_status(request: Request) -> dict[str, Any]:
    _require_session(request)
    return {
        "provider": "Tavily",
        "configured": bool(_api_key()),
        "max_results": MAX_RESULTS,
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

