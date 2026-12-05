-- Append-only Tavily discovery ledger. Search hits are candidates, never verified sports facts.
CREATE TABLE IF NOT EXISTS mfq.tavily_discovery_candidates (
  candidate_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  direction text NOT NULL CHECK (direction IN (
    'NHL', 'NBA', 'KHL', 'FOOTBALL', 'TENNIS',
    'AMERICAN_FOOTBALL', 'VOLLEYBALL', 'MLB'
  )),
  competition_code text NOT NULL CHECK (length(btrim(competition_code)) > 0),
  discovery_provider text NOT NULL DEFAULT 'Tavily' CHECK (discovery_provider = 'Tavily'),
  query_text text NOT NULL CHECK (length(btrim(query_text)) BETWEEN 2 AND 500),
  result_url text NOT NULL CHECK (result_url ~ '^https://'),
  source_domain text NOT NULL CHECK (length(btrim(source_domain)) > 0),
  title text NOT NULL DEFAULT '' CHECK (length(title) <= 500),
  snippet text NOT NULL DEFAULT '' CHECK (length(snippet) <= 6000),
  published_date text NOT NULL DEFAULT '' CHECK (length(published_date) <= 80),
  search_score numeric CHECK (search_score IS NULL OR search_score BETWEEN 0 AND 1),
  dedupe_key text NOT NULL UNIQUE CHECK (dedupe_key ~ '^[0-9a-f]{64}$'),
  payload_sha256 text NOT NULL CHECK (payload_sha256 ~ '^[0-9a-f]{64}$'),
  discovered_at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX IF NOT EXISTS tavily_discovery_candidates_direction_date_idx
  ON mfq.tavily_discovery_candidates (direction, discovered_at_utc DESC);
CREATE INDEX IF NOT EXISTS tavily_discovery_candidates_domain_idx
  ON mfq.tavily_discovery_candidates (source_domain);

CREATE OR REPLACE FUNCTION mfq.reject_tavily_discovery_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'Tavily discovery candidates are append-only'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_tavily_discovery_append_only
  ON mfq.tavily_discovery_candidates;
CREATE TRIGGER trg_mfq_tavily_discovery_append_only
BEFORE UPDATE OR DELETE ON mfq.tavily_discovery_candidates
FOR EACH ROW EXECUTE FUNCTION mfq.reject_tavily_discovery_mutation();

ALTER TABLE mfq.tavily_discovery_candidates ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.tavily_discovery_candidates FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.tavily_discovery_candidates TO service_role;
REVOKE ALL ON FUNCTION mfq.reject_tavily_discovery_mutation() FROM PUBLIC, anon, authenticated;
