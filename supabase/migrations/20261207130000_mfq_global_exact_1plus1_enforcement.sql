-- Supersedes the temporary three-owner reconciliation from 2026-12-07.
-- Global rule: exactly one primary source plus exactly one independent control.
-- A third source is neither required nor counted. Single-source rows stay raw/unverified.

BEGIN;

UPDATE mfq.model_policies
SET policy_value =
  jsonb_set(
    jsonb_set(
      jsonb_set(
        jsonb_set(
          jsonb_set(policy_value,
            '{source_selection,primary_source_count}', '1'::jsonb, true),
          '{source_selection,control_source_count}', '1'::jsonb, true),
        '{source_selection,maximum_source_records_per_fact}', '2'::jsonb, true),
      '{source_selection,third_source_required}', 'false'::jsonb, true),
    '{source_selection,exact_pair_rule}',
    '"Exactly one primary source plus exactly one independent control source for every fact in all eight directions. Candidate lists are options, not a requirement to fetch all candidates. Third sources are not required or counted."'::jsonb,
    true
  ),
  notes = coalesce(notes, '') || ' Global exact 1+1 rule: one primary plus one independent control; candidate sources are options only.'
WHERE policy_key = 'daily_eight_sport_collection_and_settlement';

UPDATE mfq.model_policies
SET policy_value =
  jsonb_set(
    jsonb_set(
      jsonb_set(
        jsonb_set(policy_value,
          '{shared_gate,maximum_source_records_per_fact}', '2'::jsonb, true),
        '{shared_gate,third_source_required}', 'false'::jsonb, true),
      '{source_dependency_policy,primary_source_count}', '1'::jsonb, true),
    '{source_dependency_policy,control_source_count}', '1'::jsonb, true),
  notes = coalesce(notes, '') || ' Global exact 1+1 rule: exactly two distinct upstream owners and two source records per fact.'
WHERE policy_key = 'eight_sport_quality_framework';

DROP VIEW IF EXISTS mfq.verified_score_history CASCADE;
DROP VIEW IF EXISTS mfq.verified_research_facts CASCADE;
DROP VIEW IF EXISTS mfq.verified_entity_match_history_1plus1 CASCADE;

CREATE OR REPLACE VIEW mfq.verified_entity_match_history_1plus1
WITH (security_invoker = true)
AS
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
  CASE WHEN count(h.stats) = 2 AND count(DISTINCT h.stats::text) = 1
       THEN min(h.stats::text)::jsonb ELSE NULL::jsonb END AS stats,
  CASE WHEN count(h.lineup_context) = 2 AND count(DISTINCT h.lineup_context::text) = 1
       THEN min(h.lineup_context::text)::jsonb ELSE NULL::jsonb END AS lineup_context,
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
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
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
HAVING count(*) = 2
   AND count(DISTINCT h.source_id) = 2
   AND count(DISTINCT s.upstream_owner_id) = 2
   AND count(DISTINCT own.owner_key) = 2
   AND count(DISTINCT h.season) <= 1
   AND count(DISTINCT h.match_date) = 1
   AND count(DISTINCT h.competition) = 1
   AND count(DISTINCT h.entity_type) = 1
   AND count(DISTINCT h.entity_name) = 1
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.venue_or_surface) <= 1;

COMMENT ON VIEW mfq.verified_entity_match_history_1plus1 IS
'Exactly two independent, rights-cleared upstream owners and exactly two source records must agree on canonical event/entity, date, competition, participant, result and score. Research-only; never prediction-eligible by itself.';

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  min(o.sport) AS sport,
  min(o.competition) AS competition,
  min(o.event_name) AS event_name,
  min(o.subject) AS subject,
  min(o.fact_type) AS fact_type,
  min(o.fact_value::text)::jsonb AS fact_value,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(o.observed_at_utc) AS latest_observed_at_utc,
  min(o.canonical_event_key) AS canonical_event_key,
  min(o.canonical_fact_key) AS canonical_fact_key,
  array_agg(DISTINCT s.upstream_owner_id::text ORDER BY s.upstream_owner_id::text) AS corroborating_upstream_owner_ids
FROM mfq.research_observations o
JOIN mfq.research_sources s ON s.source_id = o.source_id
JOIN mfq.source_owner_registry own ON own.upstream_owner_id = s.upstream_owner_id
WHERE s.enabled IS TRUE
  AND s.rights_cleared IS TRUE
  AND s.rights_reviewed_at_utc IS NOT NULL
  AND NULLIF(btrim(s.rights_notes), '') IS NOT NULL
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(own.owner_key), '') IS NOT NULL
  AND NULLIF(btrim(own.verification_basis), '') IS NOT NULL
  AND NULLIF(btrim(s.base_url), '') IS NOT NULL
  AND o.source_url ~ '^https://[^/:?#]+'
  AND (
    lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  AND NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
GROUP BY o.canonical_event_key, o.canonical_fact_key
HAVING count(*) = 2
   AND count(DISTINCT o.source_id) = 2
   AND count(DISTINCT s.upstream_owner_id) = 2
   AND count(DISTINCT own.owner_key) = 2
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

COMMENT ON VIEW mfq.verified_research_facts IS
'Facts requiring exactly one primary plus one independent control source, with exact field agreement and documented source rights.';

-- Team-form rows come from the entity-level pair itself. Never infer a team's
-- home/away score orientation from event-level home_score/away_score facts.
CREATE OR REPLACE VIEW mfq.verified_score_history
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
  h.opponent_name,
  upper(h.result) AS result,
  h.score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) AS stats,
  CASE
    WHEN jsonb_typeof(h.lineup_context) = 'object' THEN h.lineup_context
    ELSE jsonb_build_object(
      'home_away', CASE WHEN lower(coalesce(h.venue_or_surface, '')) IN ('home','away')
                        THEN lower(h.venue_or_surface) ELSE NULL END,
      'lineups_verified', false
    )
  END AS lineup_context,
  h.independent_owner_count,
  h.corroborating_sources,
  h.latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key,
  h.corroborating_upstream_owner_ids
FROM mfq.verified_entity_match_history_1plus1 h
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.prediction_eligible IS FALSE;

COMMENT ON VIEW mfq.verified_score_history IS
'Football team-perspective score history only: exactly two independent entity-level records must agree on the same team, opponent, result and score. No event-level home/away score inference. Research-only.';

ALTER VIEW mfq.verified_entity_match_history_1plus1 SET (security_invoker = true);
ALTER VIEW mfq.verified_research_facts SET (security_invoker = true);
ALTER VIEW mfq.verified_score_history SET (security_invoker = true);
GRANT SELECT ON mfq.verified_entity_match_history_1plus1 TO anon, service_role;
GRANT SELECT ON mfq.verified_research_facts TO anon, service_role;
GRANT SELECT ON mfq.verified_score_history TO anon, service_role;

-- Replace the archive evidence gate with exactly two source records, source IDs
-- and independent upstream owners. No odds/settlement exception.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef('mfq.verify_archive_sources(jsonb,timestamptz,integer,text,text[])'::regprocedure);
  v_definition := replace(v_definition,
    'IF p_min_distinct_owners NOT IN (1, 3) THEN',
    'IF p_min_distinct_owners <> 2 THEN');
  v_definition := replace(v_definition,
    'minimum distinct upstream owner count must be 1 for odds quotes or 3 for verified facts',
    'every archived fact requires exactly two independent upstream owners');
  v_definition := replace(v_definition,
    'IF p_min_distinct_owners = 1 AND jsonb_array_length(p_sources) <> 1 THEN',
    'IF jsonb_array_length(p_sources) <> 2 THEN');
  v_definition := replace(v_definition,
    'odds snapshots require exactly one quote source',
    'every archived fact requires exactly two source records');
  v_definition := replace(v_definition,
    'IF jsonb_array_length(p_sources) < p_min_distinct_owners
       OR jsonb_array_length(p_sources) > 20 THEN',
    'IF jsonb_array_length(p_sources) <> 2 THEN');
  v_definition := replace(v_definition,
    'OR v_distinct_owners < p_min_distinct_owners THEN',
    'OR v_distinct_owners <> 2 THEN');
  IF position('p_min_distinct_owners <> 2' in v_definition) = 0
     OR position('jsonb_array_length(p_sources) <> 2' in v_definition) = 0
     OR position('v_distinct_owners <> 2' in v_definition) = 0 THEN
    RAISE EXCEPTION 'Could not safely rewrite exact 1+1 archive source gate';
  END IF;
  EXECUTE v_definition;
END
$migration$;

-- Keep prediction archival disabled until calibration is independently audited and approved.\n-- Replace the archive RPC's historical 1-source odds and 3-source fact calls.
-- Odds must persist the same 1+1 pair supplied by the caller.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);
  v_definition := replace(v_definition,
    'v_sources := jsonb_build_array(jsonb_build_object(
            ''source_id'', v_source_id,
            ''captured_at_utc'', p_payload->>''captured_at_utc'',
            ''url'', p_payload->>''source_url''
        ));',
    'v_sources := p_payload->''data_sources'';');
  -- For odds, select the source that supplied the bookmaker quote. For
  -- settlement, select a representative member of the verified pair.
  v_definition := replace(v_definition,
    'WHERE (item.source->>''source_id'')::uuid = v_source_id
        LIMIT 1;',
    'WHERE (p_action = ''settlement'' OR (item.source->>''source_id'')::uuid = v_source_id)
        ORDER BY CASE WHEN (item.source->>''source_id'')::uuid = v_source_id THEN 0 ELSE 1 END
        LIMIT 1;');
  v_definition := replace(v_definition,
    'v_source_owner_key := v_source->>''owner_key'';',
    'IF v_source IS NULL THEN
            RAISE EXCEPTION ''bookmaker source must be a member of the verified 1+1 pair'' USING ERRCODE = ''22023'';
        END IF;
        v_source_owner_key := v_source->>''owner_key'';');
  v_definition := replace(v_definition,
    'mfq.verify_archive_sources(
            v_sources,
            v_prediction_time,
            3,',
    'mfq.verify_archive_sources(
            v_sources,
            v_prediction_time,
            2,');
  v_definition := replace(v_definition,
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 1,',
    'mfq.verify_archive_sources(v_sources, v_prediction_time, 2,');
  v_definition := replace(v_definition,
    'mfq.verify_archive_sources(v_sources, v_settled, 3,',
    'mfq.verify_archive_sources(v_sources, v_settled, 2,');
  v_definition := replace(v_definition,
    'v_source := v_verified_sources->0;',
    'SELECT item.source INTO v_source
         FROM jsonb_array_elements(v_verified_sources) AS item(source)
        WHERE (item.source->>''source_id'')::uuid = v_source_id
        LIMIT 1;');
  v_definition := replace(v_definition,
    'source_id,source_owner_key,idempotency_key
        ) VALUES (',
    'source_id,source_owner_key,idempotency_key,data_sources
        ) VALUES (');
  v_definition := replace(v_definition,
    'v_source_id,v_source_owner_key,(p_payload->>''idempotency_key'')::uuid
        ) ON CONFLICT',
    'v_source_id,v_source_owner_key,(p_payload->>''idempotency_key'')::uuid,v_verified_sources
        ) ON CONFLICT');
  IF position('p_payload->''data_sources''' in v_definition) = 0
     OR position('v_prediction_time, 1,' in v_definition) > 0
     OR position('v_prediction_time, 3,' in v_definition) > 0
     OR position('v_settled, 3,' in v_definition) > 0
     OR position('data_sources' in v_definition) = 0 THEN
    RAISE EXCEPTION 'Could not safely rewrite archive RPC to exact 1+1';
  END IF;
  EXECUTE v_definition;
END
$migration$;

-- The protected reader must consume the explicit 1+1 entity view.
DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure);
  v_definition := replace(v_definition,
    'verified_entity_match_history_3source',
    'verified_entity_match_history_1plus1');
  IF position('verified_entity_match_history_1plus1' in v_definition) = 0
     OR position('verified_entity_match_history_3source' in v_definition) > 0 THEN
    RAISE EXCEPTION 'Could not safely switch protected research reader to exact 1+1 view';
  END IF;
  EXECUTE v_definition;
END
$migration$;

-- Retire the obsolete three-source object after all protected readers have moved.
DROP VIEW IF EXISTS mfq.verified_entity_match_history_3source;

COMMENT ON VIEW mfq.verified_entity_match_history_1plus1 IS
'Global evidence contract: exactly one primary and one independent control source. A third source is not required or counted.';

COMMIT;
