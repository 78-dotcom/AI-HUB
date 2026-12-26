# AI HUB

AI HUB is a multilingual early-access AI workspace that brings models from multiple providers into one interface. The codebase supports invitation-based individual accounts and shared product workflows; it is not yet a public general-availability launch.

## Current state

- Responsive web chat with English and Russian interface text.
- FastAPI backend; provider API keys stay on the server.
- OpenAI-compatible provider adapter, with OpenRouter available as the simple default integration.
- Server-side model list and model selection.
- Account preferences sync for language and preferred model.
- Per-account successful request and provider-reported token usage tracking.
- Configurable per-model input/output pricing and preflight cost estimates for supported multi-model workflows; workflows fail closed when required prices are missing.
- Invitation-based individual account registration and login, plus a signed HTTP-only session cookie, baseline security headers, and process-local login throttling.
- Implemented early-release workflows in the current codebase: AI HUB Auto model routing, custom assistants, text-file context, image understanding, browser voice input/read-aloud, Collective Intelligence, Deep Research, and side-by-side comparison of 2–4 text models.
- GitHub Actions runs unit tests and Python compilation checks.

The live Render service currently runs the web app from the repository's `Dockerfile`. The Telegram bot prototype in `app.py` is separate and is not part of that web deployment.

## Account storage and database bridge

Individual account authentication and account-owned data use the protected Supabase Edge Function `aihub-db`. The web backend calls this function for account sessions, conversations, messages, preferences, and usage records. The current application deliberately disables the legacy direct SQLAlchemy `DATABASE_URL` fallback; setting a Render PostgreSQL URL alone does not enable account storage.

Configure these server-side Render environment variables:

- `SUPABASE_URL` — Supabase project URL.
- `SUPABASE_ANON_KEY` — Supabase anon/public API key, used by the backend to call the Edge Function.
- `AI_HUB_DB_BRIDGE_TOKEN` — private 64-character bridge token shared with the deployed `aihub-db` function.
- `HUB_SIGNUP_CODE` — private invitation code; registration remains closed without it.

The `/api/auth/status` endpoint checks whether the bridge is reachable and whether invitation-based registration is enabled. Never expose the bridge token, database credentials, or provider API keys to browser code. See [the current Supabase bridge guide](docs/SUPABASE.md). The old Render direct-PostgreSQL instructions are retained as a historical reference only: [legacy Render PostgreSQL guide](docs/RENDER_POSTGRES.md).

## Known MVP limitations

- Individual account registration and login remain invitation-only and require the Supabase `aihub-db` bridge (`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `AI_HUB_DB_BRIDGE_TOKEN`) plus private `HUB_SIGNUP_CODE` in the hosting environment.
- Account-owned chat history is stored server-side and syncs when the same individual account signs in on another device. The shared-workspace preview still uses browser-local history.
- Account signup is invitation-only; email verification, password recovery, distributed abuse protection, and admin account management are not implemented yet.
- No subscription checkout, payment processing, or user wallet/billing portal yet. Model price metadata and preflight estimates exist for supported multi-model workflows, but estimates are not provider-enforced hard spending caps.
- Only OpenAI-compatible chat-completion providers are supported by the current web backend.
- No native Android or iOS apps yet.

Do not expose a paid provider key through an unrestricted public deployment. Add provider credentials only through the hosting platform's secret manager, and keep provider spending limits enabled.

## Run the web app locally

1. Use Python 3.12 or newer.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Set the environment variables:

   - `HUB_ACCESS_PASSWORD` — password for the private preview.
   - `HUB_SESSION_SECRET` — long, random secret used to sign legacy preview sessions.
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `AI_HUB_DB_BRIDGE_TOKEN` — server-side account storage bridge settings.
   - `HUB_SIGNUP_CODE` — private invitation code; registration stays disabled unless the bridge and code are configured.
   - `OPENROUTER_API_KEY` — optional provider key for the default OpenRouter model.
   - `AI_PROVIDERS_JSON=[]` — use the simple OpenRouter setup when its key is present.
   - `OPENROUTER_MODEL` — optional model override; defaults to `openai/gpt-4.1-mini`.
   - `DEFAULT_MODEL` — optional configured model ID override.

5. Start the API and web app:

   ```bash
   uvicorn web_app:app --reload
   ```

Open `http://127.0.0.1:8000`.

## Configure multiple providers

Set `AI_PROVIDERS_JSON` to a JSON array. Each provider entry contains an ID, display name, OpenAI-compatible base URL, API key (or an environment-variable reference), and model IDs.

Example:

```json
[
  {
    "id": "openrouter",
    "name": "OpenRouter",
    "base_url": "https://openrouter.ai/api/v1",
    "api_key": "${OPENROUTER_API_KEY}",
    "models": ["openai/gpt-4.1-mini"]
  },
  {
    "id": "openai",
    "name": "OpenAI",
    "base_url": "https://api.openai.com/v1",
    "api_key": "${OPENAI_API_KEY}",
    "models": ["gpt-4.1-mini"]
  }
]
```

Model entries may also be objects when you want richer catalogue information:

```json
{
  "id": "vision-model",
  "name": "Vision Model",
  "description": "A short description shown in the model catalogue",
  "category": "vision",
  "capabilities": ["chat", "vision"],
  "input_modalities": ["text", "image"],
  "output_modalities": ["text"],
  "context_window": 128000
}
```

String model IDs remain supported for backward compatibility. The catalogue metadata is descriptive only: listing a capability does not add an image/audio/video API adapter by itself. Only configure capabilities that the provider and selected model actually support.

Only configure providers for which you have valid credentials and permission to use the models. Availability and pricing are controlled by each provider.

## Deploy on Render

The repository includes a Render Blueprint in `render.yaml` for the web service. The Blueprint currently declares the workspace-password/session settings and the default provider key. The Supabase account-bridge variables below must be added manually in the Render service's environment settings; they are not currently declared in the Blueprint:

- `HUB_ACCESS_PASSWORD` and `HUB_SESSION_SECRET` — private preview access.
- `OPENROUTER_API_KEY` — default OpenRouter provider, if used.
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `AI_HUB_DB_BRIDGE_TOKEN` — required account storage bridge.
- `HUB_SIGNUP_CODE` — private invitation code.

The Blueprint still contains a legacy `DATABASE_URL` placeholder for historical compatibility. The current account-storage code intentionally ignores it; do not treat it as an alternative to the Supabase bridge. Never commit real credentials, `.env` files, or API keys. The web service uses the root `Dockerfile`; the container starts Uvicorn on Render's `PORT`.

## Archived Match-Factor code

The Match-Factor product module and its discovery/odds API routes are disabled in the application source. The old page, retired Match-Factor API module and discovery test, and original Supabase Edge Function implementations are preserved under `archive/`, outside public assets and active runtime paths. The active Supabase Edge Functions `mfq-tavily-ingest` and `mfq-archive` have been deployed as reversible HTTP 410 retirement stubs and return `match_factor_disabled`; the historical implementations remain archived. The Render services `match-factor-sports-data` and `mfq-quantum-lab` are suspended. These changes disable the Match-Factor runtime without deleting legacy database tables or historical records; no database migration or production data change was performed.


## Telegram prototype

The Telegram bot remains an experimental, separate entry point. It is started with `python -m app` after setting `TELEGRAM_BOT_TOKEN`, provider credentials, and (for private use) `TELEGRAM_ALLOWED_USER_IDS`. Public bot access is disabled unless explicitly enabled with `BOT_PUBLIC_ACCESS=true`. It is not deployed by the current Render web service.

## Collective Intelligence (early release)

The authenticated, opt-in team workflow is available at `/collective`: a lead thinker proposes, an independent challenger reviews, and an optional coordinator reconciles the result. Users can edit each stage before sending it to the next role. It requires verified per-model USD pricing and applies a preflight budget check before provider calls. See [the configuration and safety guide](docs/COLLECTIVE_INTELLIGENCE.md). Cross-model review is not external fact verification.

## Deep Research (early release)

The authenticated `/research` workspace provides quick, standard and deep multi-query research using Tavily and a configured text model. Reports include source links and inline source IDs, plus checks for uncited or unknown source IDs. See [the Deep Research guide](docs/DEEP_RESEARCH.md). Retrieved content is untrusted and citations still require human verification.

## Smart model routing (early release)

The main composer includes **AI HUB Auto**, which recommends a model from declared task capabilities and explains the choice. Routing is deterministic and makes no provider call; users can override the recommendation. See [the routing guide](docs/SMART_MODEL_ROUTING.md).

## Custom assistants (early release)

Users can create up to 20 named assistants with custom system instructions, select them in the chat composer, and edit or delete them. Profiles are stored locally in the current browser; instructions are sent to the chosen provider only when used. See [the custom assistants guide](docs/CUSTOM_ASSISTANTS.md).

## Text file context (early release)

The chat composer can read small `.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.yaml`, `.yml` and `.log` files locally in the browser and include their text in a message. The raw file is not uploaded separately; extracted text is sent to the selected model and may be saved in chat history. See [the file context guide](docs/FILE_CONTEXT.md).

## Image understanding (early release)

The chat composer accepts up to two JPEG/PNG/WebP images, resizes them in the browser, and sends them only to a configured vision-capable model. Image bytes are not stored in chat history; only a placeholder is retained. AI HUB Auto can select a vision model. See [the image guide](docs/IMAGE_UNDERSTANDING.md).

## Voice workflow (early release)

The chat composer supports optional browser speech-to-text when available, and assistant replies can be read aloud with browser speech synthesis. Voice recognition behavior depends on the browser/device provider; AI HUB does not store raw microphone audio. See [the voice guide](docs/VOICE_WORKFLOW.md).

## Cost transparency (early release)

The model catalogue shows configured input/output prices and flags missing pricing. AI Team and Deep Research provide no-cost preflight estimates and require confirmation before paid provider calls. If pricing is missing, the app fails closed instead of guessing. See [the cost guide](docs/COST_TRANSPARENCY.md).

## Side-by-side model comparison (early release)

The /compare workspace sends one prompt to 2–4 selected text models in parallel and compares answers, response time and actual token costs. It runs a no-cost estimate and asks for confirmation before provider calls. See [the comparison guide](docs/MODEL_COMPARE.md).

## Product roadmap

1. Complete end-to-end stability, security, cost-control, and production smoke testing for the implemented workflows.
2. Strengthen account lifecycle controls: email verification, password recovery, distributed abuse protection, and administration.
3. Add more provider-native adapters and capability-aware model routing with tested fallback behavior.
4. Introduce quotas, subscription plans, and payment processing only after reliable usage and cost accounting is established.
5. Expand research, coding, media-generation, and agent workflows with clear permissions and cost controls.
6. Deliver Android and iOS clients on the shared backend.

Crypto-arbitrage is not part of the built-in product scope; users choose their own tools and workflows.
