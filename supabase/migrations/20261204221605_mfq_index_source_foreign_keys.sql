create index if not exists idx_mfq_entity_match_history_source_id
  on mfq.entity_match_history (source_id);

create index if not exists idx_mfq_research_observations_source_id
  on mfq.research_observations (source_id);
