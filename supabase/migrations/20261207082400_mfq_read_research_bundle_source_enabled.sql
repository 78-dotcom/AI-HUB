-- Expose source enablement and the already-verified football score history
-- to the protected point-in-time research RPC. No prediction eligibility is granted.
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
  v_score_history jsonb;
  v_observations_total bigint;
  v_history_total bigint;
  v_score_history_total bigint;
begin
  if not mfq.mfq_archive_request_authorized() then
    raise insufficient_privilege using message = 'Valid MFQ archive credential is required';
  end if;
  if p_cutoff_utc is null or p_cutoff_utc > pg_catalog.clock_timestamp() then
    raise invalid_parameter_value using message = 'A non-future p_cutoff_utc is required';
  end if;
  if p_sport is null or length(pg_catalog.btrim(p_sport)) = 0 then
    raise invalid_parameter_value using message = 'p_sport is required';
  end if;

  v_limit := least(greatest(coalesce(p_limit, 250), 1), 500);
  v_offset := least(greatest(coalesce(p_offset, 0), 0), 10000);

  select count(*) into v_observations_total
  from mfq.research_observations o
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
           s.source_name, s.source_type, s.reliability_tier, s.enabled as source_enabled,
           s.rights_cleared as source_rights_cleared, s.base_url, s.rights_reviewed_at_utc, s.rights_notes,
           s.upstream_owner_id, own.owner_key, own.owner_name, own.verification_basis, own.notes as owner_notes,
           (p.canonical_event_key is not null and p.canonical_fact_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from page p
    left join mfq.research_sources s on s.source_id = p.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
  ) q;

  select count(*) into v_history_total
  from mfq.entity_match_history h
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
           s.source_name, s.source_type, s.reliability_tier, s.enabled as source_enabled,
           s.rights_cleared as source_rights_cleared, s.base_url, s.rights_reviewed_at_utc, s.rights_notes,
           s.upstream_owner_id, own.owner_key, own.owner_name, own.verification_basis, own.notes as owner_notes,
           (p.canonical_event_key is not null and p.canonical_entity_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from page p
    left join mfq.research_sources s on s.source_id = p.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
  ) q;

  select count(*) into v_score_history_total
  from mfq.verified_score_history h
  where h.latest_collected_at_utc < p_cutoff_utc
    and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
    and pg_catalog.upper(h.sport) = any(mfq.mfq_sport_labels(p_sport))
    and (
      p_entity_names is null
      or mfq.normalize_football_team(h.entity_name) in (
        select mfq.normalize_football_team(name)
        from pg_catalog.unnest(p_entity_names) as names(name)
      )
    );

  with page as (
    select h.*
    from mfq.verified_score_history h
    where h.latest_collected_at_utc < p_cutoff_utc
      and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(h.sport) = any(mfq.mfq_sport_labels(p_sport))
      and (
        p_entity_names is null
        or mfq.normalize_football_team(h.entity_name) in (
          select mfq.normalize_football_team(name)
          from pg_catalog.unnest(p_entity_names) as names(name)
        )
      )
    order by h.match_date desc, h.latest_collected_at_utc desc,
             h.canonical_event_key, h.canonical_entity_key
    limit v_limit offset v_offset
  )
  select coalesce(
    pg_catalog.jsonb_agg(
      pg_catalog.to_jsonb(q) || pg_catalog.jsonb_build_object('prediction_eligible', false)
      order by q.match_date desc, q.latest_collected_at_utc desc,
               q.canonical_event_key, q.canonical_entity_key
    ),
    '[]'::jsonb
  )
  into v_score_history
  from page q;

  return pg_catalog.jsonb_build_object(
    'sport_filter', pg_catalog.upper(p_sport),
    'cutoff_utc', p_cutoff_utc,
    'limit', v_limit,
    'offset', v_offset,
    'prediction_eligible', false,
    'research_observations', pg_catalog.jsonb_build_object('total', v_observations_total, 'rows', v_observations),
    'entity_match_history', pg_catalog.jsonb_build_object('total', v_history_total, 'rows', v_history),
    'verified_score_history', pg_catalog.jsonb_build_object('total', v_score_history_total, 'rows', v_score_history)
  );
end;
$function$

