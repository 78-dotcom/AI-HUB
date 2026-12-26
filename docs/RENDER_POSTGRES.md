# Legacy Render PostgreSQL setup — historical reference only

**Do not use this guide to configure the current AI HUB account store.**

The current application routes individual-account authentication and account-owned data through the protected Supabase Edge Function `aihub-db`. In `accounts.py`, the legacy `_database_url()` function intentionally returns an empty string, and an automated test verifies that a configured `DATABASE_URL` is not used as a fallback.

Setting `DATABASE_URL` in Render alone therefore does not enable account registration, login, conversation sync, preferences, or usage storage.

For the current configuration, follow [the Supabase account storage bridge guide](SUPABASE.md). The required backend environment variables are:

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `AI_HUB_DB_BRIDGE_TOKEN`
- `HUB_SIGNUP_CODE` (only when invitation registration should be enabled)

The historical Render PostgreSQL resource and the original SQLAlchemy schema may remain in the project for reference or a future planned migration. Do not delete, repurpose, or migrate any database resource as part of routine application work. Any future storage migration must be separately planned, backed up, verified, and explicitly approved.
