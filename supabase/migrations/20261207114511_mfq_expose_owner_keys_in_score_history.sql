-- Keep owner-registry provenance available through the team-score projection.

BEGIN;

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
  h.corroborating_owner_keys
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
'Football team-perspective score history only. Exact source IDs, upstream-owner IDs and owner-registry keys are exposed for independent reader validation.';

COMMIT;
