-- Propagate an already-resolved team event key to player rows only when
-- the exact same source/event tuple has one unambiguous team key.
-- This preserves provider-local match IDs as aliases and never guesses a matchup.
create index if not exists idx_mfq_entity_history_source_event_link
  on mfq.entity_match_history
  (sport, competition, season, match_id, match_date, source_id, entity_type)
  where match_id is not null and source_id is not null;

create or replace function mfq.sync_player_event_keys_from_team_rows()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $function$
declare
  v_key_count integer := 0;
  v_event_key text;
begin
  -- MLB remains deliberately unkeyed until doubleheader-safe canonical
  -- reconciliation is implemented and independently reviewed.
  if new.sport = 'MLB'
     or new.source_id is null
     or new.match_id is null
     or new.match_date is null
     or new.competition is null
     or new.season is null then
    return new;
  end if;

  select count(distinct h.canonical_event_key), min(h.canonical_event_key)
    into v_key_count, v_event_key
  from mfq.entity_match_history h
  where h.sport = new.sport
    and h.competition = new.competition
    and h.season = new.season
    and h.match_id = new.match_id
    and h.match_date = new.match_date
    and h.source_id = new.source_id
    and h.entity_type = 'team'
    and h.canonical_event_key is not null;

  if new.entity_type = 'team' then
    if v_key_count = 1 then
      update mfq.entity_match_history p
      set canonical_event_key = v_event_key
      where p.sport = new.sport
        and p.competition = new.competition
        and p.season = new.season
        and p.match_id = new.match_id
        and p.match_date = new.match_date
        and p.source_id = new.source_id
        and p.entity_type = 'player'
        and p.canonical_event_key is distinct from v_event_key;
    elsif v_key_count > 1 then
      -- Conflicting team keys make the event ambiguous; clear player links.
      update mfq.entity_match_history p
      set canonical_event_key = null
      where p.sport = new.sport
        and p.competition = new.competition
        and p.season = new.season
        and p.match_id = new.match_id
        and p.match_date = new.match_date
        and p.source_id = new.source_id
        and p.entity_type = 'player'
        and p.canonical_event_key is not null;
    end if;
  elsif new.entity_type = 'player' and v_key_count = 1 then
    -- Handles player rows arriving after their team rows.
    update mfq.entity_match_history p
    set canonical_event_key = v_event_key
    where p.history_id = new.history_id
      and p.canonical_event_key is distinct from v_event_key;
  end if;

  return new;
end;
$function$;

revoke all on function mfq.sync_player_event_keys_from_team_rows()
  from public, anon, authenticated;
grant execute on function mfq.sync_player_event_keys_from_team_rows()
  to service_role;

drop trigger if exists trg_mfq_sync_player_event_keys_from_team_rows
  on mfq.entity_match_history;
create trigger trg_mfq_sync_player_event_keys_from_team_rows
after insert or update of sport, competition, season, match_id, match_date,
  source_id, entity_type, canonical_event_key
on mfq.entity_match_history
for each row
execute function mfq.sync_player_event_keys_from_team_rows();

comment on function mfq.sync_player_event_keys_from_team_rows() is
'Copies a unique canonical event key from team rows to player rows only when sport, competition, season, source, match_id and date match exactly. Conflicting team keys clear player links. MLB remains unkeyed pending doubleheader-safe reconciliation.';

-- Backfill existing player rows from their exact, unique team-event mapping.
with unique_team_keys as (
  select
    sport, competition, season, match_id, match_date, source_id,
    min(canonical_event_key) as event_key
  from mfq.entity_match_history
  where entity_type = 'team'
    and canonical_event_key is not null
    and match_id is not null
    and source_id is not null
  group by sport, competition, season, match_id, match_date, source_id
  having count(distinct canonical_event_key) = 1
)
update mfq.entity_match_history p
set canonical_event_key = t.event_key
from unique_team_keys t
where p.entity_type = 'player'
  and p.sport = t.sport
  and p.competition = t.competition
  and p.season = t.season
  and p.match_id = t.match_id
  and p.match_date = t.match_date
  and p.source_id = t.source_id
  and p.canonical_event_key is distinct from t.event_key
  and p.sport <> 'MLB';
