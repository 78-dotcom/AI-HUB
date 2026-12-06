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
