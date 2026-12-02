-- Generate stable identifiers in Postgres for Edge Function inserts.
ALTER TABLE mfq.predictions
    ALTER COLUMN prediction_id SET DEFAULT gen_random_uuid();
ALTER TABLE mfq.odds_snapshots
    ALTER COLUMN odds_snapshot_id SET DEFAULT gen_random_uuid();
