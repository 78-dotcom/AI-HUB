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
