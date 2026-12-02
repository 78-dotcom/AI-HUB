-- Secure the MFQ archive for server-side append-only ingestion.
BEGIN;

CREATE TABLE IF NOT EXISTS mfq.archive_ingest_keys (
    key_name text PRIMARY KEY,
    secret_sha256 text NOT NULL CHECK (secret_sha256 ~ '^[0-9a-f]{64}$'),
    enabled boolean NOT NULL DEFAULT true,
    created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
    last_used_at_utc timestamptz
);
ALTER TABLE mfq.archive_ingest_keys ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.archive_ingest_keys FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA mfq TO service_role;
GRANT SELECT, UPDATE ON TABLE mfq.archive_ingest_keys TO service_role;

-- Store only the SHA-256 digest; the raw ingestion key lives in Render secrets.
INSERT INTO mfq.archive_ingest_keys (key_name, secret_sha256, enabled)
VALUES ('render-mfq', 'df22c47afb69c5aa3c37a5fb49da6a7ebec0833e59c8f8c841bf4fff6666246f', true)
ON CONFLICT (key_name) DO NOTHING;

ALTER TABLE mfq.odds_snapshots ADD COLUMN IF NOT EXISTS idempotency_key uuid;
CREATE UNIQUE INDEX IF NOT EXISTS uq_mfq_odds_idempotency_key
    ON mfq.odds_snapshots (idempotency_key) WHERE idempotency_key IS NOT NULL;

REVOKE ALL ON TABLE mfq.predictions, mfq.odds_snapshots, mfq.settlements
    FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.predictions, mfq.odds_snapshots, mfq.settlements
    TO service_role;

CREATE OR REPLACE FUNCTION mfq.reject_archive_mutation()
RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, mfq
AS $$
BEGIN
    RAISE EXCEPTION 'MFQ archive is append-only; UPDATE and DELETE are prohibited'
        USING ERRCODE = '55000';
END;
$$;
REVOKE ALL ON FUNCTION mfq.reject_archive_mutation() FROM PUBLIC, anon, authenticated, service_role;

DROP TRIGGER IF EXISTS predictions_append_only ON mfq.predictions;
CREATE TRIGGER predictions_append_only BEFORE UPDATE OR DELETE ON mfq.predictions
    FOR EACH ROW EXECUTE FUNCTION mfq.reject_archive_mutation();
DROP TRIGGER IF EXISTS odds_snapshots_append_only ON mfq.odds_snapshots;
CREATE TRIGGER odds_snapshots_append_only BEFORE UPDATE OR DELETE ON mfq.odds_snapshots
    FOR EACH ROW EXECUTE FUNCTION mfq.reject_archive_mutation();
DROP TRIGGER IF EXISTS settlements_append_only ON mfq.settlements;
CREATE TRIGGER settlements_append_only BEFORE UPDATE OR DELETE ON mfq.settlements
    FOR EACH ROW EXECUTE FUNCTION mfq.reject_archive_mutation();

COMMIT;
