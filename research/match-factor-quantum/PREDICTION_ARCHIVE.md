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


## Production archive: Supabase PostgreSQL

The MFQ Render service now has a remote archive adapter targeting the existing
Supabase project and its private `mfq` schema. The three archive tables are
protected by RLS, service-only database RPCs and append-only triggers. The
private `mfq` schema is not exposed directly through the public Data API.

Render stores `MFQ_ARCHIVE_URL` and `MFQ_ARCHIVE_KEY` as environment secrets.
The key is never placed in source control or returned by the API. The public
Render write routes also require the same key in the `X-MFQ-Archive-Key`
request header; the Supabase Edge Function hashes it and checks the stored
SHA-256 digest before allowing a service-only RPC call.

Available routes:

- `GET /api/archive/status` — connectivity and record counts.
- `POST /api/archive/predictions` — archive a complete pre-match probability distribution.
- `POST /api/archive/odds` — append a complete pre-match odds snapshot. Include a UUID `idempotency_key` for safe retries.
- `POST /api/archive/settlements` — record the final outcome after kickoff.

Remote prediction payloads require at least two independently verified HTTPS
source domains. Every source must include `name`, `url`, `captured_at_utc`
and `rights_verified: true`. Source capture times must predate the prediction.
The flag is an operator assertion, not an automated legal determination.
Predictions and odds are rejected if the event has started; settlement is
rejected before kickoff or when the outcome is outside the archived distribution.

Example remote prediction body (illustrative only):

```json
{
  "event_id": "provider-event-id",
  "sport": "NBA",
  "market": "moneyline",
  "kickoff_utc": "2027-01-10T20:00:00Z",
  "prediction_time_utc": "2027-01-10T18:00:00Z",
  "probabilities": {"home": 0.60, "away": 0.40},
  "model_name": "mfq-ensemble",
  "model_version": "1.0.0",
  "data_sources": [
    {
      "name": "licensed-source-a",
      "url": "https://source-a.example/match",
      "captured_at_utc": "2027-01-10T17:50:00Z",
      "rights_verified": true
    },
    {
      "name": "licensed-source-b",
      "url": "https://source-b.example/match",
      "captured_at_utc": "2027-01-10T17:51:00Z",
      "rights_verified": true
    }
  ]
}
```

The SQLite commands above remain useful for isolated local research and CSV
exports. The deployed MFQ service writes to Supabase; it does not silently
mirror to SQLite. Archive ingestion is an explicit API action and does not
automatically convert incomplete single-selection candidates into fabricated
full-market probability distributions.
