# Legacy Render PostgreSQL resource — retired from active account storage

The Render resource `AI-HUB-DB` was provisioned as an early database option for
AI HUB. It is not the active account database. Its Free instance expired and is
currently suspended. The deployed application now stores account data through
the Supabase Edge Function `aihub-db`.

**Do not add this database's connection string as `DATABASE_URL` to the live
AI-HUB service.** The current `accounts.py` intentionally disables its legacy
SQLAlchemy fallback; reconnecting this expired resource would not restore
account persistence.

For the current architecture and recovery checks, see [SUPABASE.md](SUPABASE.md).
The separate `ai-hub-migration-bridge` Render service is a legacy migration
component, not the live account-storage path. Its historical HTTP 401/500 and
source-database errors do not indicate that the current Supabase Edge Function
is unavailable; verify the live path through `/api/auth/status` and the
`aihub-db` Edge Function logs.
