# AI HUB Evolution Lab (v1)

## What it does
An authenticated, budget-gated experiment endpoint compares a direct-answer baseline
against one candidate reasoning workflow. It evaluates on a development split and,
only when the candidate clears the configured gain threshold, checks it on a separate
holdout split.

## Endpoint
`POST /api/evolution/run`

Required JSON:
- `objective`: short optimization objective.
- `model_ids`: exactly two distinct configured text models; solver first, judge second.
- `benchmark`: 4–8 cases, each with `task` and `criteria`.
- `budget_cap_usd`: hard preflight ceiling (default $0.15, maximum $0.50).
- `minimum_gain`: required score-point gain on both development and holdout sets.

The route uses the existing AI HUB session authentication and configured provider pricing.
The judge model scores each response from 0–10. No provider calls occur if pricing is
missing or the worst-case estimate exceeds the user's cap.

## Safety and scope
- Does not execute generated code.
- Does not modify model weights or system-level restrictions.
- Does not auto-deploy candidates.
- Does not claim model-judge scores are ground truth.
- Experiment summaries and generated agent specifications are stored in Supabase through the existing authenticated server-side database bridge.
- The generator receives recent profiles and their measured outcomes for the same account, helping it avoid repeating weak or duplicate approaches.
- The history endpoint returns only the current account's rows (or the shared-password workspace's null-owner rows).
- Scheduled background execution and automatic production strategy rollout remain deferred until a separate worker and monitoring are added.

## Run tests
`python -m unittest tests.test_evolution_lab`


## Scheduled runner (opt-in; not deployed)
`evolution_worker.py` runs one bounded experiment against the deployed API. It is disabled by default and requires:
- `EVOLUTION_WORKER_ENABLED=1`
- `AI_HUB_BASE_URL`
- `HUB_SESSION_SECRET`
- The deployed AI HUB model catalogue must expose two distinct priced text models
- Optional `EVOLUTION_BUDGET_CAP_USD` (default $0.15; maximum $0.50)

The runner authenticates to AI HUB, reads its sanitized model catalogue (no provider keys are copied to the cron service), prefers solver and judge models from different providers, chooses the lowest estimated-cost eligible pair, and exits after one experiment. A Render Cron Job can invoke `python evolution_worker.py` daily (UTC). Cron compute is billable, so no Render service or recurring schedule is created by this PR; enable it only after approving the current Render plan cost. The runner also requires the Evolution Lab API to be deployed before scheduling.

## Zero-cost provider mode

The Evolution Lab UI can run with `free_only: true` using two explicitly pinned OpenRouter free chat models. The backend rejects any model that is not configured under the `openrouter-free` provider with a model ID ending in `:free`. This prevents a paid-model fallback. Add `OPENROUTER_API_KEY` to the AI HUB Render service as a secret to expose the free models; do not add credits or enable paid fallback. OpenRouter free endpoints remain subject to provider availability and rate limits. Two model families from one gateway are not fully independent evidence sources, so treat judge scores as a screening signal, not ground truth.
