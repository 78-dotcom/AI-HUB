-- Cover the odds_snapshots -> research_sources foreign key for joins and parent-row updates.
CREATE INDEX IF NOT EXISTS idx_mfq_odds_snapshots_source_id
ON mfq.odds_snapshots (source_id);
