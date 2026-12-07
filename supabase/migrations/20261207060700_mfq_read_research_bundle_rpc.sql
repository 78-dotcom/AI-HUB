-- Protected read-only research RPC.
-- The mfq schema remains unexposed. The public RPC is SECURITY INVOKER.
-- An unexposed-schema SECURITY DEFINER predicate checks the existing Render
-- archive credential from a request header; RLS then gates the four read tables.
-- Raw evidence is always prediction-ineligible.

create or replace function mfq.mfq_archive_request_authorized()
returns boolean
language sql
stable
security definer
set search_path = ''
as $function$
  select exists (
    select 1
    from mfq.archive_ingest_keys k
    where k.key_name = 'render-mfq'
      and k.enabled = true
      and k.secret_sha256 = pg_catalog.encode(
        extensions.digest(
          pg_catalog.convert_to(
            coalesce(
              nullif(current_setting('request.headers', true), '')::jsonb ->> 'x-mfq-archive-key',
              ''
            ),
            'UTF8'
          ),
          'sha256'
        ),
        'hex'
      )
  );
$function$;

revoke all on function mfq.mfq_archive_request_authorized() from public, authenticated, service_role;
grant execute on function mfq.mfq_archive_request_authorized() to anon;

grant usage on schema mfq to anon;
grant select on table mfq.research_observations, mfq.entity_match_history,
  mfq.research_sources, mfq.source_owner_registry to anon;

drop policy if exists mfq_research_rpc_anon_select on mfq.research_observations;
create policy mfq_research_rpc_anon_select on mfq.research_observations
  for select to anon using ((select mfq.mfq_archive_request_authorized()));
drop policy if exists mfq_research_rpc_anon_select on mfq.entity_match_history;
create policy mfq_research_rpc_anon_select on mfq.entity_match_history
  for select to anon using ((select mfq.mfq_archive_request_authorized()));
drop policy if exists mfq_research_rpc_anon_select on mfq.research_sources;
create policy mfq_research_rpc_anon_select on mfq.research_sources
  for select to anon using ((select mfq.mfq_archive_request_authorized()));
drop policy if exists mfq_research_rpc_anon_select on mfq.source_owner_registry;
create policy mfq_research_rpc_anon_select on mfq.source_owner_registry
  for select to anon using ((select mfq.mfq_archive_request_authorized()));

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
  where o.observed_at_utc <= p_cutoff_utc
    and pg_catalog.upper(o.sport) = pg_catalog.upper(p_sport)
    and (p_fact_types is null or o.fact_type = any(p_fact_types));

  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.observed_at_utc desc, q.observation_id), '[]'::jsonb)
  into v_observations
  from (
    select o.observation_id, o.sport, o.competition, o.event_name, o.subject,
           o.fact_type, o.fact_value, o.confidence, o.source_id, o.source_url,
           o.observed_at_utc, o.valid_for_utc, o.notes,
           o.canonical_event_key, o.canonical_fact_key,
           s.source_name, s.source_type, s.reliability_tier,
           s.upstream_owner_id, own.owner_key, own.owner_name,
           (o.canonical_event_key is not null and o.canonical_fact_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from mfq.research_observations o
    left join mfq.research_sources s on s.source_id = o.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
    where o.observed_at_utc <= p_cutoff_utc
      and pg_catalog.upper(o.sport) = pg_catalog.upper(p_sport)
      and (p_fact_types is null or o.fact_type = any(p_fact_types))
    order by o.observed_at_utc desc, o.observation_id
    limit v_limit offset v_offset
  ) q;

  select count(*) into v_history_total
  from mfq.entity_match_history h
  where h.collected_at_utc <= p_cutoff_utc
    and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
    and pg_catalog.upper(h.sport) = pg_catalog.upper(p_sport)
    and (p_entity_names is null or h.entity_name = any(p_entity_names));

  select coalesce(pg_catalog.jsonb_agg(pg_catalog.to_jsonb(q) order by q.collected_at_utc desc, q.history_id), '[]'::jsonb)
  into v_history
  from (
    select h.history_id, h.sport, h.competition, h.season, h.match_id,
           h.match_date, h.entity_type, h.entity_name, h.opponent_name,
           h.opponent_strength, h.venue_or_surface, h.result, h.score,
           h.stats, h.lineup_context, h.source_id, h.source_url,
           h.collected_at_utc, h.quality_status, h.notes,
           h.canonical_event_key, h.canonical_entity_key,
           s.source_name, s.source_type, s.reliability_tier,
           s.upstream_owner_id, own.owner_key, own.owner_name,
           (h.canonical_event_key is not null and h.canonical_entity_key is not null) as canonical_identity_complete,
           false as prediction_eligible
    from mfq.entity_match_history h
    left join mfq.research_sources s on s.source_id = h.source_id
    left join mfq.source_owner_registry own on own.upstream_owner_id = s.upstream_owner_id
    where h.collected_at_utc <= p_cutoff_utc
      and h.match_date < (p_cutoff_utc at time zone 'UTC')::date
      and pg_catalog.upper(h.sport) = pg_catalog.upper(p_sport)
      and (p_entity_names is null or h.entity_name = any(p_entity_names))
    order by h.collected_at_utc desc, h.history_id
    limit v_limit offset v_offset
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

revoke all on function public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) from public, anon, authenticated, service_role;
grant execute on function public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) to anon;


create index if not exists entity_match_history_sport_date_capture_idx
  on mfq.entity_match_history (sport, match_date desc, collected_at_utc desc);
