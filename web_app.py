from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import logging
import math
import os
import re
import time
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text

from accounts import _bridge_call, _bridge_configured, _database_url, _engine, account_user, revoke_account_session, router as accounts_router
from conversations import persist_chat, router as conversations_router
from web.tavily_search_api import router as tavily_search_router
from collective_intelligence import router as collective_router
from research import router as research_router
from model_compare import router as compare_router
from evolution_lab import router as evolution_router
from intelligence import public_routing_payload, select_model

load_dotenv()

APP_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(APP_DIR, "web")
SESSION_COOKIE = "aihub_session"
SESSION_TTL = 60 * 60 * 24 * 7
MAX_HISTORY = 20
MAX_TEXT = 12000
LOGIN_WINDOW = 15 * 60
LOGIN_MAX_FAILURES = 5
_login_failures: dict[str, list[float]] = {}

app = FastAPI(title="AI HUB", version="0.2.0")
logger = logging.getLogger("aihub")
logger.setLevel(logging.INFO)
app.include_router(accounts_router)
app.include_router(conversations_router)
app.include_router(tavily_search_router)
app.include_router(collective_router)
app.include_router(research_router)
app.include_router(compare_router)
app.include_router(evolution_router)
app.mount("/assets", StaticFiles(directory=WEB_DIR), name="assets")


@app.on_event("startup")
async def verify_tavily_connection():
    """Optional one-shot live integration check; never exposes the API key or search data."""
    if os.getenv("TAVILY_STARTUP_SMOKE_TEST", "").strip() != "1":
        return
    api_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not api_key:
        print("[tavily-smoke] FAILED: API key is not configured", flush=True)
        return
    payload = {
        "api_key": api_key,
        "query": "AI HUB Tavily connectivity smoke test",
        "search_depth": "basic",
        "topic": "general",
        "max_results": 1,
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as client:
            response = await client.post("https://api.tavily.com/search", json=payload)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("Unexpected Tavily response")
        print(
            "[tavily-smoke] PASSED; results=%s; response_time=%s"
            % (len(data["results"]), data.get("response_time")),
            flush=True,
        )
    except httpx.HTTPStatusError as exc:
        print("[tavily-smoke] FAILED; HTTP status=%s" % exc.response.status_code, flush=True)
    except (httpx.HTTPError, ValueError) as exc:
        print("[tavily-smoke] FAILED; error=%s" % type(exc).__name__, flush=True)


@app.on_event("startup")
async def verify_supabase_bridge():
    if not _bridge_configured():
        logger.warning("Supabase account database bridge is not configured")
        return
    try:
        result = _bridge_call("self_test")
        logger.info("Supabase bridge CRUD and rollback checks passed; checks=%s", result.get("checks", []))
    except HTTPException as exc:
        logger.error("Supabase account database bridge check failed; status=%s", exc.status_code)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    if os.getenv("RENDER"):
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


def _login_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _recent_login_failures(key: str, now: float | None = None) -> list[float]:
    current = time.time() if now is None else now
    recent = [stamp for stamp in _login_failures.get(key, []) if current - stamp < LOGIN_WINDOW]
    if recent:
        _login_failures[key] = recent
    else:
        _login_failures.pop(key, None)
    return recent


def _expand_env(value: str) -> str:
    match = re.fullmatch(r"\$\{([A-Z0-9_]+)\}", value.strip())
    return os.getenv(match.group(1), "") if match else value


def load_models() -> dict[str, dict[str, Any]]:
    try:
        providers = json.loads(os.getenv("AI_PROVIDERS_JSON", "[]"))
    except json.JSONDecodeError as exc:
        raise RuntimeError("AI_PROVIDERS_JSON must be valid JSON") from exc
    if not isinstance(providers, list):
        raise RuntimeError("AI_PROVIDERS_JSON must be a JSON array")

    if not providers and os.getenv("OPENROUTER_API_KEY", "").strip():
        providers = [{
            "id": "openrouter",
            "name": "OpenRouter",
            "base_url": os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
            "api_key": "${OPENROUTER_API_KEY}",
            "models": [os.getenv("OPENROUTER_MODEL", "openai/gpt-4.1-mini")],
        }]

    models: dict[str, dict[str, Any]] = {}
    for provider in providers:
        if not isinstance(provider, dict):
            continue
        pid = str(provider.get("id", "")).strip()
        name = str(provider.get("name", pid)).strip()
        base = str(provider.get("base_url", "")).strip().rstrip("/")
        key = _expand_env(str(provider.get("api_key", ""))).strip()
        entries = provider.get("models", [])
        if not pid or not base or not key or not isinstance(entries, list):
            continue
        for item in entries:
            metadata = item if isinstance(item, dict) else {}
            model = str(metadata.get("id", metadata.get("model", "")) if metadata else item).strip()
            if not model:
                continue
            capabilities = metadata.get("capabilities", [])
            input_modalities = metadata.get("input_modalities", ["text"])
            output_modalities = metadata.get("output_modalities", ["text"])
            if not isinstance(capabilities, list):
                capabilities = []
            if not isinstance(input_modalities, list):
                input_modalities = ["text"]
            if not isinstance(output_modalities, list):
                output_modalities = ["text"]
            clean_strings = lambda values: list(dict.fromkeys(
                str(value).strip().lower() for value in values
                if isinstance(value, str) and value.strip()
            ))
            context_window = metadata.get("context_window")
            if not isinstance(context_window, int) or isinstance(context_window, bool) or context_window < 1:
                context_window = None
            models[f"{pid}:{model}"] = {
                "id": f"{pid}:{model}", "provider": pid, "provider_name": name,
                "model": model, "display_name": str(metadata.get("name", model)).strip() or model,
                "description": str(metadata.get("description", "")).strip()[:300],
                "category": str(metadata.get("category", "general")).strip().lower() or "general",
                "capabilities": clean_strings(capabilities),
                "input_modalities": clean_strings(input_modalities),
                "output_modalities": clean_strings(output_modalities),
                "context_window": context_window,
                "input_cost_per_1m_usd": metadata.get("input_cost_per_1m_usd"),
                "output_cost_per_1m_usd": metadata.get("output_cost_per_1m_usd"),
                "base_url": base, "api_key": key,
            }
    # Explicit zero-cost Evolution Lab catalogue. The :free suffix pins requests
    # to free endpoints; no paid fallback model is configured for these entries.
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if openrouter_key:
        free_models = (
            ("nvidia/nemotron-3.5-super-vl:free", "NVIDIA Nemotron 3.5 Super VL (free)"),
            ("z-ai/glm-5.3:free", "Z.ai GLM 5.3 (free)"),
        )
        for model_id, display_name in free_models:
            model_key = f"openrouter-free:{model_id}"
            models[model_key] = {
                "id": model_key, "provider": "openrouter-free",
                "provider_name": "OpenRouter Free", "model": model_id,
                "display_name": display_name,
                "description": "Pinned OpenRouter :free endpoint; no paid fallback.",
                "category": "reasoning", "capabilities": [],
                "input_modalities": ["text"], "output_modalities": ["text"],
                "context_window": None,
                "input_cost_per_1m_usd": 0.0, "output_cost_per_1m_usd": 0.0,
                "base_url": os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/"),
                "api_key": openrouter_key,
            }
    return models


def _extract_assistant_text(data: Any) -> str:
    """Normalize common OpenAI-compatible text response shapes."""
    if not isinstance(data, dict):
        raise ValueError("Invalid provider response")
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Provider response has no choices")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise ValueError("Provider response has no assistant message")
    content = message.get("content")
    if isinstance(content, str):
        answer = content.strip()
    elif isinstance(content, list):
        text_parts = []
        for part in content:
            if isinstance(part, str):
                text_parts.append(part)
            elif isinstance(part, dict) and part.get("type") in {"text", "output_text"}:
                value = part.get("text")
                if isinstance(value, str):
                    text_parts.append(value)
        answer = "".join(text_parts).strip()
    else:
        answer = ""
    if not answer:
        raise ValueError("Provider returned no text content")
    return answer


def _session_secret() -> str:
    return os.getenv("HUB_SESSION_SECRET", "").strip()


def _signature(payload: str) -> str:
    return hmac.new(_session_secret().encode(), payload.encode(), hashlib.sha256).hexdigest()


def _make_session() -> str:
    payload = base64.urlsafe_b64encode(str(int(time.time())).encode()).decode().rstrip("=")
    return f"{payload}.{_signature(payload)}"


def _valid_session(request: Request) -> bool:
    secret = _session_secret()
    token = request.cookies.get(SESSION_COOKIE, "")
    if not secret or "." not in token:
        return False
    payload, supplied = token.rsplit(".", 1)
    if not hmac.compare_digest(_signature(payload), supplied):
        return False
    try:
        issued = int(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)).decode())
    except (ValueError, UnicodeDecodeError):
        return False
    age = int(time.time()) - issued
    return 0 <= age <= SESSION_TTL


def require_session(request: Request) -> None:
    if not _valid_session(request) and not account_user(request):
        raise HTTPException(status_code=401, detail="Please sign in to AI HUB.")


class LoginBody(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class ImageAttachment(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    data_url: str = Field(min_length=32, max_length=1_500_000)


class ChatBody(BaseModel):
    model: str = Field(min_length=1, max_length=200)
    messages: list[dict[str, str]] = Field(min_length=1, max_length=MAX_HISTORY)
    conversation_id: str | None = Field(default=None, max_length=36)
    system_prompt: str | None = Field(default=None, max_length=8000)
    images: list[ImageAttachment] = Field(default_factory=list, max_length=2)


class RoutingBody(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    preferred_model: str | None = Field(default=None, max_length=200)
    requires_vision: bool = False


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(os.path.join(WEB_DIR, "index.html"))


@app.get("/collective")
async def collective_page() -> FileResponse:
    return FileResponse(os.path.join(WEB_DIR, "collective.html"))


@app.get("/research")
async def research_page() -> FileResponse:
    return FileResponse(os.path.join(WEB_DIR, "research.html"))


@app.get("/compare")
async def compare_page() -> FileResponse:
    return FileResponse(os.path.join(WEB_DIR, "compare.html"))


@app.get("/evolution")
async def evolution_page() -> FileResponse:
    return FileResponse(os.path.join(WEB_DIR, "evolution.html"))



@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": "AI HUB"}


@app.get("/api/session")
async def session_status(request: Request) -> dict[str, bool]:
    return {"authenticated": _valid_session(request) or bool(account_user(request))}


@app.post("/api/login")
async def login(body: LoginBody, request: Request, response: Response) -> dict[str, bool]:
    expected = os.getenv("HUB_ACCESS_PASSWORD", "")
    if not expected or not _session_secret():
        raise HTTPException(status_code=503, detail="AI HUB access is not configured yet.")
    key = _login_key(request)
    now = time.time()
    failures = _recent_login_failures(key, now)
    if len(failures) >= LOGIN_MAX_FAILURES:
        retry_after = max(1, int(LOGIN_WINDOW - (now - failures[0])))
        raise HTTPException(
            status_code=429,
            detail="Too many sign-in attempts. Please wait before trying again.",
            headers={"Retry-After": str(retry_after)},
        )
    if not hmac.compare_digest(body.password, expected):
        _login_failures[key] = [*failures, now]
        raise HTTPException(status_code=401, detail="Incorrect password.")
    _login_failures.pop(key, None)
    secure_cookie = bool(os.getenv("RENDER")) or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(
        SESSION_COOKIE, _make_session(), httponly=True, secure=secure_cookie,
        samesite="lax", max_age=SESSION_TTL, path="/",
    )
    return {"authenticated": True}


@app.post("/api/logout")
async def logout(request: Request, response: Response) -> dict[str, bool]:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    revoke_account_session(request, response)
    return {"authenticated": False}


@app.get("/api/models")
async def models(request: Request) -> dict[str, Any]:
    require_session(request)
    configured = load_models()
    public_models = []
    for item in configured.values():
        public = {
            key: item[key]
            for key in (
                "id", "provider", "provider_name", "model", "display_name",
                "description", "category", "capabilities", "input_modalities",
                "output_modalities", "context_window",
            )
            if key in item
        }
        input_price = item.get("input_cost_per_1m_usd")
        output_price = item.get("output_cost_per_1m_usd")
        public["input_cost_per_1m_usd"] = input_price
        public["output_cost_per_1m_usd"] = output_price
        public["pricing_configured"] = (
            isinstance(input_price, (int, float)) and not isinstance(input_price, bool)
            and isinstance(output_price, (int, float)) and not isinstance(output_price, bool)
            and math.isfinite(float(input_price)) and math.isfinite(float(output_price))
            and float(input_price) >= 0 and float(output_price) >= 0
        )
        public_models.append(public)
    return {"models": public_models, "default": os.getenv("DEFAULT_MODEL", "") or (public_models[0]["id"] if public_models else "")}


@app.get("/api/models/fallbacks")
async def model_fallbacks(request: Request, model: str) -> dict[str, Any]:
    """List user-selectable alternatives; never invokes another provider."""
    require_session(request)
    configured = load_models()
    failed = configured.get(model)
    if not failed:
        raise HTTPException(status_code=404, detail="The original model is no longer configured.")
    needs_vision = _supports_vision(failed)
    alternatives = []
    for item in configured.values():
        if item.get("id") == model or item.get("provider") == failed.get("provider"):
            continue
        if needs_vision and not _supports_vision(item):
            continue
        input_price = item.get("input_cost_per_1m_usd")
        output_price = item.get("output_cost_per_1m_usd")
        pricing_configured = all(
            isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(float(value)) and float(value) >= 0
            for value in (input_price, output_price)
        )
        alternatives.append({
            "id": item.get("id"),
            "provider_name": item.get("provider_name", item.get("provider", "")),
            "display_name": item.get("display_name", item.get("model", "")),
            "pricing_configured": pricing_configured,
            "input_cost_per_1m_usd": input_price if pricing_configured else None,
            "output_cost_per_1m_usd": output_price if pricing_configured else None,
        })
    return {"models": alternatives, "automatic_retry": False}


@app.post("/api/intelligence/route")
async def intelligence_route(body: RoutingBody, request: Request) -> dict[str, Any]:
    require_session(request)
    configured = load_models()
    decision = select_model(configured, body.prompt, body.preferred_model, requires_vision=body.requires_vision)
    return public_routing_payload(decision, configured, requires_vision=body.requires_vision)


def _supports_vision(model: dict[str, Any]) -> bool:
    values = set()
    for key in ("input_modalities", "capabilities"):
        raw = model.get(key, [])
        if isinstance(raw, (list, tuple, set)):
            values.update(str(item).strip().lower() for item in raw)
    return bool(values.intersection({"image", "vision", "image_input"}))


def _validate_image_data_url(data_url: str) -> str:
    match = re.fullmatch(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/]+={0,2})", data_url)
    if not match:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG and WebP image data is supported.")
    try:
        raw = base64.b64decode(match.group(2), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise HTTPException(status_code=400, detail="Invalid image encoding.") from exc
    if not raw or len(raw) > 1_000_000:
        raise HTTPException(status_code=413, detail="Each processed image must be at most 1 MB.")
    mime = match.group(1)
    valid = (
        (mime == "jpeg" and raw.startswith(b"\xff\xd8\xff"))
        or (mime == "png" and raw.startswith(b"\x89PNG\r\n\x1a\n"))
        or (mime == "webp" and raw.startswith(b"RIFF") and raw[8:12] == b"WEBP")
    )
    if not valid:
        raise HTTPException(status_code=400, detail="Image content does not match its declared format.")
    return data_url


@app.post("/api/chat")
async def chat(body: ChatBody, request: Request) -> dict[str, Any]:
    require_session(request)
    account_session = bool(account_user(request))
    model = load_models().get(body.model)
    if not model:
        raise HTTPException(status_code=400, detail="That model is not configured.")
    messages: list[dict[str, str]] = []
    for item in body.messages[-MAX_HISTORY:]:
        role = item.get("role")
        content = item.get("content", "")
        if role not in {"user", "assistant"} or not isinstance(content, str) or len(content) > MAX_TEXT:
            raise HTTPException(status_code=400, detail="Invalid conversation message.")
        messages.append({"role": role, "content": content})
    if not messages or messages[-1]["role"] != "user":
        raise HTTPException(status_code=400, detail="The last message must be from the user.")
    if body.images and not _supports_vision(model):
        raise HTTPException(status_code=400, detail="The selected model does not support image input. Choose a vision-capable model or AI HUB Auto.")
    provider_messages = ([{"role": "system", "content": body.system_prompt.strip()}]
                         if isinstance(body.system_prompt, str) and body.system_prompt.strip() else []) + messages
    persisted_messages = [dict(item) for item in messages]
    if body.images:
        image_parts = [{"type": "text", "text": provider_messages[-1]["content"]}]
        for image in body.images:
            data_url = _validate_image_data_url(image.data_url)
            image_parts.append({"type": "image_url", "image_url": {"url": data_url}})
            persisted_messages[-1]["content"] += "\n\n[Image attached: " + image.name + "]"
        provider_messages[-1]["content"] = image_parts

    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(75.0, connect=15.0)) as client:
            result = await client.post(
                f'{model["base_url"]}/chat/completions',
                headers={"Authorization": f'Bearer {model["api_key"]}', "Content-Type": "application/json"},
                json={"model": model["model"], "messages": provider_messages, "temperature": 0.7},
            )
            result.raise_for_status()
            data = result.json()
        answer = _extract_assistant_text(data)
        conversation_id = None
        history_saved: bool | None = None
        try:
            conversation_id = persist_chat(
                request, body.conversation_id, body.model, persisted_messages, answer,
                data.get("usage") if isinstance(data.get("usage"), dict) else None,
            )
            if account_session:
                history_saved = conversation_id is not None
        except Exception as exc:
            # Never turn a paid, successful model response into a retryable chat failure
            # just because the separate history store is temporarily unavailable.
            logging.getLogger(__name__).warning(
                "chat history persistence failed (%s)", type(exc).__name__
            )
            history_saved = False if account_session else None
            conversation_id = None
        return {
            "answer": answer,
            "conversation_id": conversation_id,
            "history_saved": history_saved,
        }
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise HTTPException(status_code=502, detail=f"AI provider returned HTTP {status}. Check the API key, model access and provider balance.") from exc
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not get a response from the AI provider. Please try again.") from exc


# One-time, server-side migration bridge. Disabled unless the dedicated secret is set.
_MIGRATION_TABLES = {
    "users": "id",
    "account_sessions": "token_hash",
    "conversations": "id",
    "messages": "id",
    "user_preferences": "user_id",
    "usage_events": "id",
}
_MIGRATION_BATCH_SIZE = 250


def _migration_value(value: Any) -> Any:
    from datetime import date, datetime
    from decimal import Decimal

    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _migration_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_migration_value(v) for v in value]
    return value


@app.post("/api/internal/migration-export")
async def migration_export(request: Request) -> dict[str, Any]:
    expected = os.getenv("AI_HUB_MIGRATION_TOKEN", "").strip()
    supplied = request.headers.get("x-ai-hub-migration-token", "")
    if not expected or len(expected) != 64 or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=404, detail="Not found.")
    if not _database_url():
        raise HTTPException(status_code=503, detail="Source database is not configured.")
    bridge_url = os.getenv("AI_HUB_MIGRATION_URL", "").strip()
    bridge_key = os.getenv("AI_HUB_MIGRATION_ANON_KEY", "").strip()
    if not bridge_url.startswith("https://") or not bridge_key:
        raise HTTPException(status_code=503, detail="Migration bridge is not configured.")

    import uuid

    migration_id = str(uuid.uuid4())
    engine = _engine()
    try:
        with engine.connect() as connection:
            expected_counts = {
                table: int(connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())
                for table in _MIGRATION_TABLES
            }

        headers = {
            "Authorization": f"Bearer {bridge_key}",
            "apikey": bridge_key,
            "x-migration-token": expected,
            "Content-Type": "application/json",
        }
        timeout = httpx.Timeout(600.0, connect=15.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async def bridge(action: str, payload: dict[str, Any]) -> dict[str, Any]:
                response = await client.post(
                    bridge_url, headers=headers,
                    json={"action": action, "migration_id": migration_id, **payload},
                )
                if response.status_code != 200:
                    raise RuntimeError(f"Migration bridge {action} failed with HTTP {response.status_code}")
                data = response.json()
                if not isinstance(data, dict):
                    raise RuntimeError("Migration bridge returned an invalid response")
                return data

            await bridge("begin", {"expected_counts": expected_counts})
            staged: dict[str, int] = {}
            for table, primary_key in _MIGRATION_TABLES.items():
                offset = 0
                while True:
                    with engine.connect() as connection:
                        result = connection.execute(
                            text(f"SELECT * FROM {table} ORDER BY {primary_key} LIMIT :batch_size OFFSET :offset"),
                            {"batch_size": _MIGRATION_BATCH_SIZE, "offset": offset},
                        )
                        rows = [
                            {key: _migration_value(value) for key, value in row._mapping.items()}
                            for row in result
                        ]
                    if not rows:
                        break
                    accepted = await bridge("stage", {
                        "table": table, "start_index": offset, "rows": rows,
                    })
                    if accepted.get("accepted") != len(rows):
                        raise RuntimeError(f"Staging count mismatch for {table}")
                    offset += len(rows)
                staged[table] = offset
                if offset != expected_counts[table]:
                    raise RuntimeError(f"Source count changed while exporting {table}")

            committed = await bridge("commit", {})
            verified = committed.get("counts")
            if verified != expected_counts:
                raise RuntimeError("Destination verification did not match the source inventory")
            await bridge("finish", {})
            return {"ok": True, "migration_id": migration_id, "counts": verified}
    except HTTPException:
        raise
    except Exception as exc:
        # Do not expose source rows, credentials, or database details in the HTTP response.
        raise HTTPException(status_code=502, detail="Migration did not complete; source data was not confirmed as transferred.") from exc

@app.on_event("startup")
async def _run_one_shot_migration_export() -> None:
    if os.getenv("AI_HUB_MIGRATION_AUTORUN", "").strip() != "1":
        return
    token = os.getenv("AI_HUB_MIGRATION_TOKEN", "").strip()
    if len(token) != 64:
        return

    class _StartupRequest:
        headers = {"x-ai-hub-migration-token": token}

    try:
        result = await migration_export(_StartupRequest())  # type: ignore[arg-type]
        print("[migration] startup export completed:", result.get("counts", {}))
    except HTTPException as exc:
        print("[migration] startup export failed:", exc.status_code, exc.detail)
    except Exception as exc:
        print("[migration] startup export failed:", type(exc).__name__)

# Register comparison endpoints directly as a fallback for router import-order differences.
if not any(getattr(route, "path", None) == "/api/compare/run" for route in app.routes):
    from model_compare import CompareBody, estimate_compare, run_compare
    app.add_api_route("/api/compare/estimate", estimate_compare, methods=["POST"])
    app.add_api_route("/api/compare/run", run_compare, methods=["POST"])
