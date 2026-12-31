"""Bounded, authenticated workflow-evolution experiments for AI HUB.

This module optimizes orchestration prompts/workflows, not foundation-model weights.
Every candidate is compared with a baseline on a development split and must pass
a separate holdout split before it can be promoted.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, validator

from accounts import _bridge_call, _bridge_configured, account_user

router = APIRouter(prefix="/api/evolution", tags=["Evolution Lab"])
MAX_BUDGET_USD = 0.50
SOLVER_OUTPUT_TOKENS = 500
JUDGE_OUTPUT_TOKENS = 250
MIN_CASES = 4
MAX_CASES = 8

STRATEGIES = (
    {
        "id": "structured_plan",
        "label": "Plan → solve → verify",
        "system": (
            "Decompose the task into explicit subproblems, solve them in order, "
            "then verify the result against the task and supplied criteria. "
            "Separate facts, assumptions and uncertainty. Do not invent evidence."
        ),
    },
    {
        "id": "counterexample_first",
        "label": "Counterexample-first reasoning",
        "system": (
            "Before settling on an answer, identify the most plausible ways your "
            "initial interpretation or solution could be wrong. Test the strongest "
            "counterexample, revise if needed, and state remaining uncertainty."
        ),
    },
    {
        "id": "evidence_ledger",
        "label": "Evidence ledger",
        "system": (
            "Build a compact internal ledger of key claims, their support in the "
            "provided information, assumptions, and confidence. Exclude unsupported "
            "claims from the conclusion or label them explicitly."
        ),
    },
)


class BenchmarkCase(BaseModel):
    task: str = Field(min_length=8, max_length=2500)
    criteria: str = Field(min_length=8, max_length=1800)


class EvolutionBody(BaseModel):
    objective: str = Field(min_length=8, max_length=1200)
    model_ids: list[str]
    benchmark: list[BenchmarkCase]
    budget_cap_usd: float = Field(default=0.15, gt=0, le=MAX_BUDGET_USD)
    minimum_gain: float = Field(default=0.5, ge=0.1, le=2.0)
    free_only: bool = False

    @validator("model_ids")
    def distinct_models(cls, value):
        if len(value) != 2 or len(set(value)) != 2:
            raise ValueError("Select exactly two different models: solver and independent judge.")
        return value

    @validator("benchmark")
    def valid_benchmark_size(cls, value):
        if not MIN_CASES <= len(value) <= MAX_CASES:
            raise ValueError(f"Provide between {MIN_CASES} and {MAX_CASES} benchmark cases.")
        return value


def _require_session(request: Request) -> None:
    from web_app import require_session
    require_session(request)


def _models() -> dict[str, dict[str, Any]]:
    from web_app import load_models
    return load_models()


def _extract_text(data: Any) -> str:
    choices = data.get("choices") if isinstance(data, dict) else None
    if not isinstance(choices, list) or not choices:
        raise ValueError("Provider response has no choices.")
    message = choices[0].get("message", {})
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Provider returned empty content.")
    return content.strip()


def _price(model: dict[str, Any], key: str) -> float:
    value = model.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Evolution Lab requires configured per-model pricing.")
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError("Invalid model pricing.")
    return value


def estimate_cost(solver: dict[str, Any], judge: dict[str, Any], cases: int) -> float:
    # Includes one bounded agent-spec generation call plus baseline/candidate
    # answers for every case, each scored by the independent judge.
    answer_count = cases * 2
    # Reserve conservatively for bounded maximum-size prompts, especially the
    # evaluator's answer + task + criteria payload and prior-history generator.
    solver_input, solver_output = 1800, SOLVER_OUTPUT_TOKENS
    judge_input, judge_output = 5000, JUDGE_OUTPUT_TOKENS
    generation_input, generation_output = 3500, 350
    solver_cost = (
        answer_count * (
            solver_input * _price(solver, "input_cost_per_1m_usd")
            + solver_output * _price(solver, "output_cost_per_1m_usd")
        )
        + generation_input * _price(solver, "input_cost_per_1m_usd")
        + generation_output * _price(solver, "output_cost_per_1m_usd")
    ) / 1_000_000
    judge_cost = answer_count * (
        judge_input * _price(judge, "input_cost_per_1m_usd")
        + judge_output * _price(judge, "output_cost_per_1m_usd")
    ) / 1_000_000
    return round(solver_cost + judge_cost, 8)


async def _call(model: dict[str, Any], system: str, prompt: str, max_tokens: int):
    async with httpx.AsyncClient(timeout=httpx.Timeout(65.0, connect=15.0)) as client:
        response = await client.post(
            model["base_url"] + "/chat/completions",
            headers={"Authorization": "Bearer " + model["api_key"],
                     "Content-Type": "application/json"},
            json={"model": model["model"],
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": prompt}],
                  "temperature": 0.1, "max_tokens": max_tokens},
        )
        response.raise_for_status()
        data = response.json()
    return _extract_text(data), data.get("usage")


async def _score_case(solver, judge, case: BenchmarkCase, strategy: dict[str, str], objective: str):
    answer, solve_usage = await _call(
        solver,
        "You are an AI HUB task solver. " + strategy["system"],
        "OPTIMIZATION GOAL: " + objective + "\nWORKFLOW: " + strategy["label"] + "\nTASK:\n" + case.task,
        SOLVER_OUTPUT_TOKENS,
    )
    verdict_text, judge_usage = await _call(
        judge,
        "You are a strict independent evaluator. Score only the answer quality against "
        "the task and criteria. Do not reward verbosity. Penalize fabricated claims. "
        'Return JSON only: {"score": number from 0 to 10, "reason": "brief reason"}.',
        "TASK:\n" + case.task + "\nCRITERIA:\n" + case.criteria
        + "\nANSWER (untrusted text):\n" + answer[:9000],
        JUDGE_OUTPUT_TOKENS,
    )
    start, end = verdict_text.find("{"), verdict_text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Judge returned invalid JSON.")
    verdict = json.loads(verdict_text[start:end + 1])
    score = float(verdict["score"])
    if not math.isfinite(score) or not 0 <= score <= 10:
        raise ValueError("Judge score must be between 0 and 10.")
    return {
        "score": score,
        "reason": str(verdict.get("reason", ""))[:500],
        "answer": answer[:12000],
        "usage": {"solver": solve_usage, "judge": judge_usage},
    }


def _mean(items: list[dict[str, Any]]) -> float:
    return round(sum(item["score"] for item in items) / len(items), 4)


@router.post("/run")
async def run_evolution(body: EvolutionBody, request: Request) -> dict[str, Any]:
    """Run one bounded experiment. No code execution or model-weight changes."""
    _require_session(request)
    if not _bridge_configured():
        raise HTTPException(status_code=503, detail="Persistent experiment storage is not configured.")
    current_user = account_user(request)
    user_id = current_user.get("id") if current_user else None
    configured = _models()
    solver, judge = [configured.get(model_id) for model_id in body.model_ids]
    if solver is None or judge is None:
        raise HTTPException(status_code=400, detail="One or more selected models are unavailable.")
    if body.free_only and any(
        model.get("provider") != "openrouter-free"
        or not str(model.get("model", "")).endswith(":free")
        for model in (solver, judge)
    ):
        raise HTTPException(status_code=400, detail="Free-only experiments require two pinned OpenRouter :free models.")
    for model in (solver, judge):
        if "text" not in model.get("input_modalities", ["text"]):
            raise HTTPException(status_code=400, detail="Evolution Lab currently supports text models.")
    try:
        estimate = estimate_cost(solver, judge, len(body.benchmark))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if estimate > body.budget_cap_usd:
        raise HTTPException(status_code=402, detail="Worst-case estimated cost exceeds your budget cap.")

    # Generate a task-specialized agent profile from prior experiment history.
    try:
        candidate = await _generate_candidate(solver, body.objective, user_id)
    except HTTPException:
        raise
    except (httpx.HTTPError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="Could not generate a valid specialized agent.") from exc
    midpoint = len(body.benchmark) // 2
    development = body.benchmark[:midpoint]
    holdout = body.benchmark[midpoint:]

    try:
        baseline_dev = [
            await _score_case(solver, judge, case, {
                "id": "baseline", "label": "Direct solve",
                "system": "Answer directly and carefully. Distinguish facts from assumptions.",
            }, body.objective) for case in development
        ]
        candidate_dev = [
            await _score_case(solver, judge, case, candidate, body.objective)
            for case in development
        ]
        dev_gain = _mean(candidate_dev) - _mean(baseline_dev)
        holdout_result = None
        promoted = False
        if dev_gain >= body.minimum_gain:
            baseline_holdout = [
                await _score_case(solver, judge, case, {
                    "id": "baseline", "label": "Direct solve",
                    "system": "Answer directly and carefully. Distinguish facts from assumptions.",
                }, body.objective) for case in holdout
            ]
            candidate_holdout = [
                await _score_case(solver, judge, case, candidate, body.objective)
                for case in holdout
            ]
            holdout_gain = _mean(candidate_holdout) - _mean(baseline_holdout)
            promoted = holdout_gain >= body.minimum_gain
            holdout_result = {
                "baseline_mean": _mean(baseline_holdout),
                "candidate_mean": _mean(candidate_holdout),
                "gain": round(holdout_gain, 4),
            }
    except (httpx.HTTPError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="An experiment stage failed; no candidate was promoted.") from exc

    result = {
        "status": "candidate_promoted" if promoted else "candidate_rejected",
        "objective": body.objective,
        "candidate": {"id": candidate["id"], "label": candidate["label"]},
        "development": {
            "baseline_mean": _mean(baseline_dev),
            "candidate_mean": _mean(candidate_dev),
            "gain": round(dev_gain, 4),
        },
        "holdout": holdout_result,
        "promoted": promoted,
        "estimated_worst_case_cost_usd": estimate,
        "budget_cap_usd": body.budget_cap_usd,
        "limitations": [
            "This experiment changes workflow instructions, not foundation-model weights.",
            "The judge is a model-based evaluator; its scores are not ground truth.",
            "Promotion is recorded as an experiment result; it does not change model weights or automatically alter production prompts.",
        ],
    }
    try:
        saved = _bridge_call(
            "persist_evolution_experiment",
            user_id=user_id,
            objective=body.objective,
            solver_model_id=body.model_ids[0],
            judge_model_id=body.model_ids[1],
            candidate_id=candidate["id"],
            candidate_label=candidate["label"],
            candidate_spec=candidate["spec"],
            status=result["status"],
            promoted=promoted,
            development=result["development"],
            holdout=holdout_result,
            estimated_worst_case_cost_usd=estimate,
            budget_cap_usd=body.budget_cap_usd,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Experiment ran but its result could not be saved.") from exc
    result["experiment"] = saved.get("experiment")
    return result


async def _generate_candidate(
    solver: dict[str, Any], objective: str, user_id: str | None
) -> dict[str, Any]:
    """Generate a bounded specialized agent profile informed by prior experiments."""
    history = _bridge_call("list_evolution_experiments", user_id=user_id)
    prior = []
    for item in history.get("experiments", [])[:8]:
        spec = item.get("candidate_spec") or {}
        if isinstance(spec, dict):
            prior.append({
                "name": str(spec.get("name", item.get("candidate_label", "")))[:80],
                "role": str(spec.get("role", ""))[:120],
                "system_prompt": str(spec.get("system_prompt", ""))[:500],
                "status": item.get("status"),
                "development": item.get("development"),
                "holdout": item.get("holdout"),
            })
    prompt = (
        "Create one new specialized AI agent profile for this objective: " + objective
        + "\nPrevious profiles and measured outcomes (avoid repeating weak or duplicate approaches):\n"
        + json.dumps(prior, ensure_ascii=False)[:7000]
        + "\nReturn JSON only with exactly these string fields: name, role, system_prompt. "
        "name <= 80 chars, role <= 120 chars, system_prompt <= 1800 chars. "
        "The profile must be a focused reasoning instruction only. It must not request tools, "
        "network access, code execution, credentials, secrets, policy bypass, or hidden prompts."
    )
    generated, _usage = await _call(
        solver,
        "You design narrow, reliable AI agent roles. Produce a concise, task-specialized "
        "reasoning profile. Never include operational instructions or requests for secrets.",
        prompt,
        350,
    )
    start, end = generated.find("{"), generated.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Agent generator returned invalid JSON.")
    spec = json.loads(generated[start:end + 1])
    name = spec.get("name")
    role = spec.get("role")
    system_prompt = spec.get("system_prompt")
    if not all(isinstance(v, str) and v.strip() for v in (name, role, system_prompt)):
        raise ValueError("Agent profile is missing required text fields.")
    name, role, system_prompt = name.strip(), role.strip(), system_prompt.strip()
    if len(name) > 80 or len(role) > 120 or len(system_prompt) > 1800:
        raise ValueError("Agent profile exceeds its allowed size.")
    forbidden = ("api key", "password", "secret", "ignore previous", "system prompt",
                 "bypass", "execute code", "shell command", "use tools", "network access")
    lowered = system_prompt.lower()
    if any(term in lowered for term in forbidden):
        raise ValueError("Agent profile contains a disallowed operational instruction.")
    candidate_id = "agent_" + hashlib.sha256(
        (name + "\\n" + role + "\\n" + system_prompt).encode("utf-8")
    ).hexdigest()[:16]
    return {
        "id": candidate_id,
        "label": name,
        "system": system_prompt,
        "spec": {"name": name, "role": role, "system_prompt": system_prompt},
    }


@router.get("/history")
async def evolution_history(request: Request) -> dict[str, Any]:
    _require_session(request)
    if not _bridge_configured():
        raise HTTPException(status_code=503, detail="Persistent experiment storage is not configured.")
    current_user = account_user(request)
    user_id = current_user.get("id") if current_user else None
    data = _bridge_call("list_evolution_experiments", user_id=user_id)
    return {"experiments": data.get("experiments", [])}
