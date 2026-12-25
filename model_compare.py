"""Side-by-side multi-model comparison with preflight cost controls."""
from __future__ import annotations
import asyncio
import math
import time
from typing import Any
import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from ai_council import actual_cost_usd

router = APIRouter(prefix="/api/compare", tags=["Model comparison"])
MAX_BUDGET_USD = 1.0
MAX_OUTPUT_TOKENS = 1200

class CompareBody(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    model_ids: list[str] = Field(min_length=2, max_length=4)
    budget_cap_usd: float = Field(default=0.25, gt=0, le=MAX_BUDGET_USD)

def _require_session(request: Request) -> None:
    from web_app import require_session
    require_session(request)

def _models() -> dict[str, dict[str, Any]]:
    from web_app import load_models
    return load_models()

def _prepare(body: CompareBody):
    if len(set(body.model_ids)) != len(body.model_ids):
        raise HTTPException(status_code=400, detail="Choose different models for comparison.")
    configured = _models()
    models = [configured.get(model_id) for model_id in body.model_ids]
    if any(model is None for model in models):
        raise HTTPException(status_code=400, detail="One or more selected models are not configured.")
    if any("text" not in model.get("input_modalities", ["text"]) for model in models):
        raise HTTPException(status_code=400, detail="Model comparison currently supports text models.")
    input_tokens = (len(body.prompt) + 500) * 2
    per_model = []
    total = 0.0
    for model in models:
        incoming = model.get("input_cost_per_1m_usd")
        outgoing = model.get("output_cost_per_1m_usd")
        for value in (incoming, outgoing):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise HTTPException(status_code=503, detail="Model comparison requires configured per-model USD pricing.")
            if not math.isfinite(float(value)) or float(value) < 0:
                raise HTTPException(status_code=503, detail="Model pricing is invalid.")
        cost = (input_tokens * float(incoming) + MAX_OUTPUT_TOKENS * float(outgoing)) / 1_000_000
        total += cost
        per_model.append({
            "id": str(model.get("id") or ""),
            "name": str(model.get("display_name") or model.get("model") or "Selected model"),
            "provider": str(model.get("provider_name") or model.get("provider") or ""),
            "input_tokens_estimate": input_tokens,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "estimated_cost_usd": round(cost, 8),
        })
    return models, {
        "estimated_max_cost_usd": round(total, 8),
        "per_model": per_model,
        "model_count": len(models),
        "estimate_note": "Preflight estimate, not a provider-enforced hard spending limit.",
    }

async def _call_model(model: dict[str, Any], prompt: str):
    async with httpx.AsyncClient(timeout=httpx.Timeout(65.0, connect=15.0)) as client:
        response = await client.post(
            model["base_url"] + "/chat/completions",
            headers={"Authorization": "Bearer " + model["api_key"], "Content-Type": "application/json"},
            json={"model": model["model"],
                  "messages": [
                      {"role": "system", "content": "Answer the user's task directly and independently. Be accurate, state uncertainty, and do not invent facts or citations."},
                      {"role": "user", "content": prompt},
                  ],
                  "temperature": 0.25, "max_tokens": MAX_OUTPUT_TOKENS})
        response.raise_for_status()
        data = response.json()
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Provider returned no answer.")
    message = choices[0].get("message")
    answer = message.get("content") if isinstance(message, dict) else None
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Provider returned empty content.")
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else None
    return answer.strip(), usage

@router.post("/estimate")
async def estimate_compare(body: CompareBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    _, estimate = _prepare(body)
    return {
        **estimate,
        "budget_cap_usd": body.budget_cap_usd,
        "within_budget": estimate["estimated_max_cost_usd"] <= body.budget_cap_usd,
        "provider_calls": 0,
    }

@router.post("/run")
async def run_compare(body: CompareBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    models, estimate = _prepare(body)
    if estimate["estimated_max_cost_usd"] > body.budget_cap_usd:
        raise HTTPException(status_code=402, detail="Estimated comparison cost exceeds the budget you set.")

    async def run_one(model: dict[str, Any]) -> dict[str, Any]:
        started = time.perf_counter()
        try:
            answer, usage = await _call_model(model, body.prompt)
            cost = actual_cost_usd(usage, model) if usage is not None else None
            return {
                "model_id": str(model.get("id") or ""),
                "name": str(model.get("display_name") or model.get("model") or "Selected model"),
                "provider": str(model.get("provider_name") or model.get("provider") or ""),
                "answer": answer,
                "error": None,
                "actual_cost_usd": round(cost, 8) if cost is not None else None,
                "elapsed_ms": round((time.perf_counter() - started) * 1000),
            }
        except Exception:
            return {
                "model_id": str(model.get("id") or ""),
                "name": str(model.get("display_name") or model.get("model") or "Selected model"),
                "provider": str(model.get("provider_name") or model.get("provider") or ""),
                "answer": None,
                "error": "This provider did not return a usable response.",
                "actual_cost_usd": None,
                "elapsed_ms": round((time.perf_counter() - started) * 1000),
            }

    results = await asyncio.gather(*[run_one(model) for model in models])
    actual_costs = [item["actual_cost_usd"] for item in results]
    actual_total = sum(actual_costs) if all(value is not None for value in actual_costs) else None
    return {
        "status": "complete" if all(item["error"] is None for item in results) else "partial",
        "prompt": body.prompt,
        "results": results,
        "estimated_max_cost_usd": estimate["estimated_max_cost_usd"],
        "actual_total_cost_usd": round(actual_total, 8) if actual_total is not None else None,
        "budget_cap_usd": body.budget_cap_usd,
        "estimate_note": estimate["estimate_note"],
    }
