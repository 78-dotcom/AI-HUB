create or replace view mfq.verified_score_history
with (security_invoker = true)
as
select
  h.sport,
  h.competition,
  h.season,
  h.match_id,
  h.match_date,
  h.entity_type,
  h.entity_name,
  h.opponent_name,
  case
    when mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts->>3)
      then case
        when (f.fact_value->>'home_score')::integer > (f.fact_value->>'away_score')::integer then 'W'
        when (f.fact_value->>'home_score')::integer = (f.fact_value->>'away_score')::integer then 'D'
        else 'L'
      end
    else case
      when (f.fact_value->>'away_score')::integer > (f.fact_value->>'home_score')::integer then 'W'
      when (f.fact_value->>'away_score')::integer = (f.fact_value->>'home_score')::integer then 'D'
      else 'L'
    end
  end as result,
  case
    when mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts->>3)
      then (f.fact_value->>'home_score') || '-' || (f.fact_value->>'away_score')
    else (f.fact_value->>'away_score') || '-' || (f.fact_value->>'home_score')
  end as score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) as stats,
  jsonb_build_object(
    'home_away', case
      when mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts->>3)
        then 'home' else 'away' end,
    'lineups_verified', false
  ) as lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc as latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key
from mfq.entity_match_history h
join mfq.research_sources source
  on source.source_id = h.source_id
 and source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 and source.enabled is true
join mfq.verified_research_facts f
  on f.canonical_event_key = h.canonical_event_key
 and f.sport = 'FOOTBALL'
 and f.competition = h.competition
 and f.fact_type = 'final_score_after_90'
 and f.independent_owner_count >= 3
cross join lateral (
  select substring(h.canonical_event_key from '^mfq:v1:event:(.*)$')::jsonb as parts
) event_parts
where h.sport = 'FOOTBALL'
  and h.entity_type = 'team'
  and h.canonical_event_key is not null
  and h.canonical_entity_key is not null
  and (
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts->>3)
      and mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts->>4)
    )
    or
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts->>4)
      and mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts->>3)
    )
  );

revoke all on mfq.verified_score_history from public, anon, authenticated;
grant select on mfq.verified_score_history to service_role;

create or replace function public.mfq_verified_score_history(
  p_sport text,
  p_before_date date,
  p_entity_keys text[] default null
)
returns table (
  sport text,
  competition text,
  season text,
  match_id text,
  match_date date,
  entity_type text,
  entity_name text,
  opponent_name text,
  result text,
  score text,
  stats jsonb,
  lineup_context jsonb,
  independent_owner_count bigint,
  corroborating_sources text[],
  latest_collected_at_utc timestamptz,
  canonical_event_key text,
  canonical_entity_key text
)
language plpgsql
stable
security invoker
set search_path = ''
as $function$
begin
  if current_user <> 'service_role' then
    raise exception 'service_role is required to read verified Match-Factor history'
      using errcode = '42501';
  end if;

  if p_entity_keys is not null and cardinality(p_entity_keys) = 0 then
    return;
  end if;

  return query
  select
    v.sport, v.competition, v.season, v.match_id, v.match_date,
    v.entity_type, v.entity_name, v.opponent_name, v.result, v.score,
    v.stats, v.lineup_context, v.independent_owner_count,
    v.corroborating_sources, v.latest_collected_at_utc,
    v.canonical_event_key, v.canonical_entity_key
  from mfq.verified_score_history v
  where v.sport = upper(btrim(p_sport))
    and v.match_date < p_before_date
    and v.latest_collected_at_utc < (p_before_date::timestamp at time zone 'UTC')
    and (p_entity_keys is null or v.canonical_entity_key = any(p_entity_keys))
  order by v.match_date asc, v.canonical_event_key asc, v.canonical_entity_key asc;
end;
$function$;

revoke all on function public.mfq_verified_score_history(text,date,text[]) from public, anon, authenticated;
grant execute on function public.mfq_verified_score_history(text,date,text[]) to service_role;

comment on function public.mfq_verified_score_history(text,date,text[]) is
'Server-only three-owner final-score reader. Separate from the detailed participant-history RPC; SECURITY INVOKER and service_role only.';

-- Remove the legacy score-only overload so the two-argument participant RPC
-- and the distinct score RPC cannot be ambiguous in PostgREST.
drop function if exists public.mfq_verified_history(text,date,text[]);
