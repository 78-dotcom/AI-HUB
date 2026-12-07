-- Optimize point-in-time research reads for sport-specific pagination.
create index if not exists research_observations_upper_sport_time_idx
  on mfq.research_observations (upper(sport), observed_at_utc desc);
create index if not exists entity_match_history_upper_sport_event_capture_idx
  on mfq.entity_match_history (upper(sport), match_date desc, collected_at_utc desc);

create or replace function public.mfq_read_research_bundle(
  p_sport text,
  p_cutoff_utc timestamptz,
  p_limit integer default 250,
  p_offset integer default 0,
  p_fact_types text[] default null,
  p_entity_names text[] default null
)
returns jsonb
language plpgsql
stable
security invoker
set search_path = ''
as $function$
declare
  v_limit integer;
  v_offset integer;
  v_observations jsonb;
  v_history jsonb;
  v_observations_total bigint;
  v_history_total bigint;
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
    and pg_catalog.upper(o.sport) = pg_catalog.upper(p_sport)
    and (p_fact_types is null or o.fact_type = any(p_fact_types));

  with page as (
    select o.*
    from mfq.research_observations o
    where o.observed_at_utc < p_cutoff_utc
      and pg_catalog.upper(o.sport) = pg_catalog.upper(p_sport)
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
           s.upstream_owner_id, own.owner_key, own.owner_name,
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
    and pg_catalog.upper(h.sport) = pg_catalog.upper(p_sport)
    and (p_entity_names is null or h.entity_name = any(p_entity_names));

  with page as (
    select h.*
    from mfq.entity_match_history h
    where h.collected_at_utc < p_cutoff_utc
      and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(h.sport) = pg_catalog.upper(p_sport)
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
           s.upstream_owner_id, own.owner_key, own.owner_name,
           (p.canonical_event_key is not null and p.canonical_entity_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from page p
    left join mfq.research_sources s on s.source_id = p.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
  ) q;

  return pg_catalog.jsonb_build_object(
    'sport_filter', pg_catalog.upper(p_sport),
    'cutoff_utc', p_cutoff_utc,
    'limit', v_limit,
    'offset', v_offset,
    'prediction_eligible', false,
    'research_observations', pg_catalog.jsonb_build_object('total', v_observations_total, 'rows', v_observations),
    'entity_match_history', pg_catalog.jsonb_build_object('total', v_history_total, 'rows', v_history)
  );
end;
$function$;
