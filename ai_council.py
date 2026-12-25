"""Budget-aware primitives for AI HUB Collective Intelligence."""
from __future__ import annotations
import math
from typing import Any, Mapping

MAX_OUTPUT_TOKENS = 700
MAX_SYNTHESIS_TOKENS = 900
MAX_COLLECTIVE_BUDGET_USD = 1.0

def _price(model: Mapping[str, Any], field: str) -> float:
    value = model.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Collective Intelligence requires configured model pricing.")
    price = float(value)
    if not math.isfinite(price) or price < 0:
        raise ValueError("Model pricing is invalid.")
    return price

def estimate_collective_cost(prompt: str, models: list[Mapping[str, Any]], proposal_chars: int | None = None, critique_chars: int | None = None) -> dict[str, Any]:
    """Conservative preflight for 2–3 sequential calls."""
    if len(models) not in (2, 3):
        raise ValueError("Choose two or three models.")
    proposal_input = len(prompt) * 2
    proposal_size = proposal_chars if proposal_chars is not None else MAX_OUTPUT_TOKENS * 4
    critique_size = critique_chars if critique_chars is not None else MAX_OUTPUT_TOKENS * 4
    critic_input = (len(prompt) + proposal_size + 1200) * 2
    synthesis_input = (len(prompt) + proposal_size + critique_size + 1800) * 2
    calls = [(models[0], proposal_input, MAX_OUTPUT_TOKENS),
             (models[1], critic_input, MAX_OUTPUT_TOKENS)]
    if len(models) == 3:
        calls.append((models[2], synthesis_input, MAX_SYNTHESIS_TOKENS))
    total, details = 0.0, []
    for model, input_tokens, output_tokens in calls:
        cost = (input_tokens * _price(model, "input_cost_per_1m_usd")
                + output_tokens * _price(model, "output_cost_per_1m_usd")) / 1_000_000
        total += cost
        details.append({"model": str(model.get("display_name") or model.get("model") or "Selected model"),
                        "input_tokens_estimate": input_tokens, "max_output_tokens": output_tokens,
                        "estimated_cost_usd": round(cost, 8)})
    return {"estimated_max_cost_usd": round(total, 8), "model_calls": len(calls),
            "per_model": details,
            "estimate_note": "Preflight estimate, not a provider-enforced hard spending limit."}

def actual_cost_usd(usage: Any, model: Mapping[str, Any]) -> float | None:
    if not isinstance(usage, dict):
        return None
    incoming, outgoing = usage.get("prompt_tokens"), usage.get("completion_tokens")
    if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (incoming, outgoing)):
        return None
    return (incoming * _price(model, "input_cost_per_1m_usd")
            + outgoing * _price(model, "output_cost_per_1m_usd")) / 1_000_000

def critic_prompt(task: str, proposal: str) -> str:
    return ("Independently challenge the proposal. Find factual/logical gaps, hidden assumptions, "
            "risks, counterexamples and practical improvements. Separate facts from assumptions; "
            "do not invent sources.\n\nUSER TASK:\n" + task + "\n\nPROPOSAL:\n" + proposal[:10000])

def synthesis_prompt(task: str, proposal: str, critique: str) -> str:
    return ("Reconcile the proposal and independent critique. Keep valid parts, correct errors, "
            "resolve disagreements explicitly, and list remaining uncertainties. Do not claim "
            "external verification or invent citations. End with a recommended result and next actions.\n\n"
            "USER TASK:\n" + task + "\n\nPROPOSAL:\n" + proposal[:9000]
            + "\n\nINDEPENDENT CRITIQUE:\n" + critique[:9000])
