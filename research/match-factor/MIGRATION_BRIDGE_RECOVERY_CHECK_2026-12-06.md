# Render migration bridge recovery check — 2026-12-06

## Purpose

Determine whether the deployed Render migration bridge can recover the authoritative SQL bodies for the three Production-only AI HUB migrations:

- `20261203011919_ai_hub_initial_schema.sql`
- `20261203015902_ai_hub_temporary_migration_staging.sql`
- `20261204131916_lock_server_only_tables_and_index_usage_conversation.sql`

This check is read-only. No environment-variable values, secrets, source-database credentials, or payloads were retrieved.

## Services and logs inspected

Render services:
- `AI-HUB-Migration-Bridge-a8p7`
- `AI-HUB`

Logs were queried for 2026-12-03 through 2026-12-06, filtering migration-related events.

## Evidence

The bridge service log contains:
- `[migration] one-shot export starting`
- early failed attempts, including `502 Migration did not complete; source data was not confirmed as transferred.`
- a later source inventory:
  `account_sessions=0, conversations=0, messages=0, usage_events=0, user_preferences=0, users=0`
- a bridge attempt where `begin` returned HTTP 200 but `commit` returned HTTP 500, followed by `Migration bridge commit failed with HTTP 500`
- a subsequent run where `begin`, `commit` and `finish` returned HTTP 200 and the one-shot export reported `ok=true`, with all six table counts still zero.

The AI-HUB service log independently reports:
- `503 Source database is not configured.`
- `startup export failed: 503 Source database is not configured.`

## Conclusion

The migration bridge is **not an authoritative recovery source** for the three missing SQL files.

The successful bridge run transferred zero records from six listed application tables. It did not demonstrate that migration source files, migration history, schema DDL, or SQL bodies were exported. The AI-HUB service's source-database configuration error further confirms that the source connection was not established in the inspected run.

Do not infer that the bridge has completed a migration or recovered SQL just because its final run returned `ok=true`; the returned counts are all zero.

## Safe next recovery routes

1. Recover the exact migration files from an owner-controlled source archive, local development checkout, CI artifact, or database backup that explicitly contains migration files.
2. If a database backup is available, use it only to inspect catalog state and migration metadata; do not reconstruct original SQL from catalog state and label it as original.
3. Compare recovered file bytes and hashes against the Production objects and migration ledger where possible.
4. Only after authoritative recovery, add the exact originals to the repository and rerun a clean ordered migration replay.

## Guardrails retained

- No Production SQL writes.
- No migration repair.
- No no-op placeholder migrations.
- No guessed/reconstructed SQL.
- No deploy or merge.
- PR #58 remains Draft and blocked until the authoritative SQL is recovered.

**Result: Render bridge route exhausted as a source of original SQL; recovery remains open.**
