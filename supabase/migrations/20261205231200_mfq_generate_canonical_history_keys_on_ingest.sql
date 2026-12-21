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
