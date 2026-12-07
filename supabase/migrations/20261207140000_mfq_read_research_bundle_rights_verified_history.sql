-- Restrict research RPC to enabled, rights-cleared sources and return verified 1+1 histories.
CREATE OR REPLACE VIEW mfq.verified_research_facts AS
 SELECT md5(concat_ws('|'::text, o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
    min(o.sport) AS sport,
    min(o.competition) AS competition,
    min(o.event_name) AS event_name,
    min(o.subject) AS subject,
    min(o.fact_type) AS fact_type,
    min(o.fact_value::text)::jsonb AS fact_value,
    count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
    array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
    array_agg(DISTINCT own.owner_key ORDER BY own.owner_key) AS corroborating_owner_keys,
    max(o.observed_at_utc) AS latest_observed_at_utc,
    min(o.canonical_event_key) AS canonical_event_key,
    min(o.canonical_fact_key) AS canonical_fact_key
   FROM mfq.research_observations o
     JOIN mfq.research_sources s ON s.source_id = o.source_id
     JOIN mfq.source_owner_registry own ON own.upstream_owner_id = s.upstream_owner_id
  WHERE s.enabled IS TRUE AND s.rights_cleared IS TRUE AND s.upstream_owner_id IS NOT NULL
    AND NULLIF(btrim(own.owner_key), ''::text) IS NOT NULL
    AND NULLIF(btrim(own.verification_basis), ''::text) IS NOT NULL
    AND NULLIF(btrim(o.canonical_event_key), ''::text) IS NOT NULL
    AND NULLIF(btrim(o.canonical_fact_key), ''::text) IS NOT NULL
  GROUP BY o.canonical_event_key, o.canonical_fact_key
 HAVING count(DISTINCT s.upstream_owner_id) >= 2 AND count(DISTINCT o.fact_value) = 1 AND count(DISTINCT o.sport) = 1 AND count(DISTINCT o.competition) = 1 AND count(DISTINCT o.event_name) = 1 AND count(DISTINCT o.subject) = 1 AND count(DISTINCT o.fact_type) = 1;;

CREATE OR REPLACE VIEW mfq.verified_entity_match_history AS
 SELECT min(h.sport) AS sport,
    min(h.competition) AS competition,
    min(h.season) AS season,
    min(h.match_id) AS match_id,
    min(h.match_date) AS match_date,
    min(h.entity_type) AS entity_type,
    min(h.entity_name) AS entity_name,
    min(h.opponent_name) AS opponent_name,
    min(h.result) AS result,
    min(h.score) AS score,
    min(h.stats::text)::jsonb AS stats,
    min(h.lineup_context::text)::jsonb AS lineup_context,
    count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
    array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
    array_agg(DISTINCT own.owner_key ORDER BY own.owner_key) AS corroborating_owner_keys,
    max(h.collected_at_utc) AS latest_collected_at_utc,
    min(h.canonical_event_key) AS canonical_event_key,
    min(h.canonical_entity_key) AS canonical_entity_key
   FROM mfq.entity_match_history h
     JOIN mfq.research_sources s ON s.source_id = h.source_id
     JOIN mfq.source_owner_registry own ON own.upstream_owner_id = s.upstream_owner_id
  WHERE s.enabled IS TRUE AND s.rights_cleared IS TRUE AND s.upstream_owner_id IS NOT NULL
    AND NULLIF(btrim(own.owner_key), ''::text) IS NOT NULL
    AND NULLIF(btrim(own.verification_basis), ''::text) IS NOT NULL
    AND NULLIF(btrim(h.canonical_event_key), ''::text) IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), ''::text) IS NOT NULL
  GROUP BY h.canonical_event_key, h.canonical_entity_key
 HAVING count(DISTINCT s.upstream_owner_id) >= 2 AND count(DISTINCT h.sport) = 1 AND count(DISTINCT h.competition) = 1 AND count(DISTINCT h.season) = 1 AND count(DISTINCT h.match_date) = 1 AND count(DISTINCT h.entity_type) = 1 AND count(DISTINCT h.entity_name) = 1 AND count(DISTINCT h.opponent_name) = 1 AND count(DISTINCT h.result) = 1 AND count(DISTINCT h.score) = 1 AND count(DISTINCT h.stats) = 1 AND count(DISTINCT h.lineup_context) = 1;;

CREATE OR REPLACE VIEW mfq.verified_score_history AS
 SELECT h.sport,
    h.competition,
    h.season,
    h.match_id,
    h.match_date,
    h.entity_type,
    h.entity_name,
    h.opponent_name,
        CASE
            WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN
            CASE
                WHEN ((f.fact_value ->> 'home_score'::text)::integer) > ((f.fact_value ->> 'away_score'::text)::integer) THEN 'W'::text
                WHEN ((f.fact_value ->> 'home_score'::text)::integer) = ((f.fact_value ->> 'away_score'::text)::integer) THEN 'D'::text
                ELSE 'L'::text
            END
            ELSE
            CASE
                WHEN ((f.fact_value ->> 'away_score'::text)::integer) > ((f.fact_value ->> 'home_score'::text)::integer) THEN 'W'::text
                WHEN ((f.fact_value ->> 'away_score'::text)::integer) = ((f.fact_value ->> 'home_score'::text)::integer) THEN 'D'::text
                ELSE 'L'::text
            END
        END AS result,
        CASE
            WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN ((f.fact_value ->> 'home_score'::text) || '-'::text) || (f.fact_value ->> 'away_score'::text)
            ELSE ((f.fact_value ->> 'away_score'::text) || '-'::text) || (f.fact_value ->> 'home_score'::text)
        END AS score,
    jsonb_build_object('data_scope', 'verified_final_score_only', 'xg_available', false, 'shots_available', false, 'player_metrics_available', false) AS stats,
    jsonb_build_object('home_away',
        CASE
            WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN 'home'::text
            ELSE 'away'::text
        END, 'lineups_verified', false) AS lineup_context,
    f.independent_owner_count,
    f.corroborating_sources,
    f.corroborating_owner_keys,
    f.latest_observed_at_utc AS latest_collected_at_utc,
    h.canonical_event_key,
    h.canonical_entity_key
   FROM mfq.entity_match_history h
     JOIN mfq.research_sources source ON source.source_id = h.source_id
       AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'::text
       AND source.enabled IS TRUE AND source.rights_cleared IS TRUE
     JOIN mfq.source_owner_registry source_owner ON source_owner.upstream_owner_id = source.upstream_owner_id
       AND NULLIF(btrim(source_owner.owner_key), ''::text) IS NOT NULL
       AND NULLIF(btrim(source_owner.verification_basis), ''::text) IS NOT NULL
     JOIN mfq.verified_research_facts f ON f.canonical_event_key = h.canonical_event_key AND f.sport = 'FOOTBALL'::text AND f.competition = h.competition AND f.fact_type = 'final_score_after_90'::text AND f.independent_owner_count >= 2
     CROSS JOIN LATERAL ( SELECT "substring"(h.canonical_event_key, '^mfq:v1:event:(.*)$'::text)::jsonb AS parts) event_parts
  WHERE h.sport = 'FOOTBALL'::text AND h.entity_type = 'team'::text AND h.canonical_event_key IS NOT NULL AND h.canonical_entity_key IS NOT NULL AND (mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 4) OR mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 4) AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 3));;

ALTER VIEW mfq.verified_research_facts SET (security_invoker = true);
ALTER VIEW mfq.verified_entity_match_history SET (security_invoker = true);
ALTER VIEW mfq.verified_score_history SET (security_invoker = true);

REVOKE ALL ON TABLE mfq.verified_research_facts, mfq.verified_entity_match_history, mfq.verified_score_history FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts, mfq.verified_entity_match_history, mfq.verified_score_history TO service_role;

CREATE OR REPLACE FUNCTION public.mfq_read_research_bundle(p_sport text, p_cutoff_utc timestamp with time zone, p_limit integer DEFAULT 250, p_offset integer DEFAULT 0, p_fact_types text[] DEFAULT NULL::text[], p_entity_names text[] DEFAULT NULL::text[])
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE
 SET search_path TO ''
AS $function$
declare
  v_limit integer;
  v_offset integer;
  v_observations jsonb;
  v_history jsonb;
  v_verified_score_history jsonb;
  v_verified_entity_history jsonb;
  v_observations_total bigint;
  v_history_total bigint;
  v_verified_score_history_total bigint;
  v_verified_entity_history_total bigint;
begin
  if not mfq.mfq_archive_request_authorized() then
    raise insufficient_privilege using message = 'Valid MFQ archive credential is required';
  end if;
  if p_cutoff_utc is null or p_cutoff_utc > pg_catalog.statement_timestamp() then
    raise invalid_parameter_value using message = 'A non-future p_cutoff_utc is required';
  end if;
  if p_sport is null or length(pg_catalog.btrim(p_sport)) = 0 then
    raise invalid_parameter_value using message = 'p_sport is required';
  end if;

  v_limit := least(greatest(coalesce(p_limit, 250), 1), 500);
  v_offset := least(greatest(coalesce(p_offset, 0), 0), 10000);

  select count(*) into v_observations_total
  from mfq.research_observations o
  join mfq.research_sources rs on rs.source_id = o.source_id
    and rs.enabled is true and rs.rights_cleared is true
  where o.observed_at_utc < p_cutoff_utc
    and pg_catalog.upper(o.sport) = any(mfq.mfq_sport_labels(p_sport))
    and (p_fact_types is null or o.fact_type = any(p_fact_types));

  with page as (
    select o.*
    from mfq.research_observations o
    where o.observed_at_utc < p_cutoff_utc
      and pg_catalog.upper(o.sport) = any(mfq.mfq_sport_labels(p_sport))
      and (p_fact_types is null or o.fact_type = any(p_fact_types))
    order by o.observed_at_utc desc, o.observation_id
    limit v_limit offset v_offset
  )
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.observed_at_utc desc, q.observation_id), '[]'::jsonb)
  into v_observations
  from (
    select p.observation_id, p.sport, p.competition, p.event_name, p.subject,
           p.fact_type, p.fact_value, p.confidence, p.source_id, p.source_url,
           p.observed_at_utc, p.valid_for_utc, p.notes,
           p.canonical_event_key, p.canonical_fact_key,
           s.source_name, s.source_type, s.reliability_tier,
           s.enabled as source_enabled, s.rights_cleared as source_rights_cleared,
           s.sport_scope, s.base_url,
           s.upstream_owner_id, own.owner_key, own.owner_name, own.verification_basis, own.notes as owner_notes,
           (p.canonical_event_key is not null and p.canonical_fact_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from page p
    left join mfq.research_sources s on s.source_id = p.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
  ) q;

  select count(*) into v_history_total
  from mfq.entity_match_history h
  join mfq.research_sources rs on rs.source_id = h.source_id
    and rs.enabled is true and rs.rights_cleared is true
  where h.collected_at_utc < p_cutoff_utc
    and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
    and pg_catalog.upper(h.sport) = any(mfq.mfq_sport_labels(p_sport))
    and (p_entity_names is null or h.entity_name = any(p_entity_names));

  with page as (
    select h.*
    from mfq.entity_match_history h
    where h.collected_at_utc < p_cutoff_utc
      and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(h.sport) = any(mfq.mfq_sport_labels(p_sport))
      and (p_entity_names is null or h.entity_name = any(p_entity_names))
    order by h.match_date desc, h.collected_at_utc desc, h.history_id
    limit v_limit offset v_offset
  )
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.match_date desc, q.collected_at_utc desc, q.history_id), '[]'::jsonb)
  into v_history
  from (
    select p.history_id, p.sport, p.competition, p.season, p.match_id,
           p.match_date, p.entity_type, p.entity_name, p.opponent_name,
           p.opponent_strength, p.venue_or_surface, p.result, p.score,
           p.stats, p.lineup_context, p.source_id, p.source_url,
           p.collected_at_utc, p.quality_status, p.notes,
           p.canonical_event_key, p.canonical_entity_key,
           s.source_name, s.source_type, s.reliability_tier,
           s.enabled as source_enabled, s.rights_cleared as source_rights_cleared,
           s.sport_scope, s.base_url,
           s.upstream_owner_id, own.owner_key, own.owner_name, own.verification_basis, own.notes as owner_notes,
           (p.canonical_event_key is not null and p.canonical_entity_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from page p
    left join mfq.research_sources s on s.source_id = p.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
  ) q;

  select count(*) into v_verified_score_history_total
  from mfq.verified_score_history v
  where v.latest_collected_at_utc < p_cutoff_utc
    and v.match_date < (p_cutoff_utc at time zone 'UTC')::date
    and pg_catalog.upper(v.sport) = any(mfq.mfq_sport_labels(p_sport))
    and (p_entity_names is null or v.entity_name = any(p_entity_names));

  with page as (
    select v.*
    from mfq.verified_score_history v
    where v.latest_collected_at_utc < p_cutoff_utc
      and v.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(v.sport) = any(mfq.mfq_sport_labels(p_sport))
      and (p_entity_names is null or v.entity_name = any(p_entity_names))
    order by v.match_date desc, v.latest_collected_at_utc desc, v.canonical_event_key, v.canonical_entity_key
    limit v_limit offset v_offset
  )
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.match_date desc, q.latest_collected_at_utc desc, q.canonical_event_key, q.canonical_entity_key), '[]'::jsonb)
  into v_verified_score_history
  from (select p.*, false as prediction_eligible from page p) q;

  select count(*) into v_verified_entity_history_total
  from mfq.verified_entity_match_history v
  where v.latest_collected_at_utc < p_cutoff_utc
    and v.match_date < (p_cutoff_utc at time zone 'UTC')::date
    and pg_catalog.upper(v.sport) = any(mfq.mfq_sport_labels(p_sport))
    and (p_entity_names is null or v.entity_name = any(p_entity_names));

  with page as (
    select v.*
    from mfq.verified_entity_match_history v
    where v.latest_collected_at_utc < p_cutoff_utc
      and v.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(v.sport) = any(mfq.mfq_sport_labels(p_sport))
      and (p_entity_names is null or v.entity_name = any(p_entity_names))
    order by v.match_date desc, v.latest_collected_at_utc desc, v.canonical_event_key, v.canonical_entity_key
    limit v_limit offset v_offset
  )
  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.match_date desc, q.latest_collected_at_utc desc, q.canonical_event_key, q.canonical_entity_key), '[]'::jsonb)
  into v_verified_entity_history
  from (select p.*, false as prediction_eligible from page p) q;

  return pg_catalog.jsonb_build_object(
    'sport_filter', pg_catalog.upper(p_sport),
    'cutoff_utc', p_cutoff_utc,
    'limit', v_limit,
    'offset', v_offset,
    'prediction_eligible', false,
    'research_observations', pg_catalog.jsonb_build_object('total', v_observations_total, 'rows', v_observations),
    'entity_match_history', pg_catalog.jsonb_build_object('total', v_history_total, 'rows', v_history),
    'verified_score_history', pg_catalog.jsonb_build_object('total', v_verified_score_history_total, 'rows', v_verified_score_history),
    'verified_entity_match_history', pg_catalog.jsonb_build_object('total', v_verified_entity_history_total, 'rows', v_verified_entity_history)
  );
end;
$function$
;
REVOKE ALL ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) TO service_role;
