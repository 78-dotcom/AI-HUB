BEGIN;

-- 20261205230000_mfq_harden_verified_history_rpc_invoker.sql
-- Drop the legacy score-only overload first. Otherwise its defaulted third
-- argument can make the new two-argument participant RPC ambiguous in PostgREST.
drop function if exists public.mfq_verified_history(text,date,text[]);

create or replace function public.mfq_verified_history(
  p_sport text,
  p_before_date date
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
  order by v.match_date asc, v.canonical_event_key asc, v.canonical_entity_key asc;
end;
$function$;

revoke all on function public.mfq_verified_history(text, date) from public, anon, authenticated;
grant execute on function public.mfq_verified_history(text, date) to service_role;

comment on function public.mfq_verified_history(text, date) is
'Server-only Match-Factor reader. SECURITY INVOKER; executes with caller privileges, requires current_user service_role, reads only the fail-closed verified Supabase view.';



-- 20261205231100_mfq_canonical_history_keys_backfill.sql
-- Conservative v1 canonical identity backfill.
-- Case/whitespace normalization only; fuzzy aliases are never merged.
-- Event keys use sport, exact competition label, date and both participants.
-- MLB event keys remain unset pending doubleheader/provider ID reconciliation.
-- Ambiguous player names with multiple upstream player IDs, or mixed missing/present IDs, remain unkeyed.
-- Keys identify records only; they do not establish independent source evidence.
-- FOOTBALL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='FOOTBALL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='FOOTBALL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- KHL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='KHL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='KHL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- MLB: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='MLB' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    null as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='MLB'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- NBA: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='NBA' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='NBA'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- NCAA_FOOTBALL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='NCAA_FOOTBALL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='NCAA_FOOTBALL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- NFL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='NFL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='NFL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- NHL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='NHL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='NHL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- TENNIS: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='TENNIS' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='TENNIS'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);

-- VOLLEYBALL: isolated update batch.
with ambiguous as materialized (
  select lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history
  where sport='VOLLEYBALL' and entity_type='player'
  group by lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g'))
  having count(distinct nullif(stats->>'player_id','')) > 1
     or (
       count(*) filter (where nullif(stats->>'player_id','') is null) > 0
       and count(*) filter (where nullif(stats->>'player_id','') is not null) > 0
     )
), keyed as materialized (
  select history_id,
    'mfq:v1:entity:' || jsonb_build_array(upper(btrim(sport)),entity_type,
      lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')))::text as entity_key,
    case when entity_type='team' then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(opponent_name),'[[:space:]]+',' ','g'))))::text when entity_type='player' and nullif(stats->>'team_name','') is not null and nullif(stats->>'opponent_name','') is not null then 'mfq:v1:event:' || jsonb_build_array(upper(btrim(sport)),lower(regexp_replace(btrim(competition),'[[:space:]]+',' ','g')),match_date::text,least(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))),greatest(lower(regexp_replace(btrim(stats->>'team_name'),'[[:space:]]+',' ','g')),lower(regexp_replace(btrim(stats->>'opponent_name'),'[[:space:]]+',' ','g'))))::text else null end as event_key,
    entity_type,
    lower(regexp_replace(btrim(entity_name),'[[:space:]]+',' ','g')) as name_key
  from mfq.entity_match_history where sport='VOLLEYBALL'
)
update mfq.entity_match_history h
set canonical_entity_key = case
      when k.entity_type='player' and a.name_key is not null then null
      when k.name_key='' then null else coalesce(h.canonical_entity_key,k.entity_key) end,
    canonical_event_key = coalesce(h.canonical_event_key,k.event_key)
from keyed k left join ambiguous a on a.name_key=k.name_key
where h.history_id=k.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null or a.name_key is not null);
create index if not exists idx_mfq_entity_history_canonical_lookup
  on mfq.entity_match_history (canonical_event_key, canonical_entity_key)
  where canonical_event_key is not null and canonical_entity_key is not null;



-- 20261205231200_mfq_generate_canonical_history_keys_on_ingest.sql
create or replace function mfq.populate_entity_history_canonical_keys()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $function$
declare
  v_entity_name text;
  v_competition text;
  v_participant_a text;
  v_participant_b text;
  v_player_id_count integer := 0;
  v_has_id_mismatch boolean := false;
begin
  v_entity_name := lower(regexp_replace(btrim(coalesce(new.entity_name, '')),
    '[[:space:]]+', ' ', 'g'));
  v_competition := lower(regexp_replace(btrim(coalesce(new.competition, '')),
    '[[:space:]]+', ' ', 'g'));

  if v_entity_name = '' or v_competition = '' or new.match_date is null then
    new.canonical_entity_key := null;
    new.canonical_event_key := null;
    return new;
  end if;

  if new.entity_type = 'player' then
    select count(distinct player_id)
      into v_player_id_count
    from (
      select nullif(h.stats->>'player_id', '') as player_id
      from mfq.entity_match_history h
      where h.sport = new.sport
        and h.entity_type = 'player'
        and lower(regexp_replace(btrim(h.entity_name), '[[:space:]]+', ' ', 'g')) = v_entity_name
        and (tg_op <> 'UPDATE' or h.history_id <> new.history_id)
      union
      select nullif(new.stats->>'player_id', '')
    ) ids
    where player_id is not null;

    select exists (
      select 1
      from mfq.entity_match_history h
      where h.sport = new.sport
        and h.entity_type = 'player'
        and lower(regexp_replace(btrim(h.entity_name), '[[:space:]]+', ' ', 'g')) = v_entity_name
        and (tg_op <> 'UPDATE' or h.history_id <> new.history_id)
        and (
          (nullif(h.stats->>'player_id', '') is null)
          <> (nullif(new.stats->>'player_id', '') is null)
        )
    ) into v_has_id_mismatch;

    if v_player_id_count > 1 or v_has_id_mismatch then
      update mfq.entity_match_history h
      set canonical_entity_key = null
      where h.sport = new.sport
        and h.entity_type = 'player'
        and lower(regexp_replace(btrim(h.entity_name), '[[:space:]]+', ' ', 'g')) = v_entity_name
        and (tg_op <> 'UPDATE' or h.history_id <> new.history_id);
      new.canonical_entity_key := null;
    else
      new.canonical_entity_key :=
        'mfq:v1:entity:' ||
        jsonb_build_array(upper(btrim(new.sport)), 'player', v_entity_name)::text;
    end if;
  elsif new.entity_type = 'team' then
    new.canonical_entity_key :=
      'mfq:v1:entity:' ||
      jsonb_build_array(upper(btrim(new.sport)), 'team', v_entity_name)::text;
  else
    new.canonical_entity_key := null;
    new.canonical_event_key := null;
    return new;
  end if;

  if new.sport = 'MLB' then
    new.canonical_event_key := null;
    return new;
  elsif new.entity_type = 'team' then
    v_participant_a := v_entity_name;
    v_participant_b := lower(regexp_replace(btrim(coalesce(new.opponent_name, '')),
      '[[:space:]]+', ' ', 'g'));
  elsif new.sport = 'TENNIS' then
    v_participant_a := v_entity_name;
    v_participant_b := lower(regexp_replace(btrim(coalesce(new.opponent_name, '')),
      '[[:space:]]+', ' ', 'g'));
  else
    v_participant_a := lower(regexp_replace(btrim(coalesce(new.stats->>'team_name', '')),
      '[[:space:]]+', ' ', 'g'));
    v_participant_b := lower(regexp_replace(btrim(coalesce(new.stats->>'opponent_name', '')),
      '[[:space:]]+', ' ', 'g'));
  end if;

  if v_participant_a = '' or v_participant_b = ''
     or v_participant_a = v_participant_b then
    new.canonical_event_key := null;
  else
    new.canonical_event_key :=
      'mfq:v1:event:' ||
      jsonb_build_array(
        upper(btrim(new.sport)),
        v_competition,
        new.match_date::text,
        least(v_participant_a, v_participant_b),
        greatest(v_participant_a, v_participant_b)
      )::text;
  end if;

  return new;
end;
$function$;

revoke all on function mfq.populate_entity_history_canonical_keys() from public, anon, authenticated;
grant execute on function mfq.populate_entity_history_canonical_keys() to service_role;

drop trigger if exists trg_mfq_entity_history_canonical_keys on mfq.entity_match_history;
create trigger trg_mfq_entity_history_canonical_keys
before insert or update of sport, competition, match_date, entity_type,
  entity_name, opponent_name, stats
on mfq.entity_match_history
for each row
execute function mfq.populate_entity_history_canonical_keys();

comment on function mfq.populate_entity_history_canonical_keys() is
'Conservative v1 canonical key generator. Exact case/whitespace normalization only; ambiguous player identity is left unkeyed. Keys do not establish independent source evidence.';



-- 20261205232000_mfq_review_openfootball_and_disable_unlicensed_sources.sql
insert into mfq.source_owner_registry
  (owner_key, owner_name, verification_basis, notes)
values
  (
    'openfootball_project',
    'OpenFootball Project',
    'Official OpenFootball football.json repository identifies its schema, data and scripts as public domain and provides a CC0-1.0 LICENSE.md: https://github.com/openfootball/football.json and https://github.com/openfootball/football.json/blob/master/LICENSE.md.',
    'Maps only the OpenFootball football.json dataset. CC0 does not clear rights in unrelated third-party materials. Use is limited to the dataset''s fixtures and final results; it does not supply xG, lineups, player statistics or odds. Preserve the source URL and retrieval timestamp.'
  )
on conflict (owner_key) do nothing;

update mfq.research_sources s
set upstream_owner_id = r.upstream_owner_id,
    preferred_use = 'CC0 historical fixtures and final results only; use for identity and result cross-checks, never as a complete current prediction feed.',
    limitations = concat_ws(' ', nullif(btrim(s.limitations), ''),
      'Reviewed 2026-12-05: official OpenFootball football.json repository publishes the dataset under CC0-1.0. Mapping identifies the OpenFootball dataset publisher only; it does not establish a second independent source or clear unrelated third-party materials.')
from mfq.source_owner_registry r
where r.owner_key = 'openfootball_project'
  and s.source_name = 'OpenFootball Public Domain Results and Fixtures';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis pending written rights and provenance clearance.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05 pending written permission. Published LiveScore terms restrict the platforms to domestic/private use, prohibit commercial/business reuse without a licence, and prohibit data mining, robots or similar extraction methods.')
where source_name = 'LiveScores Football Results Archive';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis until row-level dataset provenance and applicable third-party rights are confirmed.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05. Publisher terms permit commercial analysis only for PlayerWON-created datasets and explicitly exclude underlying third-party materials; current stored rows do not preserve sufficient row-level evidence to establish which rights apply.')
where source_name = 'PlayerWON NHL Game Log';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis pending rights and provenance review.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05 pending source-specific rights clearance and row-level provenance review.')
where source_name in (
  'Silasporta KHL Schedule Archive',
  'TennisExplorer Results Archive',
  'Volleyball.it Results Archive'
);



-- 20261205232100_mfq_record_source_terms_urls.sql
update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary license reference: https://github.com/openfootball/football.json/blob/master/LICENSE.md.')
where source_name = 'OpenFootball Public Domain Results and Fixtures'
  and position('https://github.com/openfootball/football.json/blob/master/LICENSE.md' in limitations)=0;

update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary terms reference: https://www.livescores.com/terms/.')
where source_name = 'LiveScores Football Results Archive'
  and position('https://www.livescores.com/terms/' in limitations)=0;

update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary data-use reference: https://www.playerwon.ca/data-use/.')
where source_name = 'PlayerWON NHL Game Log'
  and position('https://www.playerwon.ca/data-use/' in limitations)=0;



-- 20261205233000_mfq_normalize_football_team_aliases.sql
create or replace function mfq.normalize_football_team(p_name text)
returns text
language sql
immutable
parallel safe
set search_path = ''
as $$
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
    when 'union berlin' then 'union berlin'
    when 'fc st pauli 1910' then 'st pauli'
    when 'fc st pauli' then 'st pauli'
    when 'st pauli' then 'st pauli'
    when 'sc freiburg' then 'freiburg'
    when 'freiburg' then 'freiburg'
    when '1 fsv mainz 05' then 'mainz'
    when 'mainz' then 'mainz'
    when 'sv werder bremen' then 'werder bremen'
    when 'werder bremen' then 'werder bremen'
    when '1 fc koln' then 'koln'
    when 'koln' then 'koln'
    when 'bayer 04 leverkusen' then 'bayer leverkusen'
    when 'bayer leverkusen' then 'bayer leverkusen'
    when 'borussia m gladbach' then 'borussia monchengladbach'
    when 'borussia monchengladbach' then 'borussia monchengladbach'
    when 'fc bayern munchen' then 'bayern munchen'
    when 'bayern munchen' then 'bayern munchen'
    when 'fc augsburg' then 'augsburg'
    when 'augsburg' then 'augsburg'
    when 'tsg 1899 hoffenheim' then 'tsg hoffenheim'
    when 'tsg hoffenheim' then 'tsg hoffenheim'
    else value
  end
  from normalized;
$$;

revoke all on function mfq.normalize_football_team(text) from public, anon, authenticated;
grant execute on function mfq.normalize_football_team(text) to service_role;



-- 20261205233500_mfq_openligadb_match_staging.sql
create table if not exists mfq.openligadb_match_staging (
  staging_id uuid primary key default gen_random_uuid(),
  source_id uuid not null references mfq.research_sources(source_id),
  sport text not null check (sport = 'FOOTBALL'),
  competition text not null,
  season text not null,
  source_event_id text not null,
  match_date date not null,
  home_name text not null,
  away_name text not null,
  home_score integer not null check (home_score >= 0),
  away_score integer not null check (away_score >= 0),
  status text not null,
  source_url text not null,
  collected_at_utc timestamptz not null,
  payload_sha256 text not null check (payload_sha256 ~ '^[0-9a-f]{64}$'),
  raw_record jsonb not null,
  created_at_utc timestamptz not null default now(),
  unique (source_id, source_event_id)
);

create index if not exists idx_mfq_openligadb_staging_event
  on mfq.openligadb_match_staging (competition, season, match_date);

revoke all on table mfq.openligadb_match_staging from public, anon, authenticated;
grant select, insert, update, delete on table mfq.openligadb_match_staging to service_role;



-- 20261205233600_mfq_openligadb_staging_append_only.sql
-- Preserve every provider response as an immutable snapshot.
-- Repeated identical payloads are deduplicated by the unique snapshot key;
-- changed payloads create a new row instead of overwriting history.
-- Idempotent because an earlier migration may already have installed the
-- snapshot uniqueness constraint on a live database.
alter table mfq.openligadb_match_staging
  drop constraint if exists openligadb_match_staging_source_id_source_event_id_key;

do $migration$
begin
  if not exists (
    select 1
    from pg_constraint
    where conrelid = 'mfq.openligadb_match_staging'::regclass
      and conname = 'openligadb_match_staging_source_snapshot_unique'
  ) then
    alter table mfq.openligadb_match_staging
      add constraint openligadb_match_staging_source_snapshot_unique
      unique (source_id, source_event_id, payload_sha256);
  end if;
end;
$migration$;

create or replace function mfq.reject_openligadb_staging_mutation()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $function$
begin
  raise exception 'OpenLigaDB staging is append-only; UPDATE and DELETE are forbidden'
    using errcode = '55000';
end;
$function$;

revoke all on function mfq.reject_openligadb_staging_mutation() from public, anon, authenticated;
grant execute on function mfq.reject_openligadb_staging_mutation() to service_role;

drop trigger if exists trg_mfq_openligadb_staging_immutable on mfq.openligadb_match_staging;
create trigger trg_mfq_openligadb_staging_immutable
before update or delete on mfq.openligadb_match_staging
for each row
execute function mfq.reject_openligadb_staging_mutation();

revoke update, delete on table mfq.openligadb_match_staging from service_role;
grant select, insert on table mfq.openligadb_match_staging to service_role;



-- 20261205234000_mfq_verified_score_history_rpc.sql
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
 and f.independent_owner_count >= 2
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
'Server-only two-owner final-score reader. Separate from the detailed participant-history RPC; SECURITY INVOKER and service_role only.';

-- Remove the legacy score-only overload so the two-argument participant RPC
-- and the distinct score RPC cannot be ambiguous in PostgREST.
drop function if exists public.mfq_verified_history(text,date,text[]);



-- 20261205234500_mfq_correct_verified_view_three_owner_threshold.sql
-- Historical migration slot retained for version ordering only.
-- The active Match-Factor policy is >= 2 genuinely independent upstream owners.
-- Do not introduce a temporary three-owner view; the final two-owner definitions
-- are applied by 20261205235500_mfq_reassert_two_owner_verified_views.sql.



-- 20261205235000_mfq_fix_verified_score_history_three_owner_threshold.sql
-- Historical migration slot retained for version ordering only.
-- The active Match-Factor policy is >= 2 genuinely independent upstream owners.
-- Score-history view is defined with the same threshold by the final migration
-- 20261205235500_mfq_reassert_two_owner_verified_views.sql.



-- 20261205235500_mfq_reassert_two_owner_verified_views.sql
-- Reassert Match-Factor's current two-independent-owner corroboration gate.
-- Two genuinely independent upstream owners are sufficient; aliases and mirrors count once.

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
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
  min(o.canonical_fact_key) AS canonical_fact_key
FROM mfq.research_observations o
JOIN mfq.research_sources s ON s.source_id = o.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
GROUP BY o.canonical_event_key, o.canonical_fact_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  min(h.sport) AS sport,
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
  max(h.collected_at_utc) AS latest_collected_at_utc,
  min(h.canonical_event_key) AS canonical_event_key,
  min(h.canonical_entity_key) AS canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.research_sources s ON s.source_id = h.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
GROUP BY h.canonical_event_key, h.canonical_entity_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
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
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN
      CASE
        WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
        ELSE 'L'
      END
    ELSE
      CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
  END AS result,
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
    ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
  END AS score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) AS stats,
  jsonb_build_object(
    'home_away',
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN 'home'
      ELSE 'away'
    END,
    'lineups_verified', false
  ) AS lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc AS latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.research_sources source
  ON source.source_id = h.source_id
 AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 AND source.enabled IS TRUE
JOIN mfq.verified_research_facts f
  ON f.canonical_event_key = h.canonical_event_key
 AND f.sport = 'FOOTBALL'
 AND f.competition = h.competition
 AND f.fact_type = 'final_score_after_90'
 AND f.independent_owner_count >= 2
CROSS JOIN LATERAL (
  SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
) event_parts
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.canonical_event_key IS NOT NULL
  AND h.canonical_entity_key IS NOT NULL
  AND (
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
    )
    OR
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
      AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
    )
  );

REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_score_history FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_score_history TO service_role;



-- 20261205240000_mfq_register_wikipedia_bundesliga_candidate.sql
-- Intentionally retired migration slot. Match-Factor requires two independent
-- upstream owners, not a third source. Do not register or ingest Wikipedia data.



-- 20261205240500_mfq_keep_wikipedia_bmg_candidate_disabled.sql
-- Intentionally retired migration slot. No Wikipedia candidate observations
-- are ingested. Match-Factor requires two independent upstream owners only.



-- 20261205241000_mfq_enforce_structured_source_rights_gate.sql
-- Structured, auditable rights clearance for every source used by the
-- Match-Factor prediction pipeline. No source is approved by default.
-- Rights decisions are append-only; the latest decision is authoritative.
-- Prediction views require explicit collection, storage, training,
-- prediction-generation, public-output and commercial-use permission.

CREATE TABLE IF NOT EXISTS mfq.source_rights_reviews (
  review_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  review_status text NOT NULL CHECK (review_status IN ('approved', 'restricted', 'rejected')),
  permitted_use_scopes text[] NOT NULL DEFAULT '{}'::text[],
  reviewed_at_utc timestamptz NOT NULL,
  reviewed_by text NOT NULL CHECK (length(btrim(reviewed_by)) > 0),
  basis_url text NOT NULL CHECK (basis_url ~ '^https://'),
  review_notes text NOT NULL CHECK (length(btrim(review_notes)) > 0),
  created_at_utc timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT source_rights_scopes_allowed CHECK (
    permitted_use_scopes <@ ARRAY[
      'collection',
      'storage',
      'model_training',
      'prediction_generation',
      'public_output',
      'commercial_use',
      'redistribution'
    ]::text[]
  ),
  CONSTRAINT source_rights_decision_scopes_consistent CHECK (
    (review_status = 'approved' AND cardinality(permitted_use_scopes) > 0)
    OR
    (review_status IN ('restricted', 'rejected') AND cardinality(permitted_use_scopes) = 0)
  )
);

CREATE INDEX IF NOT EXISTS source_rights_reviews_latest_idx
  ON mfq.source_rights_reviews (source_id, review_id DESC);

CREATE OR REPLACE FUNCTION mfq.reject_source_rights_review_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $function$
BEGIN
  RAISE EXCEPTION 'source rights review history is append-only; insert a superseding review'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_source_rights_reviews_append_only
  ON mfq.source_rights_reviews;
CREATE TRIGGER trg_mfq_source_rights_reviews_append_only
BEFORE UPDATE OR DELETE ON mfq.source_rights_reviews
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_rights_review_mutation();

ALTER TABLE mfq.source_rights_reviews ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_rights_reviews FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_rights_reviews TO service_role;
GRANT USAGE, SELECT ON SEQUENCE mfq.source_rights_reviews_review_id_seq TO service_role;
REVOKE ALL ON FUNCTION mfq.reject_source_rights_review_mutation() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE VIEW mfq.source_rights_current
WITH (security_invoker = true)
AS
SELECT
  s.source_id,
  s.source_name,
  s.enabled,
  s.upstream_owner_id,
  COALESCE(r.review_status, 'unreviewed') AS rights_review_status,
  COALESCE(r.permitted_use_scopes, ARRAY[]::text[]) AS permitted_use_scopes,
  r.reviewed_at_utc,
  r.reviewed_by,
  r.basis_url,
  r.review_notes,
  r.review_id
FROM mfq.research_sources s
LEFT JOIN LATERAL (
  SELECT rr.*
  FROM mfq.source_rights_reviews rr
  WHERE rr.source_id = s.source_id
  ORDER BY rr.review_id DESC
  LIMIT 1
) r ON true;

CREATE OR REPLACE VIEW mfq.prediction_eligible_sources
WITH (security_invoker = true)
AS
SELECT
  source_id,
  source_name,
  enabled,
  upstream_owner_id,
  permitted_use_scopes,
  review_id AS rights_review_id,
  reviewed_at_utc AS rights_reviewed_at_utc,
  basis_url AS rights_basis_url
FROM mfq.source_rights_current
WHERE enabled IS TRUE
  AND upstream_owner_id IS NOT NULL
  AND rights_review_status = 'approved'
  AND permitted_use_scopes @> ARRAY[
    'collection',
    'storage',
    'model_training',
    'prediction_generation',
    'public_output',
    'commercial_use'
  ]::text[];

REVOKE ALL ON TABLE mfq.source_rights_current FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.prediction_eligible_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.source_rights_current TO service_role;
GRANT SELECT ON TABLE mfq.prediction_eligible_sources TO service_role;

-- Enforce the same rights gate at the raw-data persistence boundary. This
-- prevents service-role ingestion from bypassing the verified views.
CREATE OR REPLACE FUNCTION mfq.require_prediction_source_rights()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $function$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM mfq.prediction_eligible_sources eligible
    WHERE eligible.source_id = NEW.source_id
  ) THEN
    RAISE EXCEPTION
      'Source % is not approved for Match-Factor collection, storage, model training, prediction generation, public output and commercial use',
      NEW.source_id
      USING ERRCODE = '42501';
  END IF;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.require_prediction_source_rights() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.research_observations;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.research_observations
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.entity_match_history;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.entity_match_history
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.openligadb_match_staging;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.openligadb_match_staging
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

-- Reassert Match-Factor's current two-independent-owner corroboration gate.
-- Two genuinely independent upstream owners are sufficient; aliases and mirrors count once.

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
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
  min(o.canonical_fact_key) AS canonical_fact_key
FROM mfq.research_observations o
JOIN mfq.prediction_eligible_sources s ON s.source_id = o.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
GROUP BY o.canonical_event_key, o.canonical_fact_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  min(h.sport) AS sport,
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
  max(h.collected_at_utc) AS latest_collected_at_utc,
  min(h.canonical_event_key) AS canonical_event_key,
  min(h.canonical_entity_key) AS canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.prediction_eligible_sources s ON s.source_id = h.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
GROUP BY h.canonical_event_key, h.canonical_entity_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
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
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN
      CASE
        WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
        ELSE 'L'
      END
    ELSE
      CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
  END AS result,
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
    ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
  END AS score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) AS stats,
  jsonb_build_object(
    'home_away',
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN 'home'
      ELSE 'away'
    END,
    'lineups_verified', false
  ) AS lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc AS latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.prediction_eligible_sources source
  ON source.source_id = h.source_id
 AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 AND source.enabled IS TRUE
JOIN mfq.verified_research_facts f
  ON f.canonical_event_key = h.canonical_event_key
 AND f.sport = 'FOOTBALL'
 AND f.competition = h.competition
 AND f.fact_type = 'final_score_after_90'
 AND f.independent_owner_count >= 2
CROSS JOIN LATERAL (
  SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
) event_parts
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.canonical_event_key IS NOT NULL
  AND h.canonical_entity_key IS NOT NULL
  AND (
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
    )
    OR
    (
      mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
      AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
    )
  );

REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_score_history FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_score_history TO service_role;

