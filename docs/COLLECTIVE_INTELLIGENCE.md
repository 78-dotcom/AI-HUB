# Collective Intelligence

The first AI HUB Collective Intelligence release is an opt-in, authenticated workflow at \`/collective\`.

## Roles

- **Lead thinker** creates the first proposal.
- **Independent challenger** receives the task and proposal and tries to find errors, missing assumptions, counterexamples and risks.
- **Coordinator (optional)** receives both prior outputs and produces a reconciled result, explicitly retaining unresolved disagreements and uncertainty.

Choose two or three distinct configured text models. The workflow is staged: the lead proposal appears first and remains editable; only after you approve or revise it does the challenger run. The critique is also editable before an optional coordinator synthesizes the final answer. You decide whether to continue after each stage. If a stage fails, earlier outputs remain visible.

## Model pricing configuration

Each model object in \`AI_PROVIDERS_JSON\` may include:

- \`input_cost_per_1m_usd\`
- \`output_cost_per_1m_usd\`

Both must be finite, non-negative numbers for every selected model. Prices are USD per one million tokens and must be taken from the relevant provider's current published pricing. Do not guess or copy prices between model versions.

If pricing is absent or invalid, Collective Intelligence fails closed before making provider calls. No price is inferred from model names. Existing ordinary chat remains unaffected.

## Spend and verification safeguards

- The user sets an estimated budget ceiling from USD 0.001 to USD 1.00.
- Output is capped at 700 tokens per thinker/challenger and 900 tokens for the coordinator.
- The backend estimates cost before making any provider request and rejects an estimate above the user's ceiling.
- Actual cost is reported only when the provider returns token usage and configured pricing is available.
- The estimate is not a provider-enforced hard spending limit. Provider-side limits should remain enabled.
- Re-running a stage or starting the workflow again can create additional provider charges; the budget estimate is for one pass through the selected roles, not a lifetime/session wallet.
- Multi-model agreement is not external fact verification. Important claims still need independent sources or evidence.

No new database tables, migrations, secrets, payment flows, or public assistant publishing are introduced by this release.
