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



-- 20261205241500_mfq_block_sources_with_explicit_use_restrictions.sql
-- Put sources with unresolved intended-use permissions on an operational hold.
-- This migration does NOT create rights decisions. Only an authorized human
-- reviewer may insert an approved/restricted/rejected row into the append-only
-- source_rights_reviews log. Until then, these sources remain unreviewed and
-- prediction_eligible_sources excludes them by default.
--
-- The notes below are preliminary risk triage, not a legal determination.
-- They preserve the published-terms concerns and evidence links for the human
-- reviewer. Disabling ingestion is a conservative operational safeguard only.

UPDATE mfq.research_sources s
SET enabled = false,
    preferred_use = 'Operational hold pending authorized human rights review; audit/reference only until explicitly cleared.',
    limitations = CASE
      WHEN s.limitations ILIKE '%Operational hold pending human rights review:%' THEN s.limitations
      ELSE concat_ws(' ', nullif(btrim(s.limitations), ''),
        'Operational hold pending human rights review: intended Match-Factor collection, storage, model-training, prediction, public-output and commercial-use scopes have not been cleared. Preliminary terms-risk note: ',
        CASE s.source_name
          WHEN 'football-data.co.uk Historical Results and Odds' THEN
            'Publisher fair-use policy appears limited to private individual personal betting or academic research and excludes commercial and AI data-training projects; verify current terms and seek permission if needed. Evidence: https://www.football-data.co.uk/contact.php'
          WHEN 'TennisMyLife Match Database' THEN
            'Published dataset terms appear limited to personal, educational and non-commercial research; commercial model training and monetized predictions may require express written permission. Verify current terms. Evidence: https://github.com/Tennismylife/TML-Database'
          WHEN 'Volleyball API Free Results Feed' THEN
            'Published API terms appear to restrict bulk downloads used to rebuild provider databases or competing products; verify whether persistent history and model training are covered by the applicable plan. Evidence: https://volleyballapi.com/terms'
          WHEN 'Flashscore' THEN
            'Livesport terms appear to restrict commercial use, automated requests, scraping, aggregation and substantial database extraction without express consent. Evidence: https://www.flashscore.com/terms-of-use/'
          WHEN 'UEFA.com' THEN
            'UEFA terms appear to restrict systematic database collection, automated scraping and use of content to develop or train software/models without permission. Evidence: https://www.uefa.com/termsconditions/'
          WHEN 'LiveScores Football Results Archive' THEN
            'Published terms appear to restrict commercial reuse, data mining and automated extraction without a licence. Evidence: https://www.livescores.com/terms/'
          WHEN 'NBA Official Injury Report' THEN
            'NBA.com Terms of Use Section 9 appears to restrict NBA Statistics use in gambling activity, commercial products and regularly updated statistical databases without express consent. Evidence: https://www.nba.com/termsofuse'
          WHEN 'NBA.com Game Recaps' THEN
            'NBA.com Terms of Use appears to restrict public/commercial reuse and gambling-related use of NBA Statistics without express written permission. Evidence: https://www.nba.com/termsofuse'
          WHEN 'NBA.com Stats' THEN
            'NBA.com Terms of Use Section 9 appears to restrict NBA Statistics use in gambling activity, commercial products and regularly updated statistical databases without express consent. Evidence: https://www.nba.com/termsofuse'
        END)
    END
WHERE s.source_name IN (
  'football-data.co.uk Historical Results and Odds',
  'TennisMyLife Match Database',
  'Volleyball API Free Results Feed',
  'LiveScores Football Results Archive',
  'NBA Official Injury Report',
  'NBA.com Game Recaps',
  'NBA.com Stats',
  'Flashscore',
  'UEFA.com'
);



-- 20261205242000_mfq_archive_eight_sport_two_owner_guard.sql
-- Expand archive sport codes and enforce two independent, rights-cleared owners at persistence.
CREATE OR REPLACE FUNCTION public.mfq_archive_rpc(p_action text, p_payload jsonb DEFAULT '{}'::jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'mfq'
AS $function$
DECLARE
    v_id uuid;
    v_prediction_id uuid;
    v_event_id text;
    v_sport text;
    v_market text;
    v_model_name text;
    v_model_version text;
    v_kickoff timestamptz;
    v_prediction_time timestamptz;
    v_captured timestamptz;
    v_settled timestamptz;
    v_probabilities jsonb;
    v_odds jsonb;
    v_sources jsonb;
    v_actual text;
    v_source_count integer;
    v_distinct_domains integer;
    v_total numeric;
    v_bad integer;
BEGIN
    IF p_payload IS NULL OR jsonb_typeof(p_payload) <> 'object' THEN
        RAISE EXCEPTION 'payload must be a JSON object' USING ERRCODE = '22023';
    END IF;

    IF p_action = 'health' THEN
        RETURN jsonb_build_object(
            'ok', true, 'archive', 'mfq', 'storage', 'supabase-postgres',
            'append_only', true,
            'predictions', (SELECT count(*) FROM mfq.predictions),
            'odds_snapshots', (SELECT count(*) FROM mfq.odds_snapshots),
            'settlements', (SELECT count(*) FROM mfq.settlements)
        );
    ELSIF p_action = 'prediction' THEN
        v_event_id := nullif(btrim(p_payload->>'event_id'), '');
        v_sport := upper(nullif(btrim(p_payload->>'sport'), ''));
        v_market := nullif(btrim(p_payload->>'market'), '');
        v_model_name := nullif(btrim(p_payload->>'model_name'), '');
        v_model_version := nullif(btrim(p_payload->>'model_version'), '');
        v_kickoff := (p_payload->>'kickoff_utc')::timestamptz;
        v_prediction_time := (p_payload->>'prediction_time_utc')::timestamptz;
        v_probabilities := p_payload->'probabilities';
        v_sources := p_payload->'data_sources';
        IF v_event_id IS NULL OR v_market IS NULL OR v_model_name IS NULL OR v_model_version IS NULL THEN
            RAISE EXCEPTION 'required prediction fields are missing' USING ERRCODE = '22023';
        END IF;
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
            RAISE EXCEPTION 'unsupported sport' USING ERRCODE = '22023';
        END IF;
        IF v_kickoff IS NULL OR v_prediction_time IS NULL OR v_prediction_time >= v_kickoff
           OR clock_timestamp() >= v_kickoff OR v_prediction_time > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'prediction must be archived before kickoff with a valid timestamp' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_probabilities) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'probabilities must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_probabilities);
        IF v_bad < 2 OR v_bad > 10 THEN
            RAISE EXCEPTION 'probabilities must contain 2 to 10 outcomes' USING ERRCODE = '22023';
        END IF;
        SELECT sum(value::numeric) INTO v_total FROM jsonb_each_text(v_probabilities);
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities)
         WHERE key = '' OR value::numeric < 0 OR value::numeric > 1;
        IF v_bad > 0 OR abs(v_total - 1) > 0.000001 THEN
            RAISE EXCEPTION 'probabilities must be in [0,1] and sum to 1' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_sources) <> 'array' OR jsonb_array_length(v_sources) < 2
           OR jsonb_array_length(v_sources) > 20 THEN
            RAISE EXCEPTION 'at least two verified sources are required' USING ERRCODE = '22023';
        END IF;
        SELECT count(*), count(DISTINCT lower(substring(item->>'url' from '^https://([^/:?#]+)')))
          INTO v_source_count, v_distinct_domains
          FROM jsonb_array_elements(v_sources) item
         WHERE item->>'rights_verified' = 'true'
           AND (item->>'name') IS NOT NULL
           AND (item->>'captured_at_utc')::timestamptz <= v_prediction_time
           AND (item->>'url') ~ '^https://[^/]+';
        IF v_source_count <> jsonb_array_length(v_sources) THEN
            RAISE EXCEPTION 'sources need server-validated rights and pre-prediction timestamps' USING ERRCODE = '22023';
        END IF;
        IF p_payload ? 'feature_snapshot_sha256'
           AND p_payload->>'feature_snapshot_sha256' IS NOT NULL
           AND p_payload->>'feature_snapshot_sha256' !~ '^[0-9a-fA-F]{64}$' THEN
            RAISE EXCEPTION 'feature snapshot hash must be SHA-256 hex' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.predictions (
            event_id,sport,market,kickoff_utc,prediction_time_utc,probabilities,
            model_name,model_version,data_sources,feature_snapshot_sha256,notes
        ) VALUES (
            v_event_id,v_sport,v_market,v_kickoff,v_prediction_time,v_probabilities,
            v_model_name,v_model_version,v_sources,
            nullif(p_payload->>'feature_snapshot_sha256',''),coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT DO NOTHING RETURNING prediction_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT prediction_id INTO v_id FROM mfq.predictions
             WHERE event_id=v_event_id AND market=v_market
               AND model_name=v_model_name AND model_version=v_model_version;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'prediction_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'prediction_id',v_id);

    ELSIF p_action = 'odds' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_captured := (p_payload->>'captured_at_utc')::timestamptz;
        v_odds := p_payload->'odds';
        IF v_prediction_id IS NULL OR nullif(btrim(p_payload->>'bookmaker'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required odds snapshot fields are missing' USING ERRCODE = '22023';
        END IF;
        IF (p_payload->>'idempotency_key') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'valid idempotency_key UUID is required' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_captured IS NULL OR v_captured >= v_kickoff OR clock_timestamp() >= v_kickoff
           OR v_captured > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'odds snapshot must be captured and archived before kickoff' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_odds) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'odds must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_odds);
        IF v_bad <> (SELECT count(*) FROM jsonb_object_keys(v_probabilities)) THEN
            RAISE EXCEPTION 'odds must include the complete outcome set' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities) p
          LEFT JOIN jsonb_each_text(v_odds) o ON o.key=p.key
         WHERE o.key IS NULL OR o.value::numeric <= 1;
        IF v_bad > 0 THEN RAISE EXCEPTION 'odds must match outcomes and be greater than 1' USING ERRCODE = '22023'; END IF;
        INSERT INTO mfq.odds_snapshots (
            prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            (p_payload->>'idempotency_key')::uuid
        ) ON CONFLICT DO NOTHING RETURNING odds_snapshot_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT odds_snapshot_id INTO v_id FROM mfq.odds_snapshots
             WHERE idempotency_key=(p_payload->>'idempotency_key')::uuid;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'odds_snapshot_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'odds_snapshot_id',v_id);

    ELSIF p_action = 'settlement' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_actual := nullif(btrim(p_payload->>'actual'),'');
        v_settled := (p_payload->>'settled_at_utc')::timestamptz;
        IF v_prediction_id IS NULL OR v_actual IS NULL
           OR nullif(btrim(p_payload->>'settlement_rule'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required settlement fields are missing' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_settled IS NULL OR v_settled < v_kickoff
           OR v_settled > clock_timestamp() + interval '30 seconds'
           OR clock_timestamp() < v_kickoff THEN
            RAISE EXCEPTION 'settlement must occur after kickoff' USING ERRCODE = '22023';
        END IF;
        IF NOT (v_probabilities ? v_actual) THEN
            RAISE EXCEPTION 'actual outcome is not in archived market outcomes' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.settlements (
            prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes
        ) VALUES (
            v_prediction_id,v_actual,left(p_payload->>'settlement_rule',500),v_settled,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT (prediction_id) DO NOTHING;
        GET DIAGNOSTICS v_bad = ROW_COUNT;
        RETURN jsonb_build_object('ok',true,'duplicate',v_bad=0,'prediction_id',v_prediction_id);
    ELSE
        RAISE EXCEPTION 'unsupported archive action' USING ERRCODE = '22023';
    END IF;
END;
$function$;



-- Database-level defense in depth: validate source IDs, rights and upstream owners.
CREATE OR REPLACE FUNCTION mfq.validate_prediction_archive_sources()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_total integer;
  v_matched integer;
  v_owner_count integer;
  v_unique_sources integer;
BEGIN
  IF NEW.sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
    RAISE EXCEPTION 'unsupported Match-Factor archive sport' USING ERRCODE = '22023';
  END IF;
  IF jsonb_typeof(NEW.data_sources) IS DISTINCT FROM 'array' THEN
    RAISE EXCEPTION 'archive data_sources must be an array' USING ERRCODE = '22023';
  END IF;
  v_total := jsonb_array_length(NEW.data_sources);
  IF v_total < 2 OR v_total > 20 THEN
    RAISE EXCEPTION 'archive requires between two and twenty source records' USING ERRCODE = '22023';
  END IF;

  SELECT count(DISTINCT item->>'source_id') INTO v_unique_sources
  FROM jsonb_array_elements(NEW.data_sources) item;
  IF v_unique_sources <> v_total THEN
    RAISE EXCEPTION 'archive source IDs must be unique' USING ERRCODE = '22023';
  END IF;

  SELECT count(*), count(DISTINCT eligible.upstream_owner_id)
    INTO v_matched, v_owner_count
  FROM jsonb_array_elements(NEW.data_sources) item
  JOIN mfq.prediction_eligible_sources eligible
    ON eligible.source_id::text = item->>'source_id'
   AND eligible.source_name = item->>'name'
  JOIN mfq.research_sources registry ON registry.source_id = eligible.source_id
  WHERE (item->>'captured_at_utc')::timestamptz <= NEW.prediction_time_utc
    AND (item->>'url') ~ '^https://[^/]+'
    AND (
      lower(substring(item->>'url' FROM '^https://([^/:?#]+)')) =
        lower(regexp_replace(substring(registry.base_url FROM '^https://([^/:?#]+)'), '^www[.]', ''))
      OR lower(substring(item->>'url' FROM '^https://([^/:?#]+)')) LIKE
        '%.' || lower(regexp_replace(substring(registry.base_url FROM '^https://([^/:?#]+)'), '^www[.]', ''))
    );

  IF v_matched <> v_total OR v_owner_count < 2 THEN
    RAISE EXCEPTION 'archive requires rights-approved sources from two independent upstream owners'
      USING ERRCODE = '42501';
  END IF;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.validate_prediction_archive_sources() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.validate_prediction_archive_sources() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_two_owner_sources ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_two_owner_sources
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.validate_prediction_archive_sources();



-- 20261205242500_mfq_verified_event_facts_rpc.sql
-- Server-only, rights-filtered access to two-owner event facts.
-- The RPC is used for target-event lineup/injury checks and post-event labels.
-- It returns source IDs as well as owner/source counts so application code can
-- independently validate provenance without exposing the private mfq schema.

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
  min(o.canonical_fact_key) AS canonical_fact_key,
  array_agg(DISTINCT s.source_id ORDER BY s.source_id) AS corroborating_source_ids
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

REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

CREATE OR REPLACE FUNCTION public.mfq_verified_event_facts(
  p_sport text,
  p_canonical_event_key text,
  p_before_utc timestamptz,
  p_after_utc timestamptz DEFAULT NULL,
  p_fact_types text[] DEFAULT NULL
)
RETURNS TABLE (
  fact_key text,
  sport text,
  competition text,
  event_name text,
  subject text,
  fact_type text,
  fact_value jsonb,
  independent_owner_count bigint,
  corroborating_sources text[],
  corroborating_source_ids uuid[],
  latest_observed_at_utc timestamptz,
  canonical_event_key text,
  canonical_fact_key text
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor event facts'
      USING ERRCODE = '42501';
  END IF;

  IF NULLIF(btrim(p_sport), '') IS NULL
     OR NULLIF(btrim(p_canonical_event_key), '') IS NULL
     OR p_before_utc IS NULL THEN
    RAISE EXCEPTION 'sport, canonical event key and before timestamp are required'
      USING ERRCODE = '22023';
  END IF;

  IF p_after_utc IS NOT NULL AND p_after_utc >= p_before_utc THEN
    RAISE EXCEPTION 'after timestamp must be earlier than before timestamp'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT
    v.fact_key, v.sport, v.competition, v.event_name, v.subject,
    v.fact_type, v.fact_value, v.independent_owner_count,
    v.corroborating_sources, v.corroborating_source_ids,
    v.latest_observed_at_utc, v.canonical_event_key, v.canonical_fact_key
  FROM mfq.verified_research_facts v
  WHERE v.sport = upper(btrim(p_sport))
    AND v.canonical_event_key = p_canonical_event_key
    AND v.latest_observed_at_utc < p_before_utc
    AND (p_after_utc IS NULL OR v.latest_observed_at_utc >= p_after_utc)
    AND (p_fact_types IS NULL OR v.fact_type = ANY(p_fact_types))
  ORDER BY v.latest_observed_at_utc ASC, v.canonical_fact_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;



-- 20261205243000_mfq_primary_control_source_qc_gate.sql
-- Primary-source + independent control-source quality gate.
-- Forward-only: preserve all earlier migration history. Existing sources remain
-- candidates; this migration creates no rights approvals and enables no source.

ALTER TABLE mfq.research_sources
  ADD COLUMN IF NOT EXISTS source_role text NOT NULL DEFAULT 'candidate';

ALTER TABLE mfq.research_sources
  DROP CONSTRAINT IF EXISTS research_sources_source_role_check;
ALTER TABLE mfq.research_sources
  ADD CONSTRAINT research_sources_source_role_check
  CHECK (source_role IN ('candidate', 'primary', 'control', 'both'));

ALTER TABLE mfq.source_rights_reviews
  DROP CONSTRAINT IF EXISTS source_rights_scopes_allowed;
ALTER TABLE mfq.source_rights_reviews
  ADD CONSTRAINT source_rights_scopes_allowed CHECK (
    permitted_use_scopes <@ ARRAY[
      'collection',
      'storage',
      'model_training',
      'prediction_generation',
      'public_output',
      'commercial_use',
      'redistribution',
      'quality_validation'
    ]::text[]
  );

-- QC is evidence about the primary feed. It is not a second model-feature feed.
-- The table stores audit metadata only; control payload retention is not implied.
CREATE TABLE IF NOT EXISTS mfq.source_quality_audits (
  audit_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  primary_source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  control_source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  primary_upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  control_upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  primary_rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  control_rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  sport text NOT NULL CHECK (sport = upper(sport)),
  competition_scope text NOT NULL CHECK (length(btrim(competition_scope)) > 0),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  scope_start_utc timestamptz NOT NULL,
  scope_end_utc timestamptz NOT NULL,
  checked_at_utc timestamptz NOT NULL,
  expires_at_utc timestamptz NOT NULL,
  policy_version text NOT NULL CHECK (length(btrim(policy_version)) > 0),
  sample_size integer NOT NULL CHECK (sample_size > 0),
  match_count integer NOT NULL CHECK (match_count >= 0),
  discrepancy_count integer NOT NULL CHECK (discrepancy_count >= 0),
  unresolved_material_discrepancies integer NOT NULL DEFAULT 0
    CHECK (unresolved_material_discrepancies >= 0),
  threshold_policy jsonb NOT NULL CHECK (
    jsonb_typeof(threshold_policy) = 'object'
    AND threshold_policy ? 'min_sample_size'
    AND jsonb_typeof(threshold_policy->'min_sample_size') = 'number'
    AND (threshold_policy->>'min_sample_size') ~ '^[1-9][0-9]*$'
    AND (threshold_policy->>'min_sample_size')::numeric <= 2147483647
    AND threshold_policy ? 'max_discrepancy_rate'
    AND jsonb_typeof(threshold_policy->'max_discrepancy_rate') = 'number'
    AND (threshold_policy->>'max_discrepancy_rate')::numeric BETWEEN 0 AND 1
  ),
  discrepancy_refs jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(discrepancy_refs) = 'array'),
  status text NOT NULL CHECK (status IN ('pass', 'warning', 'fail', 'expired')),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_quality_audit_distinct_source CHECK (primary_source_id <> control_source_id),
  CONSTRAINT source_quality_audit_distinct_owner CHECK (primary_upstream_owner_id <> control_upstream_owner_id),
  CONSTRAINT source_quality_audit_scope_order CHECK (scope_end_utc > scope_start_utc),
  CONSTRAINT source_quality_audit_expiry_order CHECK (expires_at_utc > checked_at_utc),
  CONSTRAINT source_quality_audit_denominator CHECK (match_count + discrepancy_count = sample_size),
  CONSTRAINT source_quality_audit_pass_meets_field_threshold
    CHECK (
      status <> 'pass' OR (
        unresolved_material_discrepancies = 0
        AND sample_size >= (threshold_policy->>'min_sample_size')::integer
        AND discrepancy_count::numeric / sample_size
            <= (threshold_policy->>'max_discrepancy_rate')::numeric
      )
    )
);

CREATE INDEX IF NOT EXISTS source_quality_audits_lookup_idx
  ON mfq.source_quality_audits
    (primary_source_id, sport, competition_scope, field_group, checked_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_source_quality_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_primary_owner uuid;
  v_control_owner uuid;
  v_primary_role text;
  v_control_role text;
  v_primary_enabled boolean;
  v_control_enabled boolean;
  v_primary_review_id bigint;
  v_control_review_id bigint;
  v_primary_status text;
  v_control_status text;
  v_primary_scopes text[];
  v_control_scopes text[];
  v_recorded_at timestamptz;
BEGIN
  -- Database time is the earliest moment this audit can be considered available.
  -- Never accept caller-supplied backdated/future check timestamps for walk-forward.
  v_recorded_at := clock_timestamp();
  NEW.checked_at_utc := v_recorded_at;
  NEW.created_at_utc := v_recorded_at;
  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_primary_owner, v_primary_role, v_primary_enabled,
         v_primary_review_id, v_primary_status, v_primary_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.primary_source_id;

  IF NOT FOUND OR v_primary_enabled IS DISTINCT FROM true
     OR v_primary_role NOT IN ('primary', 'both')
     OR v_primary_owner IS DISTINCT FROM NEW.primary_upstream_owner_id
     OR v_primary_review_id IS DISTINCT FROM NEW.primary_rights_review_id
     OR v_primary_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_primary_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'storage', 'model_training',
       'prediction_generation', 'public_output', 'commercial_use'
     ]::text[]) THEN
    RAISE EXCEPTION 'primary source lacks current role, owner provenance or full prediction-use rights'
      USING ERRCODE = '42501';
  END IF;

  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_control_owner, v_control_role, v_control_enabled,
         v_control_review_id, v_control_status, v_control_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.control_source_id;

  IF NOT FOUND OR v_control_enabled IS DISTINCT FROM true
     OR v_control_role NOT IN ('control', 'both')
     OR v_control_owner IS DISTINCT FROM NEW.control_upstream_owner_id
     OR v_control_review_id IS DISTINCT FROM NEW.control_rights_review_id
     OR v_control_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_control_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'quality_validation'
     ]::text[]) THEN
    RAISE EXCEPTION 'control source lacks current independent QC-use rights or provenance'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.primary_source_id = NEW.control_source_id
     OR NEW.primary_upstream_owner_id = NEW.control_upstream_owner_id THEN
    RAISE EXCEPTION 'primary and control sources must have genuinely independent upstream owners'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_quality_audit_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'source quality audit history is append-only; insert a superseding audit'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_source_quality_audit ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_validate_source_quality_audit
BEFORE INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_quality_audit();

DROP TRIGGER IF EXISTS trg_mfq_source_quality_audits_append_only ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_source_quality_audits_append_only
BEFORE UPDATE OR DELETE ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_quality_audit_mutation();

ALTER TABLE mfq.source_quality_audits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_quality_audits FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_quality_audits TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_quality_audit() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_quality_audit_mutation() FROM PUBLIC, anon, authenticated;

-- A control source needs collection + QC-validation permission, not blanket
-- permission to train models, generate predictions, or redistribute its data.
CREATE OR REPLACE VIEW mfq.quality_control_eligible_sources
WITH (security_invoker = true)
AS
SELECT
  s.source_id,
  s.source_name,
  s.enabled,
  s.source_role,
  s.upstream_owner_id,
  r.review_id AS rights_review_id,
  r.reviewed_at_utc AS rights_reviewed_at_utc,
  r.basis_url AS rights_basis_url
FROM mfq.research_sources s
JOIN mfq.source_rights_current r ON r.source_id = s.source_id
WHERE s.enabled IS TRUE
  AND s.source_role IN ('control', 'both')
  AND s.upstream_owner_id IS NOT NULL
  AND r.rights_review_status = 'approved'
  AND r.permitted_use_scopes @> ARRAY['collection', 'quality_validation']::text[];

REVOKE ALL ON TABLE mfq.quality_control_eligible_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.quality_control_eligible_sources TO service_role;

-- Current operational views are retained for service-side inspection. Historical
-- prediction reads use the as-of RPCs below so later audits cannot leak backward.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  h.sport, h.competition, h.season, h.match_id, h.match_date,
  h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
  h.stats, h.lineup_context,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  h.collected_at_utc AS latest_collected_at_utc,
  h.canonical_event_key, h.canonical_entity_key,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.entity_match_history h
JOIN mfq.research_sources s
  ON s.source_id = h.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = h.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL;

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Point-in-time participant RPC: QC must have passed before the target kickoff
-- and remain unexpired at that kickoff. A later audit cannot leak into a backtest.
DROP FUNCTION IF EXISTS public.mfq_verified_history(text, date);
CREATE FUNCTION public.mfq_verified_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor history'
      USING ERRCODE = '42501';
  END IF;
  IF NULLIF(btrim(p_sport), '') IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
    h.stats, h.lineup_context,
    NULL::bigint, ARRAY[]::text[],
    h.collected_at_utc, h.canonical_event_key, h.canonical_entity_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources s
    ON s.source_id = h.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
      AND control_rights.upstream_owner_id = a.control_upstream_owner_id
    WHERE a.primary_source_id = h.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
      AND a.control_upstream_owner_id <> s.upstream_owner_id
      AND a.sport = h.sport
      AND a.competition_scope IN (h.competition, '*')
      AND a.field_group = 'participant_history'
      AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_as_of_utc
      AND a.expires_at_utc > p_as_of_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE h.sport = upper(btrim(p_sport))
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  TO service_role;

-- Point-in-time target facts and post-event labels use one primary source plus
-- a separate QC audit; the control source is never returned as a model feature.
DROP FUNCTION IF EXISTS public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[]);
CREATE FUNCTION public.mfq_verified_event_facts(
  p_sport text,
  p_canonical_event_key text,
  p_before_utc timestamptz,
  p_after_utc timestamptz DEFAULT NULL,
  p_fact_types text[] DEFAULT NULL
)
RETURNS TABLE (
  fact_key text, sport text, competition text, event_name text, subject text,
  fact_type text, fact_value jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_observed_at_utc timestamptz, canonical_event_key text, canonical_fact_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor event facts'
      USING ERRCODE = '42501';
  END IF;
  IF NULLIF(btrim(p_sport), '') IS NULL
     OR NULLIF(btrim(p_canonical_event_key), '') IS NULL
     OR p_before_utc IS NULL THEN
    RAISE EXCEPTION 'sport, canonical event key and before timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_after_utc IS NOT NULL AND p_after_utc >= p_before_utc THEN
    RAISE EXCEPTION 'after timestamp must be earlier than before timestamp'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT DISTINCT ON (o.canonical_fact_key)
    md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)),
    o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
    NULL::bigint, ARRAY[]::text[],
    o.observed_at_utc, o.canonical_event_key, o.canonical_fact_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.research_observations o
  JOIN mfq.research_sources s
    ON s.source_id = o.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
      AND control_rights.upstream_owner_id = a.control_upstream_owner_id
    WHERE a.primary_source_id = o.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
      AND a.control_upstream_owner_id <> s.upstream_owner_id
      AND a.sport = o.sport
      AND a.competition_scope IN (o.competition, '*')
      AND a.field_group = 'event_facts'
      AND a.scope_start_utc <= o.observed_at_utc
      AND a.scope_end_utc >= o.observed_at_utc
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_before_utc
      AND a.expires_at_utc > p_before_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE o.sport = upper(btrim(p_sport))
    AND o.canonical_event_key = p_canonical_event_key
    AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
    AND o.observed_at_utc < p_before_utc
    AND (p_after_utc IS NULL OR o.observed_at_utc >= p_after_utc)
    AND (p_fact_types IS NULL OR o.fact_type = ANY(p_fact_types))
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.research_observations other_o
      JOIN mfq.research_sources other_s
        ON other_s.source_id = other_o.source_id
       AND other_s.enabled IS TRUE
       AND other_s.source_role IN ('primary', 'both')
      JOIN mfq.prediction_eligible_sources other_rights
        ON other_rights.source_id = other_s.source_id
      WHERE other_o.canonical_event_key = o.canonical_event_key
        AND other_o.canonical_fact_key = o.canonical_fact_key
        AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
    )
  ORDER BY o.canonical_fact_key, o.observed_at_utc DESC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;

COMMENT ON TABLE mfq.source_quality_audits IS
'Append-only independent QC evidence for rights-approved primary feeds. Does not grant rights or promote sources.';
COMMENT ON VIEW mfq.quality_control_eligible_sources IS
'Control sources approved only for collection and quality_validation; not automatically eligible as model features.';


-- Score-only football history remains a separate, non-feature dataset. It uses
-- the same primary/QC provenance and as-of cutoff, but never supplies missing
-- sport-specific model statistics.
DROP FUNCTION IF EXISTS public.mfq_verified_score_history(text, date, text[]);
CREATE FUNCTION public.mfq_verified_score_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz,
  p_entity_keys text[] DEFAULT NULL
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor score history'
      USING ERRCODE = '42501';
  END IF;
  IF p_sport IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_entity_keys IS NOT NULL AND cardinality(p_entity_keys) = 0 THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN CASE
          WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
          WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
          ELSE 'L'
        END
      ELSE CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
    END,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
      ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
    END,
    jsonb_build_object(
      'data_scope', 'verified_final_score_only',
      'xg_available', false,
      'shots_available', false,
      'player_metrics_available', false
    ),
    jsonb_build_object(
      'home_away', CASE
        WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
          THEN 'home' ELSE 'away' END,
      'lineups_verified', false
    ),
    NULL::bigint, ARRAY[]::text[],
    f.latest_observed_at_utc, h.canonical_event_key, h.canonical_entity_key,
    f.primary_source_id, f.primary_upstream_owner_id, f.primary_rights_approved,
    f.control_source_id, f.control_upstream_owner_id, f.control_rights_approved,
    f.qc_audit_id, f.qc_status, f.qc_checked_at_utc, f.qc_expires_at_utc,
    f.qc_policy_version, f.qc_threshold_policy, f.qc_sample_size, f.qc_match_count,
    f.qc_discrepancy_count, f.qc_unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources source
    ON source.source_id = h.source_id
   AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
   AND source.enabled IS TRUE
   AND source.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = source.source_id
    AND primary_rights.upstream_owner_id = source.upstream_owner_id
  CROSS JOIN LATERAL public.mfq_verified_event_facts(
    upper(btrim(p_sport)), h.canonical_event_key, p_as_of_utc, NULL,
    ARRAY['final_score_after_90']::text[]
  ) f
  CROSS JOIN LATERAL (
    SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
  ) event_parts
  WHERE h.sport = upper(btrim(p_sport))
    AND h.sport = 'FOOTBALL'
    AND h.entity_type = 'team'
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND f.canonical_event_key = h.canonical_event_key
    AND f.fact_type = 'final_score_after_90'
    AND f.primary_source_id = h.source_id
    AND (p_entity_keys IS NULL OR h.canonical_entity_key = ANY(p_entity_keys))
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
    )
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  TO service_role;
COMMENT ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[]) IS
'Server-only score-only history reader using one rights-approved primary source, independent QC valid at the requested as-of timestamp, and no raw-data fallback. Score-only rows never satisfy detailed model-statistics requirements.';


-- Archive RPC now accepts primary feature sources; the database trigger
-- validates every independent QC audit reference before persistence.
CREATE OR REPLACE FUNCTION public.mfq_archive_rpc(p_action text, p_payload jsonb DEFAULT '{}'::jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'mfq'
AS $function$
DECLARE
    v_id uuid;
    v_prediction_id uuid;
    v_event_id text;
    v_sport text;
    v_market text;
    v_model_name text;
    v_model_version text;
    v_kickoff timestamptz;
    v_prediction_time timestamptz;
    v_captured timestamptz;
    v_settled timestamptz;
    v_probabilities jsonb;
    v_odds jsonb;
    v_sources jsonb;
    v_actual text;
    v_source_count integer;
    v_distinct_domains integer;
    v_total numeric;
    v_bad integer;
BEGIN
    IF p_payload IS NULL OR jsonb_typeof(p_payload) <> 'object' THEN
        RAISE EXCEPTION 'payload must be a JSON object' USING ERRCODE = '22023';
    END IF;

    IF p_action = 'health' THEN
        RETURN jsonb_build_object(
            'ok', true, 'archive', 'mfq', 'storage', 'supabase-postgres',
            'append_only', true,
            'predictions', (SELECT count(*) FROM mfq.predictions),
            'odds_snapshots', (SELECT count(*) FROM mfq.odds_snapshots),
            'settlements', (SELECT count(*) FROM mfq.settlements)
        );
    ELSIF p_action = 'prediction' THEN
        v_event_id := nullif(btrim(p_payload->>'event_id'), '');
        v_sport := upper(nullif(btrim(p_payload->>'sport'), ''));
        v_market := nullif(btrim(p_payload->>'market'), '');
        v_model_name := nullif(btrim(p_payload->>'model_name'), '');
        v_model_version := nullif(btrim(p_payload->>'model_version'), '');
        v_kickoff := (p_payload->>'kickoff_utc')::timestamptz;
        v_prediction_time := (p_payload->>'prediction_time_utc')::timestamptz;
        v_probabilities := p_payload->'probabilities';
        v_sources := p_payload->'data_sources';
        IF v_event_id IS NULL OR v_market IS NULL OR v_model_name IS NULL OR v_model_version IS NULL THEN
            RAISE EXCEPTION 'required prediction fields are missing' USING ERRCODE = '22023';
        END IF;
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
            RAISE EXCEPTION 'unsupported sport' USING ERRCODE = '22023';
        END IF;
        IF v_kickoff IS NULL OR v_prediction_time IS NULL OR v_prediction_time >= v_kickoff
           OR clock_timestamp() >= v_kickoff OR v_prediction_time > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'prediction must be archived before kickoff with a valid timestamp' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_probabilities) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'probabilities must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_probabilities);
        IF v_bad < 2 OR v_bad > 10 THEN
            RAISE EXCEPTION 'probabilities must contain 2 to 10 outcomes' USING ERRCODE = '22023';
        END IF;
        SELECT sum(value::numeric) INTO v_total FROM jsonb_each_text(v_probabilities);
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities)
         WHERE key = '' OR value::numeric < 0 OR value::numeric > 1;
        IF v_bad > 0 OR abs(v_total - 1) > 0.000001 THEN
            RAISE EXCEPTION 'probabilities must be in [0,1] and sum to 1' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_sources) <> 'array' OR jsonb_array_length(v_sources) < 1
           OR jsonb_array_length(v_sources) > 20 THEN
            RAISE EXCEPTION 'at least one rights-approved primary source with QC audit evidence is required' USING ERRCODE = '22023';
        END IF;
        SELECT count(*), count(DISTINCT lower(substring(item->>'url' from '^https://([^/:?#]+)')))
          INTO v_source_count, v_distinct_domains
          FROM jsonb_array_elements(v_sources) item
         WHERE item->>'rights_verified' = 'true'
           AND (item->>'name') IS NOT NULL
           AND (item->>'captured_at_utc')::timestamptz <= v_prediction_time
           AND (item->>'url') ~ '^https://[^/]+';
        IF v_source_count <> jsonb_array_length(v_sources) THEN
            RAISE EXCEPTION 'sources need server-validated rights and pre-prediction timestamps' USING ERRCODE = '22023';
        END IF;
        IF p_payload ? 'feature_snapshot_sha256'
           AND p_payload->>'feature_snapshot_sha256' IS NOT NULL
           AND p_payload->>'feature_snapshot_sha256' !~ '^[0-9a-fA-F]{64}$' THEN
            RAISE EXCEPTION 'feature snapshot hash must be SHA-256 hex' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.predictions (
            event_id,sport,market,kickoff_utc,prediction_time_utc,probabilities,
            model_name,model_version,data_sources,feature_snapshot_sha256,notes
        ) VALUES (
            v_event_id,v_sport,v_market,v_kickoff,v_prediction_time,v_probabilities,
            v_model_name,v_model_version,v_sources,
            nullif(p_payload->>'feature_snapshot_sha256',''),coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT DO NOTHING RETURNING prediction_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT prediction_id INTO v_id FROM mfq.predictions
             WHERE event_id=v_event_id AND market=v_market
               AND model_name=v_model_name AND model_version=v_model_version;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'prediction_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'prediction_id',v_id);

    ELSIF p_action = 'odds' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_captured := (p_payload->>'captured_at_utc')::timestamptz;
        v_odds := p_payload->'odds';
        IF v_prediction_id IS NULL OR nullif(btrim(p_payload->>'bookmaker'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required odds snapshot fields are missing' USING ERRCODE = '22023';
        END IF;
        IF (p_payload->>'idempotency_key') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'valid idempotency_key UUID is required' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_captured IS NULL OR v_captured >= v_kickoff OR clock_timestamp() >= v_kickoff
           OR v_captured > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'odds snapshot must be captured and archived before kickoff' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_odds) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'odds must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_odds);
        IF v_bad <> (SELECT count(*) FROM jsonb_object_keys(v_probabilities)) THEN
            RAISE EXCEPTION 'odds must include the complete outcome set' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities) p
          LEFT JOIN jsonb_each_text(v_odds) o ON o.key=p.key
         WHERE o.key IS NULL OR o.value::numeric <= 1;
        IF v_bad > 0 THEN RAISE EXCEPTION 'odds must match outcomes and be greater than 1' USING ERRCODE = '22023'; END IF;
        INSERT INTO mfq.odds_snapshots (
            prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            (p_payload->>'idempotency_key')::uuid
        ) ON CONFLICT DO NOTHING RETURNING odds_snapshot_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT odds_snapshot_id INTO v_id FROM mfq.odds_snapshots
             WHERE idempotency_key=(p_payload->>'idempotency_key')::uuid;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'odds_snapshot_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'odds_snapshot_id',v_id);

    ELSIF p_action = 'settlement' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_actual := nullif(btrim(p_payload->>'actual'),'');
        v_settled := (p_payload->>'settled_at_utc')::timestamptz;
        IF v_prediction_id IS NULL OR v_actual IS NULL
           OR nullif(btrim(p_payload->>'settlement_rule'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required settlement fields are missing' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_settled IS NULL OR v_settled < v_kickoff
           OR v_settled > clock_timestamp() + interval '30 seconds'
           OR clock_timestamp() < v_kickoff THEN
            RAISE EXCEPTION 'settlement must occur after kickoff' USING ERRCODE = '22023';
        END IF;
        IF NOT (v_probabilities ? v_actual) THEN
            RAISE EXCEPTION 'actual outcome is not in archived market outcomes' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.settlements (
            prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes
        ) VALUES (
            v_prediction_id,v_actual,left(p_payload->>'settlement_rule',500),v_settled,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT (prediction_id) DO NOTHING;
        GET DIAGNOSTICS v_bad = ROW_COUNT;
        RETURN jsonb_build_object('ok',true,'duplicate',v_bad=0,'prediction_id',v_prediction_id);
    ELSE
        RAISE EXCEPTION 'unsupported archive action' USING ERRCODE = '22023';
    END IF;
END;
$function$;



-- Replace the historical two-owner archive guard. The prediction snapshot
-- contains primary feature sources only; QC audit references are nested on
-- each primary source record and the control feed is never recorded as a feature.
CREATE OR REPLACE FUNCTION mfq.validate_prediction_archive_sources()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_total integer;
  v_unique_sources integer;
  v_source_id uuid;
  v_source_name text;
  v_source_url text;
  v_source_host text;
  v_base_host text;
  v_captured_at timestamptz;
  v_primary_owner uuid;
  v_audit_id uuid;
  v_audit_matches integer;
  v_seen_audit_ids uuid[] := ARRAY[]::uuid[];
BEGIN
  IF NEW.sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
    RAISE EXCEPTION 'unsupported Match-Factor archive sport' USING ERRCODE = '22023';
  END IF;
  IF jsonb_typeof(NEW.data_sources) IS DISTINCT FROM 'array' THEN
    RAISE EXCEPTION 'archive data_sources must be an array' USING ERRCODE = '22023';
  END IF;
  v_total := jsonb_array_length(NEW.data_sources);
  IF v_total < 1 OR v_total > 20 THEN
    RAISE EXCEPTION 'archive requires between one and twenty primary feature sources' USING ERRCODE = '22023';
  END IF;
  SELECT count(DISTINCT item->>'source_id') INTO v_unique_sources
  FROM jsonb_array_elements(NEW.data_sources) item;
  IF v_unique_sources <> v_total THEN
    RAISE EXCEPTION 'archive primary source IDs must be unique' USING ERRCODE = '22023';
  END IF;

  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_source_id := nullif(v_item->>'source_id','')::uuid;
    v_source_name := nullif(btrim(v_item->>'name'),'');
    v_source_url := nullif(btrim(v_item->>'url'),'');
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    IF v_source_id IS NULL OR v_source_name IS NULL OR v_source_url IS NULL
       OR v_captured_at IS NULL OR v_captured_at > NEW.prediction_time_utc
       OR v_item->>'rights_verified' IS DISTINCT FROM 'true' THEN
      RAISE EXCEPTION 'archive primary source record is incomplete or not pre-prediction'
        USING ERRCODE = '22023';
    END IF;
    IF v_source_url !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'archive primary source URL must use HTTPS' USING ERRCODE = '22023';
    END IF;

    SELECT eligible.upstream_owner_id, registry.base_url
      INTO v_primary_owner, v_base_host
    FROM mfq.prediction_eligible_sources eligible
    JOIN mfq.research_sources registry ON registry.source_id = eligible.source_id
    WHERE eligible.source_id = v_source_id
      AND eligible.source_name = v_source_name
      AND registry.source_role IN ('primary', 'both');
    IF NOT FOUND OR v_primary_owner IS NULL THEN
      RAISE EXCEPTION 'archive source is not an approved primary feature source'
        USING ERRCODE = '42501';
    END IF;

    IF v_base_host IS NULL OR v_base_host !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'registered primary source has no valid HTTPS base URL'
        USING ERRCODE = '42501';
    END IF;
    v_source_host := lower(substring(v_source_url FROM '^https://([^/:?#]+)'));
    v_base_host := lower(regexp_replace(substring(v_base_host FROM '^https://([^/:?#]+)'), '^www[.]', ''));
    IF v_source_host <> v_base_host AND v_source_host NOT LIKE '%.' || v_base_host THEN
      RAISE EXCEPTION 'archive URL does not match the registered primary source'
        USING ERRCODE = '42501';
    END IF;

    IF jsonb_typeof(v_item->'qc_audits') IS DISTINCT FROM 'array'
       OR jsonb_array_length(v_item->'qc_audits') < 1
       OR jsonb_array_length(v_item->'qc_audits') > 20 THEN
      RAISE EXCEPTION 'each primary source requires one or more QC audit references'
        USING ERRCODE = '22023';
    END IF;

    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      IF v_audit_id IS NULL
         OR nullif(btrim(v_audit->>'field_group'),'') IS NULL
         OR nullif(btrim(v_audit->>'competition'),'') IS NULL
         OR nullif(btrim(v_audit->>'policy_version'),'') IS NULL
         OR v_audit_id = ANY(v_seen_audit_ids) THEN
        RAISE EXCEPTION 'QC audit references must be complete and unique'
          USING ERRCODE = '22023';
      END IF;
      v_seen_audit_ids := array_append(v_seen_audit_ids, v_audit_id);

      SELECT count(*) INTO v_audit_matches
      FROM mfq.source_quality_audits audit
      JOIN mfq.quality_control_eligible_sources control_eligible
        ON control_eligible.source_id = audit.control_source_id
       AND control_eligible.upstream_owner_id = audit.control_upstream_owner_id
      WHERE audit.audit_id = v_audit_id
        AND audit.primary_source_id = v_source_id
        AND audit.primary_upstream_owner_id = v_primary_owner
        AND audit.sport = NEW.sport
        AND audit.competition_scope IN (v_audit->>'competition', '*')
        AND audit.field_group = v_audit->>'field_group'
        AND audit.policy_version = v_audit->>'policy_version'
        AND audit.scope_start_utc <= v_captured_at
        AND audit.scope_end_utc >= v_captured_at
        AND audit.status = 'pass'
        AND audit.unresolved_material_discrepancies = 0
        AND audit.checked_at_utc <= NEW.prediction_time_utc
        AND audit.expires_at_utc > NEW.prediction_time_utc
        AND audit.control_upstream_owner_id <> v_primary_owner;
      IF v_audit_matches <> 1 THEN
        RAISE EXCEPTION 'archive QC audit is missing, stale, failed, unlicensed or not independent'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.validate_prediction_archive_sources() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.validate_prediction_archive_sources() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_two_owner_sources ON mfq.predictions;
DROP TRIGGER IF EXISTS trg_mfq_archive_primary_qc_sources ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_primary_qc_sources
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.validate_prediction_archive_sources();



-- 20261205244000_mfq_scoped_source_role_assignments.sql
-- Enforce exactly one active primary and one active control assignment
-- per sport / competition / field-group / time scope.
-- Forward-only; no source is assigned or approved by this migration.

CREATE TABLE IF NOT EXISTS mfq.source_role_assignments (
  assignment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sport text NOT NULL CHECK (sport = upper(sport)),
  competition_scope text NOT NULL CHECK (length(btrim(competition_scope)) > 0),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  assignment_role text NOT NULL CHECK (assignment_role IN ('primary', 'control')),
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  valid_from_utc timestamptz NOT NULL,
  valid_to_utc timestamptz,
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_role_assignment_period CHECK (
    valid_to_utc IS NULL OR valid_to_utc > valid_from_utc
  )
);

-- Assignment rows remain immutable. A one-way, server-timestamped closure
-- event ends an assignment without rewriting its history and permits a later
-- non-overlapping assignment.
CREATE TABLE IF NOT EXISTS mfq.source_role_assignment_closures (
  closure_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id uuid NOT NULL UNIQUE
    REFERENCES mfq.source_role_assignments(assignment_id) ON DELETE RESTRICT,
  closed_at_utc timestamptz NOT NULL,
  reason text NOT NULL CHECK (length(btrim(reason)) > 0),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE OR REPLACE FUNCTION mfq.validate_source_role_assignment_closure()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_valid_from timestamptz;
  v_valid_to timestamptz;
BEGIN
  NEW.closed_at_utc := clock_timestamp();
  NEW.created_at_utc := NEW.closed_at_utc;

  SELECT valid_from_utc, valid_to_utc
    INTO v_valid_from, v_valid_to
  FROM mfq.source_role_assignments
  WHERE assignment_id = NEW.assignment_id;

  IF NOT FOUND OR NEW.closed_at_utc <= v_valid_from
     OR (v_valid_to IS NOT NULL AND NEW.closed_at_utc >= v_valid_to) THEN
    RAISE EXCEPTION 'assignment closure must fall inside an active assignment period'
      USING ERRCODE = '22023';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_role_assignment_closure_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'assignment closure history is append-only'
    USING ERRCODE = '55000';
END;
$function$;

CREATE TRIGGER trg_mfq_validate_source_role_assignment_closure
BEFORE INSERT ON mfq.source_role_assignment_closures
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_role_assignment_closure();

CREATE TRIGGER trg_mfq_source_role_assignment_closures_append_only
BEFORE UPDATE OR DELETE ON mfq.source_role_assignment_closures
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_role_assignment_closure_mutation();

ALTER TABLE mfq.source_role_assignment_closures ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_role_assignment_closures FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_role_assignment_closures TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_role_assignment_closure() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_role_assignment_closure_mutation() FROM PUBLIC, anon, authenticated;

CREATE INDEX IF NOT EXISTS source_role_assignments_scope_lookup_idx
  ON mfq.source_role_assignments
    (sport, competition_scope, field_group, assignment_role, valid_from_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_source_role_assignment()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_owner uuid;
  v_role text;
  v_enabled boolean;
  v_review_id bigint;
  v_status text;
  v_scopes text[];
BEGIN
  -- Serialize all role changes for this sport/field group. This also closes
  -- wildcard-vs-specific and Primary-vs-Control concurrent assignment races.
  PERFORM pg_advisory_xact_lock(hashtext(concat_ws('|', NEW.sport, NEW.field_group)));

  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_owner, v_role, v_enabled, v_review_id, v_status, v_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.source_id;

  IF NOT FOUND OR v_enabled IS DISTINCT FROM true
     OR v_owner IS DISTINCT FROM NEW.upstream_owner_id
     OR v_review_id IS DISTINCT FROM NEW.rights_review_id
     OR v_status IS DISTINCT FROM 'approved' THEN
    RAISE EXCEPTION 'source assignment requires an enabled source with current approved rights and matching owner'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.assignment_role = 'primary' THEN
    IF v_role NOT IN ('primary', 'both')
       OR NOT (coalesce(v_scopes, ARRAY[]::text[]) @> ARRAY[
         'collection', 'storage', 'model_training',
         'prediction_generation', 'public_output', 'commercial_use'
       ]::text[]) THEN
      RAISE EXCEPTION 'primary assignment lacks primary role or full prediction-use rights'
        USING ERRCODE = '42501';
    END IF;
  ELSE
    IF v_role NOT IN ('control', 'both')
       OR NOT (coalesce(v_scopes, ARRAY[]::text[]) @> ARRAY[
         'collection', 'quality_validation'
       ]::text[]) THEN
      RAISE EXCEPTION 'control assignment lacks independent QC role or quality-validation rights'
        USING ERRCODE = '42501';
    END IF;
  END IF;

  IF EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.sport = NEW.sport
      AND a.field_group = NEW.field_group
      AND a.assignment_role = NEW.assignment_role
      AND (a.competition_scope = NEW.competition_scope
           OR a.competition_scope = '*'
           OR NEW.competition_scope = '*')
      AND tstzrange(
            a.valid_from_utc,
            coalesce((SELECT c.closed_at_utc FROM mfq.source_role_assignment_closures c
                      WHERE c.assignment_id = a.assignment_id), a.valid_to_utc),
            '[)'
          ) && tstzrange(NEW.valid_from_utc, NEW.valid_to_utc, '[)')
  ) THEN
    RAISE EXCEPTION 'overlapping source-role assignment: only one primary and one control are allowed per scope'
      USING ERRCODE = '23505';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.sport = NEW.sport
      AND a.field_group = NEW.field_group
      AND (a.competition_scope = NEW.competition_scope
           OR a.competition_scope = '*'
           OR NEW.competition_scope = '*')
      AND tstzrange(
            a.valid_from_utc,
            coalesce((SELECT c.closed_at_utc FROM mfq.source_role_assignment_closures c
                      WHERE c.assignment_id = a.assignment_id), a.valid_to_utc),
            '[)'
          ) && tstzrange(NEW.valid_from_utc, NEW.valid_to_utc, '[)')
      AND a.assignment_role <> NEW.assignment_role
      AND a.upstream_owner_id = NEW.upstream_owner_id
  ) THEN
    RAISE EXCEPTION 'primary and control assignments must have independent upstream owners'
      USING ERRCODE = '23514';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_role_assignment_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'source-role assignment history is append-only; insert a superseding non-overlapping assignment'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_source_role_assignment ON mfq.source_role_assignments;
CREATE TRIGGER trg_mfq_validate_source_role_assignment
BEFORE INSERT ON mfq.source_role_assignments
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_role_assignment();

DROP TRIGGER IF EXISTS trg_mfq_source_role_assignments_append_only ON mfq.source_role_assignments;
CREATE TRIGGER trg_mfq_source_role_assignments_append_only
BEFORE UPDATE OR DELETE ON mfq.source_role_assignments
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_role_assignment_mutation();

ALTER TABLE mfq.source_role_assignments ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_role_assignments FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_role_assignments TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_role_assignment() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_role_assignment_mutation() FROM PUBLIC, anon, authenticated;

-- Every raw feature row must come from the assigned primary for its exact
-- sport / competition / field group / event-time scope.
CREATE OR REPLACE FUNCTION mfq.assert_assigned_primary_source()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_effective_at timestamptz;
  v_field_group text;
  v_owner uuid;
BEGIN
  IF TG_TABLE_NAME = 'entity_match_history' THEN
    v_effective_at := NEW.match_date::timestamp AT TIME ZONE 'UTC';
    v_field_group := 'participant_history';
  ELSIF TG_TABLE_NAME = 'research_observations' THEN
    v_effective_at := NEW.observed_at_utc;
    v_field_group := 'event_facts';
  ELSE
    RAISE EXCEPTION 'unsupported Match-Factor primary-ingestion table';
  END IF;

  SELECT upstream_owner_id INTO v_owner
  FROM mfq.research_sources
  WHERE source_id = NEW.source_id AND enabled IS TRUE;

  IF v_owner IS NULL OR NOT EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'primary'
      AND a.source_id = NEW.source_id
      AND a.upstream_owner_id = v_owner
      AND a.sport = upper(NEW.sport)
      AND a.competition_scope IN (NEW.competition, '*')
      AND a.field_group = v_field_group
      AND a.valid_from_utc <= v_effective_at
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc > v_effective_at)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc <= v_effective_at
      )
      AND EXISTS (
        SELECT 1
        FROM mfq.prediction_eligible_sources p
        JOIN mfq.source_rights_current r ON r.source_id = p.source_id
        WHERE p.source_id = a.source_id
          AND p.upstream_owner_id = a.upstream_owner_id
          AND r.review_id = a.rights_review_id
      )
  ) THEN
    RAISE EXCEPTION 'feature ingestion blocked: source is not the assigned primary for this sport, competition, field group and time'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_entity_history_assigned_primary ON mfq.entity_match_history;
CREATE TRIGGER trg_mfq_entity_history_assigned_primary
BEFORE INSERT ON mfq.entity_match_history
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_primary_source();

DROP TRIGGER IF EXISTS trg_mfq_observations_assigned_primary ON mfq.research_observations;
CREATE TRIGGER trg_mfq_observations_assigned_primary
BEFORE INSERT ON mfq.research_observations
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_primary_source();

-- A QC audit must cover the exact primary/control assignments for its entire
-- scope. Failed/warning audits remain visible as evidence but cannot qualify
-- rows; the verified RPCs continue to fail closed until a superseding pass audit.
CREATE OR REPLACE FUNCTION mfq.assert_assigned_sources_for_qc_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'primary'
      AND a.source_id = NEW.primary_source_id
      AND a.upstream_owner_id = NEW.primary_upstream_owner_id
      AND a.sport = NEW.sport
      AND a.competition_scope IN (NEW.competition_scope, '*')
      AND a.field_group = NEW.field_group
      AND a.valid_from_utc <= NEW.scope_start_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc >= NEW.scope_end_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc < NEW.scope_end_utc
      )
  ) THEN
    RAISE EXCEPTION 'QC audit primary is not assigned for the complete audit scope'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'control'
      AND a.source_id = NEW.control_source_id
      AND a.upstream_owner_id = NEW.control_upstream_owner_id
      AND a.sport = NEW.sport
      AND a.competition_scope IN (NEW.competition_scope, '*')
      AND a.field_group = NEW.field_group
      AND a.valid_from_utc <= NEW.scope_start_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc >= NEW.scope_end_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc < NEW.scope_end_utc
      )
  ) THEN
    RAISE EXCEPTION 'QC audit control is not assigned for the complete audit scope'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_assert_assigned_sources_for_qc_audit ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_assert_assigned_sources_for_qc_audit
BEFORE INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_sources_for_qc_audit();

REVOKE ALL ON FUNCTION mfq.assert_assigned_primary_source() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.assert_assigned_sources_for_qc_audit() FROM PUBLIC, anon, authenticated;



-- 20261205244500_mfq_enforce_scoped_assignments_on_archive.sql
-- Enforce the one-Primary + one-independent-Control contract at archive write time.
-- Control evidence is audit-only and is never included in the feature-source list.

CREATE OR REPLACE FUNCTION mfq.source_role_assignment_is_active(
  p_source_id uuid,
  p_owner_id uuid,
  p_sport text,
  p_competition text,
  p_field_group text,
  p_role text,
  p_at_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.source_id = p_source_id
      AND a.upstream_owner_id = p_owner_id
      AND a.sport = upper(p_sport)
      AND a.competition_scope IN (p_competition, '*')
      AND a.field_group = p_field_group
      AND a.assignment_role = p_role
      AND a.valid_from_utc <= p_at_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc > p_at_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id
          AND c.closed_at_utc <= p_at_utc
      )
      AND (
        (p_role = 'primary' AND EXISTS (
          SELECT 1 FROM mfq.prediction_eligible_sources e
          WHERE e.source_id = a.source_id
            AND e.upstream_owner_id = a.upstream_owner_id
            AND e.rights_review_id = a.rights_review_id
        ))
        OR
        (p_role = 'control' AND EXISTS (
          SELECT 1 FROM mfq.quality_control_eligible_sources e
          WHERE e.source_id = a.source_id
            AND e.upstream_owner_id = a.upstream_owner_id
            AND e.rights_review_id = a.rights_review_id
        ))
      )
  );
$function$;

REVOKE ALL ON FUNCTION mfq.source_role_assignment_is_active(uuid,uuid,text,text,text,text,timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.source_role_assignment_is_active(uuid,uuid,text,text,text,text,timestamptz)
  TO service_role;

CREATE OR REPLACE FUNCTION mfq.assert_archive_primary_qc_assignments()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_primary_id uuid;
  v_audit_id uuid;
  v_captured_at timestamptz;
  v_audit_row mfq.source_quality_audits%ROWTYPE;
BEGIN
  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_primary_id := nullif(v_item->>'source_id','')::uuid;
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      SELECT * INTO v_audit_row
      FROM mfq.source_quality_audits
      WHERE audit_id = v_audit_id;
      IF NOT FOUND OR v_audit_row.primary_source_id <> v_primary_id
         OR v_audit_row.sport <> NEW.sport
         OR v_audit_row.field_group <> v_audit->>'field_group'
         OR v_audit_row.competition_scope NOT IN (v_audit->>'competition', '*') THEN
        RAISE EXCEPTION 'archive QC audit does not match the primary source and declared scope'
          USING ERRCODE = '42501';
      END IF;
      IF NOT mfq.source_role_assignment_is_active(
        v_primary_id, v_audit_row.primary_upstream_owner_id,
        NEW.sport, v_audit->>'competition', v_audit->>'field_group',
        'primary', v_captured_at
      ) THEN
        RAISE EXCEPTION 'archive feature source is not the assigned Primary for its exact scope'
          USING ERRCODE = '42501';
      END IF;
      IF NOT mfq.source_role_assignment_is_active(
        v_audit_row.control_source_id, v_audit_row.control_upstream_owner_id,
        NEW.sport, v_audit_row.competition_scope, v_audit_row.field_group,
        'control', v_audit_row.scope_start_utc
      ) OR NOT mfq.source_role_assignment_is_active(
        v_audit_row.control_source_id, v_audit_row.control_upstream_owner_id,
        NEW.sport, v_audit_row.competition_scope, v_audit_row.field_group,
        'control', v_audit_row.scope_end_utc - interval '1 microsecond'
      ) THEN
        RAISE EXCEPTION 'archive QC evidence is not backed by the assigned independent Control for the complete scope'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.assert_archive_primary_qc_assignments() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.assert_archive_primary_qc_assignments() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_assigned_primary_qc ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_assigned_primary_qc
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.assert_archive_primary_qc_assignments();



-- 20261205244600_mfq_gate_verified_views_on_assignments.sql
-- Rebuild verified views so legacy rows without scoped assignments fail closed.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  h.sport, h.competition, h.season, h.match_id, h.match_date,
  h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
  h.stats, h.lineup_context,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  h.collected_at_utc AS latest_collected_at_utc,
  h.canonical_event_key, h.canonical_entity_key,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.entity_match_history h
JOIN mfq.research_sources s
  ON s.source_id = h.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a

  WHERE a.primary_source_id = h.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    -- status is checked after selecting the latest applicable audit
    AND a.checked_at_utc <= clock_timestamp()
    -- expiry is checked after selecting the latest applicable audit
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC')
  AND q.status = 'pass'
    AND q.control_upstream_owner_id <> s.upstream_owner_id
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_start_utc)
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_end_utc - interval '1 microsecond')
  AND q.unresolved_material_discrepancies = 0
  AND q.expires_at_utc > clock_timestamp();

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a

  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    -- status is checked after selecting the latest applicable audit
    AND a.checked_at_utc <= clock_timestamp()
    -- expiry is checked after selecting the latest applicable audit
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Reassert assignment gating on event-fact verified view.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a

  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    -- status is checked after selecting the latest applicable audit
    AND a.checked_at_utc <= clock_timestamp()
    -- expiry is checked after selecting the latest applicable audit
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,o.sport,o.competition,'event_facts','primary',o.observed_at_utc)
  AND q.status = 'pass'
    AND q.control_upstream_owner_id <> s.upstream_owner_id
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_start_utc)
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_end_utc - interval '1 microsecond')
  AND q.unresolved_material_discrepancies = 0
  AND q.expires_at_utc > clock_timestamp()
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
  );
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Point-in-time RPCs must enforce the same assignment ledger as the views.
CREATE OR REPLACE FUNCTION public.mfq_verified_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor history'
      USING ERRCODE = '42501';
  END IF;
  IF NULLIF(btrim(p_sport), '') IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
    h.stats, h.lineup_context,
    NULL::bigint, ARRAY[]::text[],
    h.collected_at_utc, h.canonical_event_key, h.canonical_entity_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources s
    ON s.source_id = h.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a

    WHERE a.primary_source_id = h.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
        AND a.sport = h.sport
      AND a.competition_scope IN (h.competition, '*')
      AND a.field_group = 'participant_history'
      AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
      -- status is checked after selecting the latest applicable audit
            AND a.checked_at_utc <= p_as_of_utc
      -- expiry is checked after selecting the latest applicable audit
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE h.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC')
    AND q.status = 'pass'
    AND q.control_upstream_owner_id <> s.upstream_owner_id
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_start_utc)
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_end_utc - interval '1 microsecond')
    AND q.unresolved_material_discrepancies = 0
    AND q.expires_at_utc > p_as_of_utc
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_history(text,date,timestamptz) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text,date,timestamptz) TO service_role;
CREATE OR REPLACE FUNCTION public.mfq_verified_event_facts(
  p_sport text,
  p_canonical_event_key text,
  p_before_utc timestamptz,
  p_after_utc timestamptz DEFAULT NULL,
  p_fact_types text[] DEFAULT NULL
)
RETURNS TABLE (
  fact_key text, sport text, competition text, event_name text, subject text,
  fact_type text, fact_value jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_observed_at_utc timestamptz, canonical_event_key text, canonical_fact_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor event facts'
      USING ERRCODE = '42501';
  END IF;
  IF NULLIF(btrim(p_sport), '') IS NULL
     OR NULLIF(btrim(p_canonical_event_key), '') IS NULL
     OR p_before_utc IS NULL THEN
    RAISE EXCEPTION 'sport, canonical event key and before timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_after_utc IS NOT NULL AND p_after_utc >= p_before_utc THEN
    RAISE EXCEPTION 'after timestamp must be earlier than before timestamp'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT DISTINCT ON (o.canonical_fact_key)
    md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)),
    o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
    NULL::bigint, ARRAY[]::text[],
    o.observed_at_utc, o.canonical_event_key, o.canonical_fact_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.research_observations o
  JOIN mfq.research_sources s
    ON s.source_id = o.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a

    WHERE a.primary_source_id = o.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
        AND a.sport = o.sport
      AND a.competition_scope IN (o.competition, '*')
      AND a.field_group = 'event_facts'
      AND a.scope_start_utc <= o.observed_at_utc
      AND a.scope_end_utc >= o.observed_at_utc
      -- status is checked after selecting the latest applicable audit
            AND a.checked_at_utc <= p_before_utc
      -- expiry is checked after selecting the latest applicable audit
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE o.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,o.sport,o.competition,'event_facts','primary',o.observed_at_utc)
    AND q.status = 'pass'
    AND q.control_upstream_owner_id <> s.upstream_owner_id
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_start_utc)
    AND mfq.source_role_assignment_is_active(q.control_source_id,q.control_upstream_owner_id,q.sport,q.competition_scope,q.field_group,'control',q.scope_end_utc - interval '1 microsecond')
    AND q.unresolved_material_discrepancies = 0
    AND q.expires_at_utc > p_before_utc
    AND o.canonical_event_key = p_canonical_event_key
    AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
    AND o.observed_at_utc < p_before_utc
    AND (p_after_utc IS NULL OR o.observed_at_utc >= p_after_utc)
    AND (p_fact_types IS NULL OR o.fact_type = ANY(p_fact_types))
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.research_observations other_o
      JOIN mfq.research_sources other_s
        ON other_s.source_id = other_o.source_id
       AND other_s.enabled IS TRUE
       AND other_s.source_role IN ('primary', 'both')
      JOIN mfq.prediction_eligible_sources other_rights
        ON other_rights.source_id = other_s.source_id
      WHERE other_o.canonical_event_key = o.canonical_event_key
        AND other_o.canonical_fact_key = o.canonical_fact_key
        AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
    )
  ORDER BY o.canonical_fact_key, o.observed_at_utc DESC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[]) TO service_role;
CREATE OR REPLACE FUNCTION public.mfq_verified_score_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz,
  p_entity_keys text[] DEFAULT NULL
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor score history'
      USING ERRCODE = '42501';
  END IF;
  IF p_sport IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_entity_keys IS NOT NULL AND cardinality(p_entity_keys) = 0 THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN CASE
          WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
          WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
          ELSE 'L'
        END
      ELSE CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
    END,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
      ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
    END,
    jsonb_build_object(
      'data_scope', 'verified_final_score_only',
      'xg_available', false,
      'shots_available', false,
      'player_metrics_available', false
    ),
    jsonb_build_object(
      'home_away', CASE
        WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
          THEN 'home' ELSE 'away' END,
      'lineups_verified', false
    ),
    NULL::bigint, ARRAY[]::text[],
    f.latest_observed_at_utc, h.canonical_event_key, h.canonical_entity_key,
    f.primary_source_id, f.primary_upstream_owner_id, f.primary_rights_approved,
    f.control_source_id, f.control_upstream_owner_id, f.control_rights_approved,
    f.qc_audit_id, f.qc_status, f.qc_checked_at_utc, f.qc_expires_at_utc,
    f.qc_policy_version, f.qc_threshold_policy, f.qc_sample_size, f.qc_match_count,
    f.qc_discrepancy_count, f.qc_unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources source
    ON source.source_id = h.source_id
   AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
   AND source.enabled IS TRUE
   AND source.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = source.source_id
    AND primary_rights.upstream_owner_id = source.upstream_owner_id
  CROSS JOIN LATERAL public.mfq_verified_event_facts(
    upper(btrim(p_sport)), h.canonical_event_key, p_as_of_utc, NULL,
    ARRAY['final_score_after_90']::text[]
  ) f
  CROSS JOIN LATERAL (
    SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
  ) event_parts
  WHERE h.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(source.source_id,source.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC')
    AND h.sport = 'FOOTBALL'
    AND h.entity_type = 'team'
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND f.canonical_event_key = h.canonical_event_key
    AND f.fact_type = 'final_score_after_90'
    AND f.primary_source_id = h.source_id
    AND (p_entity_keys IS NULL OR h.canonical_entity_key = ANY(p_entity_keys))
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
    )
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[]) TO service_role;

-- 20261205244700_mfq_qc_quarantine_and_latest_audit_gate.sql
-- Append-only QC quarantine events. A later failing audit must supersede
-- an older pass; a passing replacement explicitly resolves open events.

CREATE TABLE IF NOT EXISTS mfq.source_qc_quarantine_events (
  event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  audit_id uuid NOT NULL REFERENCES mfq.source_quality_audits(audit_id) ON DELETE RESTRICT,
  resolves_event_id uuid REFERENCES mfq.source_qc_quarantine_events(event_id) ON DELETE RESTRICT,
  event_type text NOT NULL CHECK (event_type IN ('opened', 'resolved')),
  primary_source_id uuid NOT NULL,
  control_source_id uuid NOT NULL,
  sport text NOT NULL,
  competition_scope text NOT NULL,
  field_group text NOT NULL,
  scope_start_utc timestamptz NOT NULL,
  scope_end_utc timestamptz NOT NULL,
  reason text NOT NULL,
  discrepancy_refs jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(discrepancy_refs) = 'array'),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_qc_quarantine_resolution_reference CHECK (
    (event_type = 'opened' AND resolves_event_id IS NULL)
    OR (event_type = 'resolved' AND resolves_event_id IS NOT NULL)
  )
);

CREATE INDEX IF NOT EXISTS source_qc_quarantine_scope_idx
  ON mfq.source_qc_quarantine_events
    (primary_source_id, sport, competition_scope, field_group, scope_start_utc, scope_end_utc, created_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.record_source_qc_quarantine_event()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_open record;
  v_reason text;
BEGIN
  IF NEW.status <> 'pass' OR NEW.unresolved_material_discrepancies > 0 THEN
    v_reason := format(
      'QC audit status=%s; unresolved_material_discrepancies=%s; discrepancy_count=%s; sample_size=%s',
      NEW.status, NEW.unresolved_material_discrepancies, NEW.discrepancy_count, NEW.sample_size
    );
    INSERT INTO mfq.source_qc_quarantine_events (
      audit_id, event_type, primary_source_id, control_source_id, sport,
      competition_scope, field_group, scope_start_utc, scope_end_utc,
      reason, discrepancy_refs
    ) VALUES (
      NEW.audit_id, 'opened', NEW.primary_source_id, NEW.control_source_id,
      NEW.sport, NEW.competition_scope, NEW.field_group,
      NEW.scope_start_utc, NEW.scope_end_utc, v_reason, NEW.discrepancy_refs
    );
  ELSE
    FOR v_open IN
      SELECT opened.event_id
      FROM mfq.source_qc_quarantine_events opened
      WHERE opened.event_type = 'opened'
        AND opened.primary_source_id = NEW.primary_source_id
        AND opened.sport = NEW.sport
        AND opened.competition_scope = NEW.competition_scope
        AND opened.field_group = NEW.field_group
        AND opened.scope_start_utc = NEW.scope_start_utc
        AND opened.scope_end_utc = NEW.scope_end_utc
        AND NOT EXISTS (
          SELECT 1
          FROM mfq.source_qc_quarantine_events resolved
          WHERE resolved.event_type = 'resolved'
            AND resolved.resolves_event_id = opened.event_id
        )
    LOOP
      INSERT INTO mfq.source_qc_quarantine_events (
        audit_id, resolves_event_id, event_type, primary_source_id,
        control_source_id, sport, competition_scope, field_group,
        scope_start_utc, scope_end_utc, reason, discrepancy_refs
      ) VALUES (
        NEW.audit_id, v_open.event_id, 'resolved', NEW.primary_source_id,
        NEW.control_source_id, NEW.sport, NEW.competition_scope,
        NEW.field_group, NEW.scope_start_utc, NEW.scope_end_utc,
        'Superseded by a passing QC audit with zero unresolved material discrepancies.',
        NEW.discrepancy_refs
      );
    END LOOP;
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_qc_quarantine_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'QC quarantine history is append-only'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_record_source_qc_quarantine ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_record_source_qc_quarantine
AFTER INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.record_source_qc_quarantine_event();

DROP TRIGGER IF EXISTS trg_mfq_source_qc_quarantine_append_only ON mfq.source_qc_quarantine_events;
CREATE TRIGGER trg_mfq_source_qc_quarantine_append_only
BEFORE UPDATE OR DELETE ON mfq.source_qc_quarantine_events
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_qc_quarantine_mutation();

ALTER TABLE mfq.source_qc_quarantine_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_qc_quarantine_events FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_qc_quarantine_events TO service_role;
REVOKE ALL ON FUNCTION mfq.record_source_qc_quarantine_event() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_qc_quarantine_mutation() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE VIEW mfq.source_qc_quarantine_current
WITH (security_invoker = true)
AS
SELECT
  latest.event_id,
  latest.audit_id,
  latest.primary_source_id,
  latest.control_source_id,
  latest.sport,
  latest.competition_scope,
  latest.field_group,
  latest.scope_start_utc,
  latest.scope_end_utc,
  latest.reason,
  latest.discrepancy_refs,
  latest.created_at_utc
FROM (
  SELECT DISTINCT ON (e.primary_source_id, e.sport, e.competition_scope,
                      e.field_group, e.scope_start_utc, e.scope_end_utc)
    e.*
  FROM mfq.source_qc_quarantine_events e
  ORDER BY e.primary_source_id, e.sport, e.competition_scope,
           e.field_group, e.scope_start_utc, e.scope_end_utc,
           e.created_at_utc DESC, e.event_id DESC
) latest
WHERE latest.event_type = 'opened';

REVOKE ALL ON TABLE mfq.source_qc_quarantine_current FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.source_qc_quarantine_current TO service_role;

-- A referenced pass audit is not usable if a later applicable audit
-- (including warning/fail) existed by the prediction cutoff.
CREATE OR REPLACE FUNCTION mfq.assert_archive_latest_qc_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_primary_id uuid;
  v_audit_id uuid;
  v_captured_at timestamptz;
  v_audit_row mfq.source_quality_audits%ROWTYPE;
BEGIN
  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_primary_id := nullif(v_item->>'source_id','')::uuid;
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      SELECT * INTO v_audit_row
      FROM mfq.source_quality_audits
      WHERE audit_id = v_audit_id;
      IF NOT FOUND THEN
        RAISE EXCEPTION 'archive references an unknown QC audit'
          USING ERRCODE = '42501';
      END IF;
      IF EXISTS (
        SELECT 1
        FROM mfq.source_quality_audits newer
        WHERE newer.primary_source_id = v_primary_id
          AND newer.sport = v_audit_row.sport
          AND newer.field_group = v_audit_row.field_group
          AND newer.competition_scope IN (v_audit->>'competition', '*')
          AND newer.scope_start_utc <= v_captured_at
          AND newer.scope_end_utc >= v_captured_at
          AND newer.checked_at_utc > v_audit_row.checked_at_utc
          AND newer.checked_at_utc <= NEW.prediction_time_utc
      ) THEN
        RAISE EXCEPTION 'archive references a stale QC audit superseded before the prediction cutoff'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.assert_archive_latest_qc_audit() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.assert_archive_latest_qc_audit() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_latest_qc_audit ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_latest_qc_audit
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.assert_archive_latest_qc_audit();

ROLLBACK;
