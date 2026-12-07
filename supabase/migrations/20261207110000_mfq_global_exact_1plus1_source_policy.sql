-- Match-Factor global 1+1 evidence policy.
-- Exactly one primary source plus exactly one independent control source for
-- every verified fact, score, settlement, odds observation and all eight sports.
-- Single-source records may remain in raw research only; they are unverified.

ALTER TABLE mfq.odds_snapshots
  ADD COLUMN IF NOT EXISTS data_sources jsonb NOT NULL DEFAULT '[]'::jsonb;

DO $migration$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid = 'mfq.odds_snapshots'::regclass
      AND conname = 'odds_snapshots_data_sources_pair_check'
  ) THEN
    ALTER TABLE mfq.odds_snapshots
      ADD CONSTRAINT odds_snapshots_data_sources_pair_check
      CHECK (
        data_sources = '[]'::jsonb
        OR (
          jsonb_typeof(data_sources) = 'array'
          AND jsonb_array_length(data_sources) = 2
        )
      ) NOT VALID;
  END IF;
END
$migration$;

ALTER TABLE mfq.odds_snapshots
  VALIDATE CONSTRAINT odds_snapshots_data_sources_pair_check;

COMMENT ON COLUMN mfq.odds_snapshots.data_sources IS
'Exactly two verified source records for new odds snapshots: one primary bookmaker quote plus one independent control quote. Empty array is retained only for legacy rows predating this policy.';

CREATE OR REPLACE VIEW mfq.verified_entity_match_history_1plus1
WITH (security_invoker = true) AS
SELECT
  h.sport,
  min(h.competition) AS competition,
  min(h.season) AS season,
  min(h.match_id) AS match_id,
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
  CASE WHEN count(DISTINCT h.stats::text) = 1 THEN min(h.stats::text)::jsonb ELSE NULL END AS stats,
  CASE WHEN count(DISTINCT h.lineup_context::text) = 1 THEN min(h.lineup_context::text)::jsonb ELSE NULL END AS lineup_context,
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

GRANT SELECT ON mfq.verified_entity_match_history_1plus1 TO anon, service_role;
COMMENT ON VIEW mfq.verified_entity_match_history_1plus1 IS
'Exactly one primary plus exactly one independent control source. Requires two distinct upstream owners, rights review and exact event/field agreement. Research-only and prediction-ineligible.';

-- Preserve the old view name as a compatibility alias, but remove its old
-- three-source semantics. All current readers are moved to the explicit name.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history_3source
WITH (security_invoker = true) AS
SELECT
  sport, competition, season, match_date, entity_type, entity_name,
  opponent_name, venue_or_surface, result, score, canonical_event_key,
  canonical_entity_key, independent_owner_count, corroborating_owner_keys,
  corroborating_upstream_owner_ids, corroborating_sources, source_urls,
  latest_collected_at_utc, prediction_eligible
FROM mfq.verified_entity_match_history_1plus1;

GRANT SELECT ON mfq.verified_entity_match_history_3source TO anon, service_role;
COMMENT ON VIEW mfq.verified_entity_match_history_3source IS
'DEPRECATED compatibility alias for mfq.verified_entity_match_history_1plus1. Historical name only; the rule is exactly 1+1, never three sources.';

-- Normalize the existing verified facts to exactly two owners; rebuild score history from the exact 1+1 entity view.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_viewdef('mfq.verified_research_facts'::regclass, true);
  IF position('count(DISTINCT s.upstream_owner_id) >= 3' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected legacy three-owner gate not found in verified_research_facts';
  END IF;
  v_definition := replace(
    v_definition,
    'count(DISTINCT s.upstream_owner_id) >= 3',
    'count(DISTINCT s.upstream_owner_id) = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_research_facts WITH (security_invoker = true) AS ' || v_definition;

  -- Do not infer home/away orientation from sorted canonical keys or from
  -- event-level home_score/away_score facts. Build team-perspective score rows
  -- only from the two independent entity-history records that agree exactly.
  EXECUTE $view$
    CREATE OR REPLACE VIEW mfq.verified_score_history
    WITH (security_invoker = true) AS
    SELECT
      h.sport,
      h.competition,
      h.season,
      h.match_id,
      h.match_date,
      h.entity_type,
      h.entity_name,
      h.opponent_name,
      upper(h.result) AS result,
      h.score,
      coalesce(
        h.stats,
        jsonb_build_object(
          'data_scope', 'verified_final_score_only',
          'xg_available', false,
          'shots_available', false,
          'player_metrics_available', false
        )
      ) AS stats,
      coalesce(
        h.lineup_context,
        jsonb_build_object('home_away', NULL, 'lineups_verified', false)
      ) AS lineup_context,
      h.independent_owner_count,
      h.corroborating_sources,
      h.latest_collected_at_utc,
      h.canonical_event_key,
      h.canonical_entity_key,
      h.corroborating_upstream_owner_ids,
      false AS prediction_eligible
    FROM mfq.verified_entity_match_history_1plus1 h
    WHERE upper(h.sport) = 'FOOTBALL'
      AND lower(h.entity_type) = 'team'
      AND h.match_id IS NOT NULL
      AND h.score ~ '^[0-9]+-[0-9]+
END
$migration$;

COMMENT ON VIEW mfq.verified_research_facts IS
'Exactly one primary plus one independent control source; single-source and dependent-source records remain outside this verified view.';
COMMENT ON VIEW mfq.verified_score_history IS
'Team-perspective football scores are projected only from exactly one primary plus one independent control entity-history pair that agrees on score and result. No home/away orientation is inferred from canonical key order or event-level score facts. Prediction-ineligible.';

-- Move the protected reader from the deprecated compatibility alias to the
-- explicit 1+1 view, preserving its SECURITY INVOKER definition and grants.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef(
    'public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure
  );
  IF position('mfq.verified_entity_match_history_3source h' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected legacy history view reference not found in protected research RPC';
  END IF;
  v_definition := replace(
    v_definition,
    'mfq.verified_entity_match_history_3source h',
    'mfq.verified_entity_match_history_1plus1 h'
  );
  EXECUTE v_definition;
END
$migration$;

-- Archive validation now accepts exactly two distinct upstream owners.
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
    'v_distinct_owners < p_min_distinct_owners',
    'v_distinct_owners <> 2'
  );
  v_definition := replace(
    v_definition,
    'minimum distinct upstream owner count must be 1 for odds quotes or 3 for verified facts',
    'minimum distinct upstream owner count must be exactly 2: one primary plus one independent control source'
  );
  IF position('p_min_distinct_owners <> 2' IN v_definition) = 0
     OR position('jsonb_array_length(p_sources) <> 2' IN v_definition) = 0
     OR position('v_distinct_owners <> 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Archive source validator could not be upgraded to exact 1+1';
  END IF;
  EXECUTE v_definition;
END
$migration$;

-- Update every archive action: source validation, odds observations and
-- settlement all pass an exact 1+1 pair. Odds snapshots persist both records.
DO $migration$
DECLARE
  v_definition text;
  v_old text;
  v_new text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);

  v_definition := replace(
    v_definition,
    E'v_prediction_time,\\n            3,\\n            v_sport',
    E'v_prediction_time,\\n            2,\\n            v_sport'
  );
  v_definition := replace(v_definition, 'v_settled, 3, v_sport', 'v_settled, 2, v_sport');

  v_old := $old$v_sources := jsonb_build_array(jsonb_build_object(
            'source_id', v_source_id,
            'captured_at_utc', p_payload->>'captured_at_utc',
            'url', p_payload->>'source_url'
        ));$old$;
  v_new := $new$v_sources := p_payload->'data_sources';$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy single-source odds payload builder not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  v_definition := replace(
    v_definition,
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 1, v_sport, ARRAY[''odds''])',
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY[''odds''])'
  );

  v_old := $old$v_verified_sources := mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY['odds']);
        v_source := v_verified_sources->0;
        v_source_owner_key := v_source->>'owner_key';$old$;
  v_new := $new$v_verified_sources := mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY['odds']);
        SELECT item.source INTO v_source
          FROM jsonb_array_elements(v_verified_sources) AS item(source)
         WHERE item.source->>'source_id' = v_source_id::text;
        IF v_source IS NULL OR v_source->>'url' IS DISTINCT FROM p_payload->>'source_url' THEN
            RAISE EXCEPTION 'primary odds source must match the supplied source_id and source_url' USING ERRCODE = '22023';
        END IF;
        v_source_owner_key := v_source->>'owner_key';$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy odds source selection not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  v_old := $old$source_id,source_owner_key,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(v_source->>'name',120),left(v_source->>'url',1000),
            v_source_id,v_source_owner_key,(p_payload->>'idempotency_key')::uuid$old$;
  v_new := $new$source_id,source_owner_key,data_sources,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(v_source->>'name',120),left(v_source->>'url',1000),
            v_source_id,v_source_owner_key,v_verified_sources,(p_payload->>'idempotency_key')::uuid$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy odds snapshot insert not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  IF position(E'v_prediction_time,\\n            3,\\n            v_sport' IN v_definition) > 0
     OR position('v_settled, 3, v_sport' IN v_definition) > 0
     OR position('v_prediction_time, 1, v_sport' IN v_definition) > 0 THEN
    RAISE EXCEPTION 'Archive RPC still contains an old source threshold';
  END IF;

  EXECUTE v_definition;
END
$migration$;


-- The older verified_entity_match_history view is also aligned to exactly 1+1
-- so no legacy consumer can retain a broader >=2 rule.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_viewdef('mfq.verified_entity_match_history'::regclass, true);
  IF position('count(DISTINCT s.upstream_owner_id) >= 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected legacy owner threshold not found in verified_entity_match_history';
  END IF;
  v_definition := replace(
    v_definition,
    'count(DISTINCT s.upstream_owner_id) >= 2',
    'count(DISTINCT s.upstream_owner_id) = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_entity_match_history WITH (security_invoker = true) AS ' || v_definition;
END
$migration$;

COMMENT ON VIEW mfq.verified_entity_match_history IS
'Legacy verified history aligned to exactly one primary plus one independent control source. The explicit rights-cleared 1+1 view is mfq.verified_entity_match_history_1plus1.';

      AND upper(h.result) IN ('W', 'D', 'L')
  $view$;
END
$migration$;

COMMENT ON VIEW mfq.verified_research_facts IS
'Exactly one primary plus one independent control source; single-source and dependent-source records remain outside this verified view.';
COMMENT ON VIEW mfq.verified_score_history IS
'Football score history verified by exactly one primary plus one independent control source. Prediction-ineligible until separate model calibration approval.';

-- Move the protected reader from the deprecated compatibility alias to the
-- explicit 1+1 view, preserving its SECURITY INVOKER definition and grants.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef(
    'public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure
  );
  IF position('mfq.verified_entity_match_history_3source h' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected legacy history view reference not found in protected research RPC';
  END IF;
  v_definition := replace(
    v_definition,
    'mfq.verified_entity_match_history_3source h',
    'mfq.verified_entity_match_history_1plus1 h'
  );
  EXECUTE v_definition;
END
$migration$;

-- Archive validation now accepts exactly two distinct upstream owners.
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
    'v_distinct_owners < p_min_distinct_owners',
    'v_distinct_owners <> 2'
  );
  v_definition := replace(
    v_definition,
    'minimum distinct upstream owner count must be 1 for odds quotes or 3 for verified facts',
    'minimum distinct upstream owner count must be exactly 2: one primary plus one independent control source'
  );
  IF position('p_min_distinct_owners <> 2' IN v_definition) = 0
     OR position('jsonb_array_length(p_sources) <> 2' IN v_definition) = 0
     OR position('v_distinct_owners <> 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Archive source validator could not be upgraded to exact 1+1';
  END IF;
  EXECUTE v_definition;
END
$migration$;

-- Update every archive action: source validation, odds observations and
-- settlement all pass an exact 1+1 pair. Odds snapshots persist both records.
DO $migration$
DECLARE
  v_definition text;
  v_old text;
  v_new text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);

  v_definition := replace(
    v_definition,
    E'v_prediction_time,\\n            3,\\n            v_sport',
    E'v_prediction_time,\\n            2,\\n            v_sport'
  );
  v_definition := replace(v_definition, 'v_settled, 3, v_sport', 'v_settled, 2, v_sport');

  v_old := $old$v_sources := jsonb_build_array(jsonb_build_object(
            'source_id', v_source_id,
            'captured_at_utc', p_payload->>'captured_at_utc',
            'url', p_payload->>'source_url'
        ));$old$;
  v_new := $new$v_sources := p_payload->'data_sources';$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy single-source odds payload builder not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  v_definition := replace(
    v_definition,
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 1, v_sport, ARRAY[''odds''])',
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY[''odds''])'
  );

  v_old := $old$v_verified_sources := mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY['odds']);
        v_source := v_verified_sources->0;
        v_source_owner_key := v_source->>'owner_key';$old$;
  v_new := $new$v_verified_sources := mfq.verify_archive_sources(v_sources, v_prediction_time, 2, v_sport, ARRAY['odds']);
        SELECT item.source INTO v_source
          FROM jsonb_array_elements(v_verified_sources) AS item(source)
         WHERE item.source->>'source_id' = v_source_id::text;
        IF v_source IS NULL OR v_source->>'url' IS DISTINCT FROM p_payload->>'source_url' THEN
            RAISE EXCEPTION 'primary odds source must match the supplied source_id and source_url' USING ERRCODE = '22023';
        END IF;
        v_source_owner_key := v_source->>'owner_key';$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy odds source selection not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  v_old := $old$source_id,source_owner_key,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(v_source->>'name',120),left(v_source->>'url',1000),
            v_source_id,v_source_owner_key,(p_payload->>'idempotency_key')::uuid$old$;
  v_new := $new$source_id,source_owner_key,data_sources,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(v_source->>'name',120),left(v_source->>'url',1000),
            v_source_id,v_source_owner_key,v_verified_sources,(p_payload->>'idempotency_key')::uuid$new$;
  IF position(v_old IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Legacy odds snapshot insert not found';
  END IF;
  v_definition := replace(v_definition, v_old, v_new);

  IF position(E'v_prediction_time,\\n            3,\\n            v_sport' IN v_definition) > 0
     OR position('v_settled, 3, v_sport' IN v_definition) > 0
     OR position('v_prediction_time, 1, v_sport' IN v_definition) > 0 THEN
    RAISE EXCEPTION 'Archive RPC still contains an old source threshold';
  END IF;

  EXECUTE v_definition;
END
$migration$;


-- The older verified_entity_match_history view is also aligned to exactly 1+1
-- so no legacy consumer can retain a broader >=2 rule.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_viewdef('mfq.verified_entity_match_history'::regclass, true);
  IF position('count(DISTINCT s.upstream_owner_id) >= 2' IN v_definition) = 0 THEN
    RAISE EXCEPTION 'Expected legacy owner threshold not found in verified_entity_match_history';
  END IF;
  v_definition := replace(
    v_definition,
    'count(DISTINCT s.upstream_owner_id) >= 2',
    'count(DISTINCT s.upstream_owner_id) = 2'
  );
  EXECUTE 'CREATE OR REPLACE VIEW mfq.verified_entity_match_history WITH (security_invoker = true) AS ' || v_definition;
END
$migration$;

COMMENT ON VIEW mfq.verified_entity_match_history IS
'Legacy verified history aligned to exactly one primary plus one independent control source. The explicit rights-cleared 1+1 view is mfq.verified_entity_match_history_1plus1.';
