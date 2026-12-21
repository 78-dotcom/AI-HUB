CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  min(h.sport) AS sport, min(h.competition) AS competition,
  min(h.season) AS season, min(h.match_id) AS match_id,
  min(h.match_date) AS match_date, min(h.entity_type) AS entity_type,
  min(h.entity_name) AS entity_name, min(h.opponent_name) AS opponent_name,
  min(h.result) AS result, min(h.score) AS score,
  min(h.stats::text)::jsonb AS stats, min(h.lineup_context::text)::jsonb AS lineup_context,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(h.collected_at_utc) AS latest_collected_at_utc,
  min(h.canonical_event_key) AS canonical_event_key,
  min(h.canonical_entity_key) AS canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.research_sources s ON s.source_id = h.source_id
WHERE s.enabled IS TRUE AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
GROUP BY h.canonical_event_key, h.canonical_entity_key
HAVING count(DISTINCT s.upstream_owner_id) >= 3
   AND count(DISTINCT h.sport) = 1
   AND count(DISTINCT h.competition) = 1
   AND count(DISTINCT h.season) = 1
   AND count(DISTINCT h.match_date) = 1
   AND count(DISTINCT h.entity_type) = 1
   AND count(DISTINCT h.entity_name) = 1
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.stats) = 1
   AND count(DISTINCT h.lineup_context) = 1;