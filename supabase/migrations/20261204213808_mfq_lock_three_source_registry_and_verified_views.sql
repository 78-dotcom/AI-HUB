-- Keep the source ownership registry and verified views server-only.
ALTER TABLE mfq.source_owner_registry ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_owner_registry FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE mfq.source_owner_registry TO service_role;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
