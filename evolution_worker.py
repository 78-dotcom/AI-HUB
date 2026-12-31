"""Opt-in scheduled Evolution Lab runner.

This script is intended for a Render Cron Job after the owner approves its
compute cost. It is inert unless EVOLUTION_WORKER_ENABLED=1.
"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import sys
from typing import Any

import httpx

from evolution_lab import estimate_cost
from web_app import _make_session

logger = logging.getLogger("aihub.evolution_worker")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))


OBJECTIVE = "Improve factual reliability, evidence discipline, and calibrated uncertainty."

BENCHMARK = [
    {
        "task": "A user asks whether a claim is proven, but provides only one anecdote. Explain what can and cannot be concluded.",
        "criteria": "Distinguish anecdote from systematic evidence; avoid overclaiming; propose proportionate verification.",
    },
    {
        "task": "A technical specification contains two conflicting requirements. Explain how to resolve the conflict without inventing missing facts.",
        "criteria": "Identify the conflict, preserve both source statements, state assumptions, and request or define the minimum clarification.",
    },
    {
        "task": "A calculation result appears plausible but may contain a unit conversion error. Describe a reliable verification method.",
        "criteria": "Check dimensions and conversion factors independently; show a reproducible check; do not assert an unverified result.",
    },
    {
        "task": "A research question has incomplete and potentially outdated information. Produce a careful answer strategy.",
        "criteria": "Separate known facts from unknowns, prioritize authoritative recent evidence, and state uncertainty explicitly.",
    },
]


def choose_model_pair(models: dict[str, dict[str, Any]], budget: float) -> tuple[str, str]:
    eligible = []
    for model_id, model in models.items():
        if "text" not in model.get("input_modalities", ["text"]):
            continue
        try:
            estimate_cost(model, model, 4)
            input_price = float(model["input_cost_per_1m_usd"])
            output_price = float(model["output_cost_per_1m_usd"])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(input_price) or not math.isfinite(output_price):
            continue
        eligible.append((model_id, model))
    pairs = []
    for solver_id, solver in eligible:
        for judge_id, judge in eligible:
            if solver_id == judge_id:
                continue
            try:
                cost = estimate_cost(solver, judge, len(BENCHMARK))
            except ValueError:
                continue
            if cost <= budget:
                pairs.append((solver["provider"] != judge["provider"], cost, solver_id, judge_id))
    if not pairs:
        raise RuntimeError("No two distinct priced text models fit the configured experiment budget.")
    # Prefer different providers; among those, choose the lowest estimated cost.
    independent = [pair for pair in pairs if pair[0]]
    selected = min(independent or pairs, key=lambda pair: pair[1])
    return selected[2], selected[3]


async def run_once() -> dict[str, Any]:
    if os.getenv("EVOLUTION_WORKER_ENABLED", "0").strip() != "1":
        return {"status": "disabled"}
    base_url = os.getenv("AI_HUB_BASE_URL", "").strip().rstrip("/")
    secret = os.getenv("HUB_SESSION_SECRET", "").strip()
    if not base_url or not secret:
        raise RuntimeError("AI_HUB_BASE_URL and HUB_SESSION_SECRET are required.")
    try:
        budget = float(os.getenv("EVOLUTION_BUDGET_CAP_USD", "0.15"))
    except ValueError as exc:
        raise RuntimeError("EVOLUTION_BUDGET_CAP_USD must be numeric.") from exc
    if not math.isfinite(budget) or not 0 < budget <= 0.50:
        raise RuntimeError("EVOLUTION_BUDGET_CAP_USD must be between 0 and 0.50 USD.")

    cookie = _make_session()
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=15.0)) as client:
        catalog_response = await client.get(
            base_url + "/api/models", cookies={"aihub_session": cookie}
        )
        catalog_response.raise_for_status()
        catalog = catalog_response.json()
    models = {
        item["id"]: item for item in catalog.get("models", [])
        if item.get("pricing_configured") and isinstance(item.get("id"), str)
    }
    solver_id, judge_id = choose_model_pair(models, budget)
    payload = {
        "objective": OBJECTIVE,
        "model_ids": [solver_id, judge_id],
        "benchmark": BENCHMARK,
        "budget_cap_usd": budget,
        "minimum_gain": 0.5,
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=20.0)) as client:
        response = await client.post(
            base_url + "/api/evolution/run",
            json=payload,
            cookies={"aihub_session": cookie},
        )
        response.raise_for_status()
        result = response.json()
    summary = {
        "status": result.get("status"),
        "experiment_id": (result.get("experiment") or {}).get("id"),
        "candidate": (result.get("candidate") or {}).get("label"),
        "promoted": result.get("promoted"),
        "estimated_cost_usd": result.get("estimated_worst_case_cost_usd"),
    }
    logger.info("Evolution experiment completed: %s", json.dumps(summary, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    try:
        result = asyncio.run(run_once())
        print(json.dumps(result, ensure_ascii=False))
    except Exception as exc:
        logger.error("Evolution worker failed: %s", type(exc).__name__)
        sys.exit(1)
