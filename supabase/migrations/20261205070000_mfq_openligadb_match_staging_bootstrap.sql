-- Bootstrap the OpenLigaDB staging table before the earlier hardening
-- migration (20261205071914) enables RLS and installs its append-only guard.
-- The later 20261205233500 migration remains as an idempotent compatibility
-- declaration; this migration makes a clean database replay the same order
-- as the already-provisioned project.
CREATE TABLE IF NOT EXISTS mfq.openligadb_match_staging (
  staging_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id),
  sport text NOT NULL CHECK (sport = 'FOOTBALL'),
  competition text NOT NULL,
  season text NOT NULL,
  source_event_id text NOT NULL,
  match_date date NOT NULL,
  home_name text NOT NULL,
  away_name text NOT NULL,
  home_score integer NOT NULL CHECK (home_score >= 0),
  away_score integer NOT NULL CHECK (away_score >= 0),
  status text NOT NULL,
  source_url text NOT NULL,
  collected_at_utc timestamptz NOT NULL,
  payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
  raw_record jsonb NOT NULL,
  created_at_utc timestamptz NOT NULL DEFAULT now(),
  UNIQUE (source_id, source_event_id)
);

CREATE INDEX IF NOT EXISTS idx_mfq_openligadb_staging_event
  ON mfq.openligadb_match_staging (competition, season, match_date);

REVOKE ALL ON TABLE mfq.openligadb_match_staging FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE mfq.openligadb_match_staging TO service_role;
