-- Conservative v1 canonical identity backfill.
-- Names are normalized only for case and whitespace. No fuzzy aliases are merged.
-- Event keys include sport, exact competition label, date and both participants.
-- MLB same-day duplicate fixtures with conflicting source match IDs remain unkeyed.
-- Player names with conflicting upstream player IDs remain unkeyed.

with normalized as (
  select
    h.history_id,
    upper(btrim(h.sport)) as sport_key,
    lower(regexp_replace(btrim(h.competition), '[[:space:]]+', ' ', 'g')) as competition_key,
    lower(regexp_replace(btrim(h.entity_name), '[[:space:]]+', ' ', 'g')) as entity_key,
    lower(regexp_replace(
      btrim(case when h.entity_type = 'team' then h.entity_name
                 when h.sport = 'TENNIS' then h.entity_name
                 else coalesce(h.stats->>'team_name', h.entity_name) end),
      '[[:space:]]+', ' ', 'g')) as participant_a,
    lower(regexp_replace(
      btrim(case when h.entity_type = 'team' then h.opponent_name
                 when h.sport = 'TENNIS' then h.opponent_name
                 else coalesce(h.stats->>'opponent_name', '') end),
      '[[:space:]]+', ' ', 'g')) as participant_b,
    h.entity_type,
    h.sport,
    h.competition,
    h.match_date
  from mfq.entity_match_history h
),
eligible as (
  select n.*,
    case when n.entity_type = 'team'
      or (n.entity_type = 'player' and n.sport = 'TENNIS')
      or (n.entity_type = 'player' and n.participant_a <> '' and n.participant_b <> '')
      then true else false end as event_eligible,
    not (
      n.entity_type = 'player'
      and exists (
        select 1
        from mfq.entity_match_history p
        where upper(btrim(p.sport)) = n.sport_key
          and p.entity_type = 'player'
          and lower(regexp_replace(btrim(p.entity_name), '[[:space:]]+', ' ', 'g')) = n.entity_key
        group by upper(btrim(p.sport)),
          lower(regexp_replace(btrim(p.entity_name), '[[:space:]]+', ' ', 'g'))
        having count(distinct nullif(p.stats->>'player_id', '')) > 1
      )
    ) as entity_unambiguous
  from normalized n
),
event_groups as (
  select
    sport_key, competition_key, match_date,
    least(participant_a, participant_b) as participant_low,
    greatest(participant_a, participant_b) as participant_high,
    count(distinct match_id) as distinct_match_ids
  from (
    select upper(btrim(sport)) sport_key,
      lower(regexp_replace(btrim(competition), '[[:space:]]+', ' ', 'g')) competition_key,
      match_date, match_id,
      lower(regexp_replace(btrim(case when entity_type='team' then entity_name
        when sport='TENNIS' then entity_name else coalesce(stats->>'team_name',entity_name) end),
        '[[:space:]]+',' ','g')) participant_a,
      lower(regexp_replace(btrim(case when entity_type='team' then opponent_name
        when sport='TENNIS' then opponent_name else coalesce(stats->>'opponent_name','') end),
        '[[:space:]]+',' ','g')) participant_b
    from mfq.entity_match_history
    where entity_type in ('team','player')
  ) e
  where participant_a <> '' and participant_b <> ''
  group by sport_key,competition_key,match_date,
    least(participant_a,participant_b),greatest(participant_a,participant_b)
)
update mfq.entity_match_history h
set
  canonical_entity_key = case
    when e.entity_unambiguous and e.entity_key <> ''
      then 'mfq:v1:entity:' || jsonb_build_array(e.sport_key,e.entity_type,e.entity_key)::text
    else h.canonical_entity_key end,
  canonical_event_key = case
    when e.event_eligible
      and e.competition_key <> ''
      and e.match_date is not null
      and e.participant_a <> ''
      and e.participant_b <> ''
      and e.participant_a <> e.participant_b
      and (
        e.sport <> 'MLB'
        or coalesce(g.distinct_match_ids,0) <= 1
      )
      then 'mfq:v1:event:' || jsonb_build_array(
        e.sport_key,e.competition_key,e.match_date::text,
        least(e.participant_a,e.participant_b),
        greatest(e.participant_a,e.participant_b)
      )::text
    else h.canonical_event_key end
from eligible e
left join event_groups g
  on g.sport_key=e.sport_key
 and g.competition_key=e.competition_key
 and g.match_date=e.match_date
 and g.participant_low=least(e.participant_a,e.participant_b)
 and g.participant_high=greatest(e.participant_a,e.participant_b)
where h.history_id=e.history_id
  and (h.canonical_entity_key is null or h.canonical_event_key is null);

create index if not exists idx_mfq_entity_history_canonical_lookup
  on mfq.entity_match_history (canonical_event_key, canonical_entity_key)
  where canonical_event_key is not null and canonical_entity_key is not null;

comment on index mfq.idx_mfq_entity_history_canonical_lookup is
'Supports conservative canonical event/entity history lookups; does not establish source independence.';
