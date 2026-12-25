# Cost transparency and preflight

## Model catalogue

The authenticated model catalogue exposes non-secret input/output prices per one million tokens and a boolean indicating whether both prices are configured. Provider API keys and base URLs are never returned.

## AI Team and Deep Research

Both workflows expose a no-provider-call estimate endpoint:

- /api/collective/estimate
- /api/research/estimate

The UI displays the estimated maximum model cost and asks for confirmation before starting paid provider calls. The estimate endpoint reports provider_calls: 0. Deep Research also reports planned Tavily quota calls separately.

## Safeguards and limits

- If per-model input or output prices are missing or invalid, the estimate fails closed; the app does not guess.
- The execution endpoint independently checks the budget again before making provider calls.
- Token estimates use bounded prompts, source excerpts and configured maximum output tokens.
- Actual provider billing can differ from estimates due to provider-specific tokenization, pricing changes, cached tokens, tool usage or billing rules.
- Tavily quota is separate from model-token costs.
- The user must confirm each workflow before the first provider call. Repeated stages/runs may incur additional charges.
