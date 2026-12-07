CREATE OR REPLACE FUNCTION mfq.normalize_football_team(p_name text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path TO ''
AS $function$
  with normalized as (
    select btrim(regexp_replace(
      lower(translate(coalesce(p_name, ''), 'ÄÖÜäöüß', 'aouaous')),
      '[^a-z0-9]+', ' ', 'g'
    )) as value
  )
  select case value
    when '1 fc heidenheim 1846' then 'heidenheim'
    when 'heidenheim' then 'heidenheim'
    when 'vfl wolfsburg' then 'wolfsburg'
    when 'wolfsburg' then 'wolfsburg'
    when '1 fc union berlin' then 'union berlin'
    when 'fc union berlin' then 'union berlin'
    when 'union berlin' then 'union berlin'
    when 'fc st pauli 1910' then 'st pauli'
    when 'fc st pauli' then 'st pauli'
    when 'st pauli' then 'st pauli'
    when 'sc freiburg' then 'freiburg'
    when 'freiburg' then 'freiburg'
    when '1 fsv mainz 05' then 'mainz'
    when 'mainz 05' then 'mainz'
    when 'mainz' then 'mainz'
    when 'sv werder bremen' then 'werder bremen'
    when 'werder bremen' then 'werder bremen'
    when '1 fc koln' then 'koln'
    when 'fc koln' then 'koln'
    when 'koln' then 'koln'
    when 'bayer 04 leverkusen' then 'bayer leverkusen'
    when 'bayer leverkusen' then 'bayer leverkusen'
    when 'borussia m gladbach' then 'borussia monchengladbach'
    when 'borussia monchengladbach' then 'borussia monchengladbach'
    when 'fc bayern munchen' then 'bayern munchen'
    when 'bayern munchen' then 'bayern munchen'
    when 'bayern munich' then 'bayern munchen'
    when 'fc augsburg' then 'augsburg'
    when 'augsburg' then 'augsburg'
    when 'tsg 1899 hoffenheim' then 'tsg hoffenheim'
    when 'tsg hoffenheim' then 'tsg hoffenheim'
    when 'dortmund' then 'borussia dortmund'
    when 'borussia dortmund' then 'borussia dortmund'
    when 'frankfurt' then 'eintracht frankfurt'
    when 'eintracht frankfurt' then 'eintracht frankfurt'
    when 'hamburg' then 'hamburger sv'
    when 'hsv' then 'hamburger sv'
    when 'hamburger sv' then 'hamburger sv'
    when 'leipzig' then 'rb leipzig'
    when 'rb leipzig' then 'rb leipzig'
    when 'stuttgart' then 'vfb stuttgart'
    when 'vfb stuttgart' then 'vfb stuttgart'
    else value
  end
  from normalized;
$function$;

-- Rebuild verified facts under the current three-independent-owner and
-- rights-cleared policy. Two-source rows remain unverified and are excluded.
CREATE OR REPLACE VIEW mfq.verified_research_facts AS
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
  array_agg(DISTINCT own.owner_key ORDER BY own.owner_key)
    AS corroborating_owner_keys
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
HAVING count(DISTINCT s.upstream_owner_id) >= 3
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

-- The score view is a projection of facts confirmed by three independent
-- rights-cleared upstream owners. The OpenFootball entity row must itself be
-- one of those owners and its team-oriented score must match the fact value.
CREATE OR REPLACE VIEW mfq.verified_score_history AS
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
  jsonb_build_object(
    'home_away',
    CASE
      WHEN lower(coalesce(h.venue_or_surface, '')) IN ('home', 'away')
        THEN lower(h.venue_or_surface)
      ELSE NULL
    END,
    'lineups_verified', false
  ) AS lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc AS latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key,
  f.corroborating_owner_keys
FROM mfq.entity_match_history h
JOIN mfq.research_sources source
  ON source.source_id = h.source_id
 AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 AND source.enabled IS TRUE
 AND source.rights_cleared IS TRUE
 AND source.rights_reviewed_at_utc IS NOT NULL
 AND NULLIF(btrim(source.rights_notes), '') IS NOT NULL
 AND NULLIF(btrim(source.base_url), '') IS NOT NULL
JOIN mfq.source_owner_registry source_owner
  ON source_owner.upstream_owner_id = source.upstream_owner_id
 AND NULLIF(btrim(source_owner.owner_key), '') IS NOT NULL
 AND NULLIF(btrim(source_owner.verification_basis), '') IS NOT NULL
JOIN mfq.verified_research_facts f
  ON f.canonical_event_key = h.canonical_event_key
 AND f.sport = 'FOOTBALL'
 AND f.competition = h.competition
 AND f.fact_type = 'final_score_after_90'
 AND f.independent_owner_count >= 3
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.canonical_event_key IS NOT NULL
  AND h.canonical_entity_key IS NOT NULL
  AND source_owner.owner_key = ANY(f.corroborating_owner_keys)
  AND h.source_url ~ '^https://[^/:?#]+'
  AND (
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR (
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  AND h.score ~ '^[0-9]+-[0-9]+$'
  AND (
    h.score = (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
    OR h.score = (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
  )
  AND upper(h.result) = CASE
    WHEN split_part(h.score, '-', 1)::integer > split_part(h.score, '-', 2)::integer THEN 'W'
    WHEN split_part(h.score, '-', 1)::integer = split_part(h.score, '-', 2)::integer THEN 'D'
    ELSE 'L'
  END;

COMMENT ON VIEW mfq.verified_research_facts IS
'Facts requiring three independent rights-cleared upstream owners with exact field agreement.';

COMMENT ON VIEW mfq.verified_score_history IS
'Football score history requiring three independent rights-cleared upstream owners; entity source must be part of the corroborating owner set and its score must match. Not prediction-eligible until the feature pipeline validates its point-in-time window.';

ALTER VIEW mfq.verified_research_facts SET (security_invoker = true);
ALTER VIEW mfq.verified_score_history SET (security_invoker = true);

GRANT SELECT ON mfq.verified_research_facts TO anon;
GRANT SELECT ON mfq.verified_score_history TO anon;
GRANT EXECUTE ON FUNCTION mfq.normalize_football_team(text) TO anon;
