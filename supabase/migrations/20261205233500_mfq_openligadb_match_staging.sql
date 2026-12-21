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
