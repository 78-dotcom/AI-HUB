-- Global Match-Factor evidence policy: exactly one primary + one independent control.
-- Applies to all eight directions. Single-source rows may remain in raw research,
-- but never enter verified history, training or backtests.

CREATE OR REPLACE VIEW mfq.verified_entity_match_history_1plus1
WITH (security_invoker = true) AS
SELECT
  h.sport,
  min(h.competition) AS competition,
  min(h.season) AS season,
  min(h.match_date) AS match_date,
  min(h.entity_type) AS entity_type,
  min(h.entity_name) AS entity_name,
  min(h.opponent_name) AS opponent_name,
  min(h.venue_or_surface) AS venue_or_surface,
  min(h.result) AS result,
  min(h.score) AS score,
  h.canonical_event_key,
  h.canonical_entity_key,
  count(DISTINCT s.upstream_owner_id)::integer AS independent_owner_count,
  array_agg(DISTINCT own.owner_key ORDER BY own.owner_key) AS corroborating_owner_keys,
  array_agg(DISTINCT s.upstream_owner_id::text ORDER BY s.upstream_owner_id::text) AS corroborating_upstream_owner_ids,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  array_agg(DISTINCT h.source_url ORDER BY h.source_url) AS source_urls,
  max(h.collected_at_utc) AS latest_collected_at_utc,
  (min(h.stats::text))::jsonb AS stats,
  (min(h.lineup_context::text))::jsonb AS lineup_context,
  false AS prediction_eligible
FROM mfq.entity_match_history h
JOIN mfq.research_sources s
  ON s.source_id = h.source_id
 AND s.enabled IS TRUE
 AND s.rights_cleared IS TRUE
 AND s.rights_reviewed_at_utc IS NOT NULL
 AND NULLIF(btrim(s.rights_notes), '') IS NOT NULL
 AND s.upstream_owner_id IS NOT NULL
JOIN mfq.source_owner_registry own
  ON own.upstream_owner_id = s.upstream_owner_id
WHERE NULLIF(btrim(own.owner_key), '') IS NOT NULL
  AND NULLIF(btrim(own.verification_basis), '') IS NOT NULL
  AND NULLIF(btrim(s.base_url), '') IS NOT NULL
  AND h.source_url ~ '^https://[^/:?#]+'
  AND (
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\\.', ''))
    OR lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\\.', ''))
    OR (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) = 'raw.githubusercontent.com'
    )
  )
  AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  AND h.match_date IS NOT NULL
  AND NULLIF(btrim(h.entity_name), '') IS NOT NULL
  AND NULLIF(btrim(h.opponent_name), '') IS NOT NULL
  AND NULLIF(btrim(h.result), '') IS NOT NULL
  AND NULLIF(btrim(h.score), '') IS NOT NULL
GROUP BY h.sport, h.canonical_event_key, h.canonical_entity_key
HAVING count(DISTINCT s.upstream_owner_id) = 2
   AND count(DISTINCT h.season) <= 1
   AND count(DISTINCT h.match_date) = 1
   AND count(DISTINCT h.competition) = 1
   AND count(DISTINCT h.entity_type) = 1
   AND count(DISTINCT h.entity_name) = 1
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.venue_or_surface) <= 1;

GRANT SELECT ON mfq.verified_entity_match_history_1plus1 TO anon;
COMMENT ON VIEW mfq.verified_entity_match_history_1plus1 IS
'Exactly two independent upstream owners: one primary source plus one independent control source. Exact event/entity and field agreement required. Research-only; never prediction-eligible by itself.';

-- Keep the historical view name as a compatibility alias only. It no longer
-- represents a three-source rule; consumers should use the 1plus1 view.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history_3source
WITH (security_invoker = true) AS
SELECT
  sport, competition, season, match_date, entity_type, entity_name,
  opponent_name, venue_or_surface, result, score, canonical_event_key,
  canonical_entity_key, independent_owner_count, corroborating_owner_keys,
  corroborating_upstream_owner_ids, corroborating_sources, source_urls,
  latest_collected_at_utc, prediction_eligible
FROM mfq.verified_entity_match_history_1plus1;

GRANT SELECT ON mfq.verified_entity_match_history_3source TO anon;
COMMENT ON VIEW mfq.verified_entity_match_history_3source IS
'DEPRECATED compatibility alias for mfq.verified_entity_match_history_1plus1. Despite the historical name, the rule is exactly one primary plus one independent control source; no third source is required.';

-- The protected read RPC must use the explicit 1+1 view, which includes
-- upstream owner IDs needed by the adapter to validate provenance.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef(
    'public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure
  );
  IF position('FROM mfq.verified_entity_match_history h' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected verified entity history source was not found in mfq_read_research_bundle';
  END IF;
  v_definition := replace(
    v_definition,
    'FROM mfq.verified_entity_match_history h',
    'FROM mfq.verified_entity_match_history_1plus1 h'
  );
  EXECUTE v_definition;
END
$migration$;

-- Enforce exactly two source records from exactly two distinct upstream owners.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef(
    'mfq.verify_archive_sources(jsonb,timestamptz,integer,text,text[])'::regprocedure
  );
  v_definition := replace(
    v_definition,
    'IF p_min_distinct_owners NOT IN (1, 3) THEN',
    'IF p_min_distinct_owners <> 2 THEN'
  );
  v_definition := replace(
    v_definition,
    'IF jsonb_array_length(p_sources) < p_min_distinct_owners',
    'IF jsonb_array_length(p_sources) <> 2'
  );
  v_definition := replace(
    v_definition,
    'IF jsonb_array_length(p_sources) < p_min_distinct_owners OR jsonb_array_length(p_sources) > 20 THEN',
    'IF jsonb_array_length(p_sources) <> 2 THEN'
  );
  v_definition := replace(
    v_definition,
    'v_distinct_owners < p_min_distinct_owners',
    'v_distinct_owners <> 2'
  );
  v_definition := replace(
    v_definition,
    'minimum distinct upstream owner count must be 1 for odds quotes or 3 for verified facts',
    'minimum distinct upstream owner count must be exactly 2: one primary plus one independent control source'
  );
  IF position('jsonb_array_length(p_sources) <> 2' IN v_definition) = 0
     OR position('v_distinct_owners <> 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Archive source validator could not be upgraded to exact 1+1';
  END IF;
  EXECUTE v_definition;
END
$migration$;


-- Normalize every legacy verified view to the same exact 1+1 rule.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_viewdef('mfq.verified_research_facts'::regclass, true);
  IF position('count(DISTINCT s.upstream_owner_id) >= 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected 1+1 owner threshold not found in verified_research_facts';
  END IF;
  v_definition := replace(
    v_definition,
    'count(DISTINCT s.upstream_owner_id) >= 2',
    'count(DISTINCT s.upstream_owner_id) = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_research_facts AS ' || v_definition;

  v_definition := pg_get_viewdef('mfq.verified_score_history'::regclass, true);
  IF position('f.independent_owner_count >= 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected 1+1 owner threshold not found in verified_score_history';
  END IF;
  v_definition := replace(
    v_definition,
    'f.independent_owner_count >= 2',
    'f.independent_owner_count = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_score_history AS ' || v_definition;

  v_definition := pg_get_viewdef('mfq.verified_entity_match_history'::regclass, true);
  IF position('count(DISTINCT s.upstream_owner_id) >= 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected 1+1 owner threshold not found in verified_entity_match_history';
  END IF;
  v_definition := replace(
    v_definition,
    'count(DISTINCT s.upstream_owner_id) >= 2',
    'count(DISTINCT s.upstream_owner_id) = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_entity_match_history WITH (security_invoker = true) AS ' || v_definition;
END
$migration$;

COMMENT ON VIEW mfq.verified_research_facts IS
'Exactly one primary plus one independent control source. Single-source facts remain raw/unverified and are excluded from this verified view.';
COMMENT ON VIEW mfq.verified_score_history IS
'Exactly one primary plus one independent control source; verified final-score history only, prediction-ineligible.';
COMMENT ON VIEW mfq.verified_entity_match_history IS
'Exactly one primary plus one independent control source; legacy verified-history view aligned to the global 1+1 rule.';
