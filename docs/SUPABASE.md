# Supabase account storage bridge

AI HUB currently stores individual-account data through the Supabase Edge Function `aihub-db`. The FastAPI backend calls the function for account registration/login sessions, conversations, messages, preferences, and usage records.

**Important:** the legacy direct SQLAlchemy `DATABASE_URL` fallback is intentionally disabled in `accounts.py`. Do not follow old instructions that say to configure a PostgreSQL connection string in Render to enable account storage. The existing SQLAlchemy models remain useful for tests and migration/reference work, but are not the active deployed storage path.

## Required Render environment variables

Set these values in the AI HUB web service environment. Never paste credentials into GitHub, client-side JavaScript, or public documentation.

- `SUPABASE_URL`: the Supabase project URL, for example `https://<project-ref>.supabase.co`.
- `SUPABASE_ANON_KEY`: the project's anon/public API key. The backend sends it as the `apikey` and bearer authorization headers when calling the Edge Function.
- `AI_HUB_DB_BRIDGE_TOKEN`: a private high-entropy 64-character token. It is sent only in the `x-ai-hub-db-token` header and must match the bridge's configured token.
- `HUB_SIGNUP_CODE`: a separate private invitation code. Registration stays disabled unless the storage bridge is configured and this code is present.

The Edge Function endpoint called by the backend is `<SUPABASE_URL>/functions/v1/aihub-db`. It must be deployed and reachable. Do not replace the anon key with a service-role key in the browser or expose any database credential to users.

## Verify the bridge

1. Open `https://ai-hub-w6h6.onrender.com/api/auth/status`.
2. Confirm `database_configured: true`. This means the backend successfully reached the configured bridge's ping action.
3. Confirm `registration_enabled: true` only when invitation registration is intentionally enabled.
4. Sign in with an existing test account and verify that account-owned conversations and preferences load.
5. If testing registration, use a private invitation code and a test email address. Do not create real user accounts merely to test deployment health.

The production smoke workflow checks the health endpoint and the account status endpoint without creating accounts, chats, or database records.

## Data and security notes

- The backend, not the browser, calls the Edge Function.
- Account session tokens are hashed before they are stored by the backend/bridge workflow.
- Passwords are hashed with Argon2 before account creation.
- The bridge token is separate from the Supabase anon key and must remain private.
- Keep Supabase Row Level Security and the Edge Function's own authorization checks enabled. Do not expose service-role credentials or unrestricted table access to the client.
- Provider API keys are separate from Supabase credentials and must remain in the Render secret environment.
- Database backups, retention, free-tier quotas, and project pause policies depend on the current Supabase plan. Before public launch, verify backup/restore procedures and recovery objectives.

## Historical direct PostgreSQL setup

The previous direct-PostgreSQL setup used SQLAlchemy with `DATABASE_URL`. That path is intentionally disabled for the current application. The SQL schema and model definitions remain in the repository for test fixtures, compatibility, and migration/reference purposes; they do not prove that the deployed app is currently using a direct PostgreSQL connection.
