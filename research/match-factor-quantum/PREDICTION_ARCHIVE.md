# Prospective prediction archive

This is the first operational step toward a genuine walk-forward evaluation.
It stores only forecasts created before kickoff and preserves independent,
timestamped odds snapshots and later settlements. It does not collect sports
data, bookmaker prices, or settle matches automatically.

## Initialize

```bash
python research/match-factor-quantum/prediction_archive.py init
```

Default database: `data/match_factor_archive.sqlite`. Keep this database out of
Git; back it up and restrict access. SQLite is a local prototype, not yet a
multi-worker production store.

## Add a pre-match prediction

Create a JSON file using this shape (replace every example value with genuine,
verified information):

```json
{
  "prediction_id": "unique-id",
  "event_id": "provider-event-id",
  "sport": "NBA",
  "market": "moneyline",
  "kickoff_utc": "2026-12-10T20:00:00Z",
  "prediction_time_utc": "2026-12-10T18:00:00Z",
  "probabilities": {"home": 0.60, "away": 0.40},
  "model_name": "match-factor-baseline",
  "model_version": "0.1.0",
  "data_sources": [
    {
      "name": "licensed-provider",
      "captured_at_utc": "2026-12-10T17:50:00Z",
      "rights_verified": true
    }
  ],
  "feature_snapshot_sha256": "optional-sha256-of-immutable-feature-snapshot",
  "notes": ""
}
```

The example is a schema illustration, not a real pick or data source. A source
must be independently checked for rights covering betting-related analysis,
storage, and any intended public/commercial use before setting
`rights_verified` to true. The flag is an audit assertion, not a legal review.

```bash
python research/match-factor-quantum/prediction_archive.py add-prediction --json prediction.json
```

The archive rejects predictions at/after kickoff, any attempt to write a prediction after the event has started (even with a backdated prediction timestamp), future timestamps, timezone-naive timestamps,
invalid probability distributions, missing provenance, source snapshots
captured after prediction time, and sources not marked rights-verified.
Prediction rows are immutable: duplicate IDs fail rather than overwrite. The same event and market may have one record per model name/version, allowing baseline and hybrid forecasts to be archived for direct comparison without overwriting each other.

## Add odds snapshots

Each price observation is a separate append-only record. Record the bookmaker,
capture timestamp, source and complete outcome set:

```bash
python research/match-factor-quantum/prediction_archive.py add-odds \
  --prediction-id unique-id --bookmaker Pinnacle \
  --captured-at-utc 2026-12-10T19:00:00Z \
  --odds-json '{"home":1.70,"away":2.20}' \
  --source-name licensed-odds-feed
```

Only snapshots actually written before kickoff, with capture timestamps no later than the write time, decimal odds greater than 1 and outcome keys
matching the prediction market are accepted. This command does not connect to
Pinnacle or imply that a feed/license exists.

## Settle and export

```bash
python research/match-factor-quantum/prediction_archive.py settle \
  --prediction-id unique-id --actual home \
  --settlement-rule "documented market settlement rule" \
  --settled-at-utc 2026-12-10T23:00:00Z --source-name official-results
python research/match-factor-quantum/prediction_archive.py export --csv data/backtest.csv
python research/match-factor-quantum/market_backtest.py --csv data/backtest.csv
```

Settlement is a separate record and cannot be entered before kickoff. Export
includes settled predictions only and the latest archived pre-match odds
snapshot, if one exists. Review pushes, voids, retirements, dead heats, overtime
rules and Asian-market settlement manually; this first version deliberately
supports simple mutually-exclusive outcomes only.

## PostgreSQL / Supabase backing schema

A persistent PostgreSQL schema has been provisioned in the existing Supabase
Free project. The migration source is versioned in
`research/match-factor-quantum/migrations/`:

1. `001_create_postgres_prediction_archive.sql`
2. `002_harden_mfq_trigger_function_search_path.sql`

It creates the private `mfq` schema with three tables:
`predictions`, `odds_snapshots`, and `settlements`. RLS is enabled on all
three tables. No policies or grants are provided to `anon` or
`authenticated`; only the server-side `service_role` receives schema/table
access. Never expose a service-role key in a browser, mobile client, public
repository, or logs.

Database triggers enforce append-only records, pre-kickoff prediction and odds
writes, valid probability distributions, matching complete odds outcomes,
source provenance with explicit `rights_verified=true`, and settlement only
after kickoff. Trigger functions use a fixed empty search path and are not
directly executable by public client roles.

The migration was applied to the connected Supabase project and verified:
all three tables exist with RLS enabled; the two migrations are recorded.
A transaction-level smoke test inserted a valid prediction and odds snapshot,
then verified rejection of a prediction update, invalid probability sum,
mismatched odds outcomes, and a pre-kickoff settlement. The test transaction
was rolled back; the database contains no test records.

**API integration:** an authenticated FastAPI adapter is implemented in
`archive_api.py` and mounted at `/api/archive` by `mfq_quantum_lab.py`.
It provides protected status, prediction, odds and settlement endpoints.
It fails closed unless both `MFQ_ARCHIVE_DATABASE_URL` and
`MFQ_ARCHIVE_API_KEY` are configured as private server environment variables.
The API has not yet been enabled in Render, and no live writes have been made.

Before enabling it, configure a dedicated least-privilege PostgreSQL login
role with only SELECT/INSERT access and matching RLS policies, store its
connection string and a high-entropy bearer key in Render's secret environment,
and verify the actual Render-to-Supabase connection. Render's network requires
Supavisor session mode (IPv4, port 5432) rather than the Free project's
IPv6-only direct connection. Do not use the Supabase service-role key as the
application's routine database credential.

The SQLite CLI remains a local research tool and must not be used as Render
persistent storage.

## Safeguards and limitations

- UTC-aware timestamps and strict pre-kickoff guards prevent obvious leakage.
- Original probability and odds snapshots are append-only.
- Source names, capture timestamps, model version and optional feature hash
  provide basic provenance.
- Do not store API secrets or personal data in notes.
- No predictions or odds are backfilled after kickoff or reconstructed from final scores.
- No automated collection is enabled by this archive.
- Do not treat this local SQLite prototype as production-grade multi-user
  storage. A managed database, migrations, access control, backups, audit
  monitoring and retention policy are required before service integration.
