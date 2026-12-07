-- Provider-specific match IDs are not canonical event identity. The shared
-- canonical_event_key is the join key; retain both source match IDs for audit.

BEGIN;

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
  false AS prediction_eligible,
  array_agg(DISTINCT h.source_id::text ORDER BY h.source_id::text) AS corroborating_source_ids,
  array_agg(DISTINCT h.match_id::text ORDER BY h.match_id::text) AS corroborating_source_match_ids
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
   AND count(h.season) IN (0,2)
   AND count(DISTINCT h.match_date) = 1
   AND count(DISTINCT h.competition) = 1
   AND count(DISTINCT h.entity_type) = 1
   AND count(DISTINCT h.entity_name) = 1
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.venue_or_surface) <= 1
   AND count(h.venue_or_surface) IN (0,2)
   AND (upper(h.sport) <> 'TENNIS' OR count(h.venue_or_surface) = 2)
   AND count(DISTINCT h.stats::text) <= 1
   AND count(h.stats) IN (0,2)
   AND count(DISTINCT h.lineup_context::text) <= 1
   AND count(h.lineup_context) IN (0,2);

COMMENT ON VIEW mfq.verified_entity_match_history_1plus1 IS
'Exactly two independent rights-cleared owners and source records must agree on canonical event/entity keys and factual fields. match_id is provider-specific; canonical_event_key is the shared event identity. Both source match IDs are exposed for audit.';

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
  h.corroborating_upstream_owner_ids,
  h.corroborating_source_ids,
  h.corroborating_owner_keys,
  h.corroborating_source_match_ids
FROM mfq.verified_entity_match_history_1plus1 h
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.prediction_eligible IS FALSE
  AND h.score ~ '^[0-9]+-[0-9]+$'
  AND upper(h.result) = CASE
    WHEN split_part(h.score, '-', 1)::integer > split_part(h.score, '-', 2)::integer THEN 'W'
    WHEN split_part(h.score, '-', 1)::integer = split_part(h.score, '-', 2)::integer THEN 'D'
    ELSE 'L'
  END;

COMMENT ON VIEW mfq.verified_score_history IS
'Football team-perspective score history only. Exact source IDs, owner IDs, owner keys and provider-specific match IDs are exposed; canonical_event_key is the shared match identity.';

COMMIT;
