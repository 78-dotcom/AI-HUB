# Supabase account storage for AI HUB

The deployed AI HUB web app uses Supabase PostgreSQL through the server-side
Edge Function `aihub-db`. It does **not** connect to Supabase directly through
SQLAlchemy and does not use `DATABASE_URL` for current account persistence.

## Runtime architecture

1. The Render web service calls `/functions/v1/aihub-db` using the Supabase
   URL and anon/publishable key plus a private `AI_HUB_DB_BRIDGE_TOKEN`.
2. The Edge Function requires a valid Supabase JWT and a 64-character bridge
   token. It hashes the bridge token and checks the active, expiring record in
   `public.ai_hub_migration_auth`.
3. Only after authorization does the function execute the narrowly scoped
   account operations using its server-side database connection.
4. The browser never receives the bridge token or database credential.

## Required Render environment variables

Set these on the AI-HUB web service (never commit values):

- `SUPABASE_URL` — project URL.
- `SUPABASE_ANON_KEY` — anon/publishable key used for the Edge Function request.
- `AI_HUB_DB_BRIDGE_TOKEN` — private 64-character hexadecimal bridge token.
- `HUB_SIGNUP_CODE` — invitation code; registration remains disabled without it.
- `HUB_SESSION_SECRET` — signing key for the private preview session.

The Supabase Edge Function also requires its server-side `SUPABASE_DB_URL`
secret. The database stores only the SHA-256 hash of the bridge token in
`ai_hub_migration_auth`; do not store the raw token in a database table.

## Account tables and operations

The `aihub-db` function supports account creation and lookup, session
creation/validation/revocation, conversation and message persistence,
preferences, usage-event recording, and a transactional rollback self-test.
The deployed application uses these operations through `accounts.py` and
`conversations.py`.

## Verification

- `GET /api/auth/status` reports whether the account-storage bridge responds
  and whether invitation-only registration is enabled.
- At application startup, the backend runs the bridge CRUD/rollback self-test.
- Supabase Edge Function logs should show successful requests to
  `/functions/v1/aihub-db`.
- Confirm that test account creation, login, chat persistence, preferences and
  usage records work before enabling additional users.

The Render resource `AI-HUB-DB` is a retired, suspended legacy database and is
not required for this architecture. The legacy `DATABASE_URL` path in
`accounts.py` is intentionally disabled. Do not follow old instructions that
recommend reconnecting that Render PostgreSQL instance.

## Security

Keep `AI_HUB_DB_BRIDGE_TOKEN`, `SUPABASE_DB_URL`, and any provider credentials
in the hosting platform's secret manager. Do not expose them in browser code,
mobile clients, GitHub, or chat. The Edge Function must remain JWT-protected,
and the bridge token must remain private.
