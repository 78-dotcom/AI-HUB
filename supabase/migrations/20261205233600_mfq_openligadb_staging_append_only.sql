alter table mfq.openligadb_match_staging
  drop constraint if exists openligadb_match_staging_source_id_source_event_id_key;

alter table mfq.openligadb_match_staging
  add constraint openligadb_match_staging_source_snapshot_unique
  unique (source_id, source_event_id, payload_sha256);
