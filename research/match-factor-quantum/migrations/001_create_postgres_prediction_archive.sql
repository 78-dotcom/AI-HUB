-- Match-Factor prospective archive: PostgreSQL/Supabase schema.
-- Apply only to the dedicated Supabase project after reviewing this migration.
-- The service_role key must remain server-side; never expose it to clients.

create schema if not exists mfq;
revoke all on schema mfq from public, anon, authenticated;
grant usage on schema mfq to service_role;

create table if not exists mfq.predictions (
  prediction_id uuid primary key,
  event_id text not null,
  sport text not null check (sport = upper(sport)),
  market text not null,
  kickoff_utc timestamptz not null,
  prediction_time_utc timestamptz not null,
  probabilities jsonb not null,
  model_name text not null,
  model_version text not null,
  data_sources jsonb not null,
  feature_snapshot_sha256 text,
  notes text not null default '',
  created_at_utc timestamptz not null default clock_timestamp(),
  constraint prediction_time_before_kickoff check (prediction_time_utc < kickoff_utc),
  constraint probabilities_are_object check (jsonb_typeof(probabilities) = 'object'),
  constraint sources_are_nonempty_array check (
    jsonb_typeof(data_sources) = 'array' and jsonb_array_length(data_sources) > 0
  ),
  constraint unique_event_market_model unique(event_id, market, model_name, model_version)
);

create index if not exists idx_mfq_predictions_event_market_time
  on mfq.predictions(event_id, market, prediction_time_utc);

create table if not exists mfq.odds_snapshots (
  odds_snapshot_id uuid primary key,
  prediction_id uuid not null references mfq.predictions(prediction_id),
  bookmaker text not null,
  captured_at_utc timestamptz not null,
  odds jsonb not null,
  source_name text not null,
  source_url text not null default '',
  created_at_utc timestamptz not null default clock_timestamp(),
  constraint odds_are_object check (jsonb_typeof(odds) = 'object')
);

create index if not exists idx_mfq_odds_prediction_time
  on mfq.odds_snapshots(prediction_id, captured_at_utc);

create table if not exists mfq.settlements (
  prediction_id uuid primary key references mfq.predictions(prediction_id),
  actual text not null,
  settlement_rule text not null,
  settled_at_utc timestamptz not null,
  created_at_utc timestamptz not null default clock_timestamp(),
  source_name text not null,
  source_url text not null default '',
  notes text not null default ''
);

create or replace function mfq.validate_prediction_insert()
returns trigger language plpgsql set search_path = '' as $
declare
  p_sum numeric := 0;
  p_count integer := 0;
  item record;
  src jsonb;
  src_time timestamptz;
begin
  new.created_at_utc := clock_timestamp();
  if new.created_at_utc >= new.kickoff_utc then
    raise exception 'Backfilled predictions are prohibited: write must occur before kickoff';
  end if;
  if new.prediction_time_utc > clock_timestamp() + interval '30 seconds' then
    raise exception 'Prediction timestamp cannot be in the future';
  end if;
  for item in select key, value from jsonb_each(new.probabilities) loop
    if item.key = '' or jsonb_typeof(item.value) <> 'number' then
      raise exception 'Probability outcomes must have non-empty keys and numeric values';
    end if;
    if (item.value #>> '{}')::numeric < 0 or (item.value #>> '{}')::numeric > 1 then
      raise exception 'Probabilities must be in [0,1]';
    end if;
    p_sum := p_sum + (item.value #>> '{}')::numeric;
    p_count := p_count + 1;
  end loop;
  if p_count < 2 or abs(p_sum - 1) > 0.000001 then
    raise exception 'At least two probabilities must sum to 1 within 1e-6';
  end if;
  for src in select value from jsonb_array_elements(new.data_sources) loop
    if jsonb_typeof(src) <> 'object'
       or coalesce(src->>'name','') = ''
       or coalesce(src->>'captured_at_utc','') = ''
       or coalesce(src->'rights_verified', 'null'::jsonb) <> 'true'::jsonb then
      raise exception 'Each source requires name, captured_at_utc and rights_verified=true';
    end if;
    begin
      src_time := (src->>'captured_at_utc')::timestamptz;
    exception when others then
      raise exception 'Invalid source captured_at_utc';
    end;
    if src_time > new.prediction_time_utc then
      raise exception 'Source snapshot cannot be captured after prediction time';
    end if;
  end loop;
  return new;
end;
$$;

create or replace function mfq.validate_odds_insert()
returns trigger language plpgsql as $$
declare
  pred mfq.predictions%rowtype;
  item record;
  outcome_count integer := 0;
begin
  new.created_at_utc := clock_timestamp();
  select * into pred from mfq.predictions where prediction_id = new.prediction_id;
  if not found then raise exception 'Unknown prediction_id'; end if;
  if new.created_at_utc >= pred.kickoff_utc or new.captured_at_utc >= pred.kickoff_utc then
    raise exception 'Backfilled or post-kickoff odds are prohibited';
  end if;
  if new.captured_at_utc > clock_timestamp() + interval '30 seconds' then
    raise exception 'Odds capture timestamp cannot be in the future';
  end if;
  for item in select key, value from jsonb_each(new.odds) loop
    if item.value #>> '{}' is null or jsonb_typeof(item.value) <> 'number'
       or (item.value #>> '{}')::numeric <= 1 then
      raise exception 'Decimal odds must be numeric and greater than 1';
    end if;
    if not (pred.probabilities ? item.key) then
      raise exception 'Odds outcomes must match prediction outcomes';
    end if;
    outcome_count := outcome_count + 1;
  end loop;
  if outcome_count < 2 or outcome_count <> (select count(*) from jsonb_object_keys(pred.probabilities)) then
    raise exception 'Odds must contain the complete prediction outcome set';
  end if;
  return new;
end;
$$;

create or replace function mfq.validate_settlement_insert()
returns trigger language plpgsql as $$
declare
  pred mfq.predictions%rowtype;
begin
  new.created_at_utc := clock_timestamp();
  select * into pred from mfq.predictions where prediction_id = new.prediction_id;
  if not found then raise exception 'Unknown prediction_id'; end if;
  if new.settled_at_utc < pred.kickoff_utc or new.settled_at_utc > new.created_at_utc + interval '30 seconds' then
    raise exception 'Settlement timestamp must be after kickoff and cannot be backdated from write time';
  end if;
  if not (pred.probabilities ? new.actual) then
    raise exception 'Settlement outcome is not present in the prediction';
  end if;
  return new;
end;
$$;

create or replace function mfq.reject_mutation()
returns trigger language plpgsql as $$
begin
  raise exception 'Archive is append-only: UPDATE and DELETE are prohibited';
end;
$$;

drop trigger if exists predictions_validate_insert on mfq.predictions;
create trigger predictions_validate_insert before insert on mfq.predictions
for each row execute function mfq.validate_prediction_insert();
drop trigger if exists odds_validate_insert on mfq.odds_snapshots;
create trigger odds_validate_insert before insert on mfq.odds_snapshots
for each row execute function mfq.validate_odds_insert();
drop trigger if exists settlements_validate_insert on mfq.settlements;
create trigger settlements_validate_insert before insert on mfq.settlements
for each row execute function mfq.validate_settlement_insert();

drop trigger if exists predictions_append_only on mfq.predictions;
create trigger predictions_append_only before update or delete on mfq.predictions
for each row execute function mfq.reject_mutation();
drop trigger if exists odds_append_only on mfq.odds_snapshots;
create trigger odds_append_only before update or delete on mfq.odds_snapshots
for each row execute function mfq.reject_mutation();
drop trigger if exists settlements_append_only on mfq.settlements;
create trigger settlements_append_only before update or delete on mfq.settlements
for each row execute function mfq.reject_mutation();

alter table mfq.predictions enable row level security;
alter table mfq.odds_snapshots enable row level security;
alter table mfq.settlements enable row level security;
revoke all on all tables in schema mfq from public, anon, authenticated;
grant select, insert on mfq.predictions to service_role;
grant select, insert on mfq.odds_snapshots to service_role;
grant select, insert on mfq.settlements to service_role;
grant usage, select on all sequences in schema mfq to service_role;
