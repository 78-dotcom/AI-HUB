-- Harden the OpenLigaDB staging table without exposing it through the Data API.
-- The schema is private; RLS has no client-facing policies. service_role is the
-- only application role granted access and has BYPASSRLS by design.
alter table mfq.openligadb_match_staging enable row level security;

-- Keep each distinct provider payload as an immutable snapshot.
alter table mfq.openligadb_match_staging
  drop constraint if exists openligadb_match_staging_source_id_source_event_id_key;

do $migration$
begin
  if not exists (
    select 1 from pg_constraint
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
for each row execute function mfq.reject_openligadb_staging_mutation();

revoke all on table mfq.openligadb_match_staging from public, anon, authenticated;
revoke update, delete, truncate, references, trigger on table mfq.openligadb_match_staging from service_role;
grant select, insert on table mfq.openligadb_match_staging to service_role;

comment on table mfq.openligadb_match_staging is
  'Private, RLS-enabled, append-only OpenLigaDB payload staging. Server-only service_role access; no client policies.';