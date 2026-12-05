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

