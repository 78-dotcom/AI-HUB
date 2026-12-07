-- RLS predicate initplan and history lookup indexes for the protected research RPC.
DROP POLICY IF EXISTS mfq_research_rpc_anon_select ON mfq.research_observations;
CREATE POLICY mfq_research_rpc_anon_select
  ON mfq.research_observations
  FOR SELECT TO anon
  USING ((SELECT mfq.mfq_archive_request_authorized()));

DROP POLICY IF EXISTS mfq_research_rpc_anon_select ON mfq.entity_match_history;
CREATE POLICY mfq_research_rpc_anon_select
  ON mfq.entity_match_history
  FOR SELECT TO anon
  USING ((SELECT mfq.mfq_archive_request_authorized()));

DROP POLICY IF EXISTS mfq_research_rpc_anon_select ON mfq.research_sources;
CREATE POLICY mfq_research_rpc_anon_select
  ON mfq.research_sources
  FOR SELECT TO anon
  USING ((SELECT mfq.mfq_archive_request_authorized()));

DROP POLICY IF EXISTS mfq_research_rpc_anon_select ON mfq.source_owner_registry;
CREATE POLICY mfq_research_rpc_anon_select
  ON mfq.source_owner_registry
  FOR SELECT TO anon
  USING ((SELECT mfq.mfq_archive_request_authorized()));

CREATE INDEX IF NOT EXISTS entity_match_history_upper_sport_event_capture_idx
  ON mfq.entity_match_history (upper(sport), match_date DESC, collected_at_utc DESC);

CREATE INDEX IF NOT EXISTS research_observations_upper_sport_time_idx
  ON mfq.research_observations (upper(sport), observed_at_utc DESC);
