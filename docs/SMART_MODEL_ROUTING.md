# Smart model routing

AI HUB Auto is a deterministic, authenticated model recommendation endpoint used by the main chat composer.

## How it works

- Classifies a request into coding, research, document, creative, business or general work using transparent English/Russian keyword rules.
- Compares the task requirements with model capabilities, input/output modalities, declared category and context window.
- Vision requests require image input support (or an explicit `vision`/`image_input` capability); image generation output alone is not sufficient.
- Returns the selected model, up to three alternatives and a human-readable reason.
- Uses stable tie-breaking so the same catalogue and prompt produce the same recommendation.
- Does not call an AI provider during routing. The selected model is called only after the user presses Send.

## Limits

- Routing is capability-based, not a live benchmark of model quality.
- It relies on accurate model metadata. If capabilities are missing, the router uses a general fallback where possible.
- It does not enforce a price budget or guarantee that the selected model is the cheapest. Users can inspect the selected model shown in the assistant reply and switch to a different model before sending.
- Auto can be overridden at any time by selecting a specific model.

No new secrets, database schema, provider calls, or background jobs are introduced by the routing decision itself.
