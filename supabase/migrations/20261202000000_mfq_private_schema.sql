-- Bootstrap the private Match-Factor schema on a clean Supabase database.
-- Production already has this schema; IF NOT EXISTS makes this migration safe there.
CREATE SCHEMA IF NOT EXISTS mfq AUTHORIZATION postgres;

REVOKE ALL ON SCHEMA mfq FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA mfq TO service_role;
