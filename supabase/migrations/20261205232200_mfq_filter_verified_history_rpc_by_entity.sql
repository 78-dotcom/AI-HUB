drop function if exists public.mfq_verified_history(text, date);

create function public.mfq_verified_history(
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
  from mfq.verified_entity_match_history v
  where v.sport = upper(btrim(p_sport))
    and v.match_date < p_before_date
    and v.latest_collected_at_utc < (p_before_date::timestamp at time zone 'UTC')
    and (p_entity_keys is null or v.canonical_entity_key = any(p_entity_keys))
  order by v.match_date asc, v.canonical_event_key asc, v.canonical_entity_key asc;
end;
$function$;

revoke all on function public.mfq_verified_history(text, date, text[]) from public, anon, authenticated;
grant execute on function public.mfq_verified_history(text, date, text[]) to service_role;

comment on function public.mfq_verified_history(text, date, text[]) is
'Server-only Match-Factor reader. SECURITY INVOKER; executes with caller privileges, requires current_user service_role, reads only the fail-closed verified Supabase view, applies strict event/collection-time cutoffs, and optionally filters canonical entity keys.';
