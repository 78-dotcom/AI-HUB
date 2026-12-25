"""Authenticated, opt-in multi-model Collective Intelligence workflow."""
from __future__ import annotations
from typing import Any
import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from ai_council import (MAX_COLLECTIVE_BUDGET_USD, MAX_OUTPUT_TOKENS,
                        MAX_SYNTHESIS_TOKENS, actual_cost_usd,
                        critic_prompt, estimate_collective_cost, synthesis_prompt)

router = APIRouter(prefix="/api/collective", tags=["Collective Intelligence"])

class CollectiveBody(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    model_ids: list[str] = Field(min_length=2, max_length=3)
    budget_cap_usd: float = Field(default=0.25, gt=0, le=MAX_COLLECTIVE_BUDGET_USD)

class CollectiveEstimateBody(CollectiveBody):
    proposal: str | None = Field(default=None, max_length=12000)
    critique: str | None = Field(default=None, max_length=12000)


class ChallengeBody(CollectiveBody):
    proposal: str = Field(min_length=1, max_length=12000)

class SynthesisBody(ChallengeBody):
    model_ids: list[str] = Field(min_length=3, max_length=3)
    critique: str = Field(min_length=1, max_length=12000)

def _require_session(request: Request) -> None:
    from web_app import require_session
    require_session(request)

def _models() -> dict[str, dict[str, Any]]:
    from web_app import load_models
    return load_models()

def _extract_text(data: Any) -> str:
    if not isinstance(data, dict):
        raise ValueError("Invalid provider response")
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ValueError("Provider response has no choices")
    message = choices[0].get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        result = content.strip()
    elif isinstance(content, list):
        result = "".join(part if isinstance(part, str) else str(part.get("text", ""))
                         for part in content if isinstance(part, (str, dict))).strip()
    else:
        result = ""
    if not result:
        raise ValueError("Provider returned empty content")
    return result

async def _call(model: dict[str, Any], system: str, prompt: str, max_tokens: int):
    async with httpx.AsyncClient(timeout=httpx.Timeout(65.0, connect=15.0)) as client:
        response = await client.post(
            model["base_url"] + "/chat/completions",
            headers={"Authorization": "Bearer " + model["api_key"], "Content-Type": "application/json"},
            json={"model": model["model"],
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                  "temperature": 0.25, "max_tokens": max_tokens})
        response.raise_for_status()
        data = response.json()
    return _extract_text(data), data.get("usage") if isinstance(data.get("usage"), dict) else None

def _prepare(prompt: str, model_ids: list[str], budget_cap_usd: float, proposal_chars: int | None = None, critique_chars: int | None = None, enforce_budget: bool = True):
    if len(set(model_ids)) != len(model_ids):
        raise HTTPException(status_code=400, detail="Choose different models for each team role.")
    configured = _models()
    selected = [configured.get(model_id) for model_id in model_ids]
    if any(model is None for model in selected):
        raise HTTPException(status_code=400, detail="One or more selected models are not configured.")
    models: list[dict[str, Any]] = selected
    if any("text" not in model.get("input_modalities", ["text"]) for model in models):
        raise HTTPException(status_code=400, detail="Collective Intelligence currently supports text models.")
    try:
        estimate = estimate_collective_cost(prompt, models, proposal_chars=proposal_chars, critique_chars=critique_chars)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if enforce_budget and estimate["estimated_max_cost_usd"] > budget_cap_usd:
        raise HTTPException(status_code=402, detail="Estimated maximum cost exceeds the budget you set.")
    return models, estimate

def _stage_cost(usage: Any, model: dict[str, Any]) -> float | None:
    return round(actual_cost_usd(usage, model), 8) if usage is not None else None

@router.post("/estimate")
async def estimate_collective(body: CollectiveEstimateBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    models, estimate = _prepare(body.prompt, body.model_ids, body.budget_cap_usd, proposal_chars=len(body.proposal or ""), critique_chars=len(body.critique or ""), enforce_budget=False)
    return {
        **estimate,
        "models": [model.get("display_name", body.model_ids[index]) for index, model in enumerate(models)],
        "budget_cap_usd": body.budget_cap_usd,
        "within_budget": estimate["estimated_max_cost_usd"] <= body.budget_cap_usd,
        "provider_calls": 0,
    }


@router.post("/lead")
async def lead_stage(body: CollectiveBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    models, estimate = _prepare(body.prompt, body.model_ids, body.budget_cap_usd)
    try:
        answer, usage = await _call(models[0],
            "You are the lead thinker in AI HUB's team. Solve the task carefully. State assumptions and uncertainty. Do not invent facts or sources.",
            body.prompt, MAX_OUTPUT_TOKENS)
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="The lead model could not complete the task.") from exc
    return {"stage":"lead","answer":answer,"model":models[0].get("display_name",body.model_ids[0]),
            "estimated_total_usd":estimate["estimated_max_cost_usd"],
            "stage_actual_cost_usd":_stage_cost(usage,models[0]),
            "budget_cap_usd":body.budget_cap_usd}

@router.post("/challenge")
async def challenge_stage(body: ChallengeBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    models, estimate = _prepare(body.prompt, body.model_ids, body.budget_cap_usd, proposal_chars=len(body.proposal))
    try:
        answer, usage = await _call(models[1],
            "You are the independent challenger. Be rigorous, skeptical and constructive. Do not merely agree.",
            critic_prompt(body.prompt,body.proposal),MAX_OUTPUT_TOKENS)
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="The independent challenger could not complete the review.") from exc
    return {"stage":"challenge","review":answer,"model":models[1].get("display_name",body.model_ids[1]),
            "estimated_total_usd":estimate["estimated_max_cost_usd"],
            "stage_actual_cost_usd":_stage_cost(usage,models[1]),
            "budget_cap_usd":body.budget_cap_usd}

@router.post("/synthesize")
async def synthesis_stage(body: SynthesisBody, request: Request) -> dict[str, Any]:
    _require_session(request)
    models, estimate = _prepare(body.prompt,body.model_ids,body.budget_cap_usd,proposal_chars=len(body.proposal),critique_chars=len(body.critique))
    try:
        answer, usage = await _call(models[2],
            "You are the coordinator. Reconcile two perspectives; do not conceal disagreement or uncertainty.",
            synthesis_prompt(body.prompt,body.proposal,body.critique),MAX_SYNTHESIS_TOKENS)
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="The coordinator could not complete synthesis.") from exc
    return {"stage":"synthesis","answer":answer,"model":models[2].get("display_name",body.model_ids[2]),
            "estimated_total_usd":estimate["estimated_max_cost_usd"],
            "stage_actual_cost_usd":_stage_cost(usage,models[2]),
            "budget_cap_usd":body.budget_cap_usd}

@router.post("/run")
async def run_collective(body: CollectiveBody, request: Request) -> dict[str, Any]:
    """Optional one-click mode; the UI uses staged endpoints so users can intervene."""
    _require_session(request)
    models, estimate = _prepare(body.prompt,body.model_ids,body.budget_cap_usd)
    outputs, usages = [], []
    try:
        proposal, usage = await _call(models[0],
            "You are the lead thinker in AI HUB's team. Solve the task carefully. State assumptions and uncertainty. Do not invent facts or sources.",
            body.prompt,MAX_OUTPUT_TOKENS)
        outputs.append({"role":"Lead thinker","model":models[0].get("display_name",body.model_ids[0]),"answer":proposal})
        usages.append(usage)
    except (httpx.HTTPError,KeyError,TypeError,ValueError) as exc:
        raise HTTPException(status_code=502,detail="The lead model could not complete the task.") from exc
    critique=None
    try:
        critique,usage=await _call(models[1],
            "You are the independent challenger. Be rigorous, skeptical and constructive. Do not merely agree.",
            critic_prompt(body.prompt,proposal),MAX_OUTPUT_TOKENS)
        outputs.append({"role":"Independent challenger","model":models[1].get("display_name",body.model_ids[1]),"review":critique})
        usages.append(usage)
    except (httpx.HTTPError,KeyError,TypeError,ValueError):
        outputs.append({"role":"Independent challenger","model":models[1].get("display_name",body.model_ids[1]),
                        "available":False,"review":"The independent review could not be completed."})
        usages.append(None)
    final_answer=None
    if len(models)==3 and critique is not None:
        try:
            final_answer,usage=await _call(models[2],
                "You are the coordinator. Reconcile two perspectives; do not conceal disagreement or uncertainty.",
                synthesis_prompt(body.prompt,proposal,critique),MAX_SYNTHESIS_TOKENS)
            outputs.append({"role":"Coordinator","model":models[2].get("display_name",body.model_ids[2]),"answer":final_answer})
            usages.append(usage)
        except (httpx.HTTPError,KeyError,TypeError,ValueError):
            outputs.append({"role":"Coordinator","model":models[2].get("display_name",body.model_ids[2]),
                            "available":False,"answer":"The coordinator could not complete synthesis."})
            usages.append(None)
    actual=[actual_cost_usd(usage,model) if usage is not None else None for usage,model in zip(usages,models)]
    actual_total=sum(actual) if actual and all(value is not None for value in actual) else None
    complete=critique is not None and (len(models)==2 or final_answer is not None)
    return {"mode":"collective_intelligence","status":"complete" if complete else "partial",
            "outputs":outputs,"final_answer":final_answer,
            "model_calls":sum(1 for item in outputs if item.get("available",True)),
            "estimated_max_cost_usd":estimate["estimated_max_cost_usd"],
            "actual_cost_usd":round(actual_total,8) if actual_total is not None else None,
            "budget_cap_usd":body.budget_cap_usd,
            "note":"Cross-model review is not external fact verification. Verify important claims independently."}
