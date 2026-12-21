-- Match-Factor: strict minimum of three independent upstream source owners.
-- Unknown ownership remains NULL and cannot pass either verified view.
CREATE TABLE IF NOT EXISTS mfq.source_owner_registry (
  upstream_owner_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_key text NOT NULL UNIQUE,
  owner_name text NOT NULL,
  verification_basis text NOT NULL,
  reviewed_at_utc timestamptz NOT NULL DEFAULT now(),
  notes text NOT NULL DEFAULT '',
  CONSTRAINT source_owner_key_nonempty CHECK (length(trim(owner_key)) > 0),
  CONSTRAINT source_owner_name_nonempty CHECK (length(trim(owner_name)) > 0)
);

ALTER TABLE mfq.research_sources
  ADD COLUMN IF NOT EXISTS upstream_owner_id uuid
  REFERENCES mfq.source_owner_registry(upstream_owner_id);

CREATE INDEX IF NOT EXISTS research_sources_upstream_owner_idx
  ON mfq.research_sources(upstream_owner_id);

INSERT INTO mfq.source_owner_registry (owner_key, owner_name, verification_basis, notes)
VALUES
 ('sportsleader_walrusquant', 'Sportsleader / WalrusQuant', 'Repository and service ownership reviewed together', 'Sportsleader hosted MCP endpoint and Sportsleader Data Releases are one owner group; never count them as independent confirmations.'),
 ('nba_league', 'National Basketball Association', 'Official NBA domains and organizational ownership', 'NBA.com Stats and NBA official injury report are one owner group. NBA terms restrict gambling-related use; owner registration does not grant data-use rights.'),
 ('nhl_league', 'National Hockey League', 'Official NHL domain and organizational ownership', 'NHL.com Stats and NHL official data endpoints are one owner group. Owner registration does not grant automated collection rights.')
ON CONFLICT (owner_key) DO UPDATE SET
 owner_name = EXCLUDED.owner_name,
 verification_basis = EXCLUDED.verification_basis,
 notes = EXCLUDED.notes;

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'sportsleader_walrusquant'
  AND s.source_name IN ('Sportsleader MCP — Match-Factor hosted endpoint', 'Sportsleader Data Releases');

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'nba_league'
  AND s.source_name IN ('NBA.com Stats', 'NBA Official Injury Report');

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'nhl_league'
  AND s.source_name IN ('NHL.com Stats');

-- A fact passes only when three reviewed owner groups agree on one value.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|',
    upper(trim(o.sport)),
    lower(trim(o.competition)),
    lower(trim(o.event_name)),
    lower(trim(o.subject)),
    lower(trim(o.fact_type))
  )) AS fact_key,
  min(o.sport) AS sport,
  min(o.competition) AS competition,
  min(o.event_name) AS event_name,
  min(o.subject) AS subject,
  min(o.fact_type) AS fact_type,
  min(o.fact_value::text)::jsonb AS fact_value,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(o.observed_at_utc) AS latest_observed_at_utc
FROM mfq.research_observations o
JOIN mfq.research_sources s ON s.source_id = o.source_id
WHERE s.upstream_owner_id IS NOT NULL
GROUP BY
  upper(trim(o.sport)),
  lower(trim(o.competition)),
  lower(trim(o.event_name)),
  lower(trim(o.subject)),
  lower(trim(o.fact_type))
HAVING count(DISTINCT s.upstream_owner_id) >= 3
   AND count(DISTINCT o.fact_value) = 1;

-- History passes only when three reviewed owner groups agree on core fields.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  h.sport,
  h.competition,
  h.season,
  h.match_id,
  h.match_date,
  h.entity_type,
  h.entity_name,
  min(h.opponent_name) AS opponent_name,
  min(h.result) AS result,
  min(h.score) AS score,
  min(h.stats::text)::jsonb AS stats,
  min(h.lineup_context::text)::jsonb AS lineup_context,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(h.collected_at_utc) AS latest_collected_at_utc
FROM mfq.entity_match_history h
JOIN mfq.research_sources s ON s.source_id = h.source_id
WHERE s.upstream_owner_id IS NOT NULL
GROUP BY h.sport, h.competition, h.season, h.match_id, h.match_date, h.entity_type, h.entity_name
HAVING count(DISTINCT s.upstream_owner_id) >= 3
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.stats) = 1
   AND count(DISTINCT h.lineup_context) = 1;
