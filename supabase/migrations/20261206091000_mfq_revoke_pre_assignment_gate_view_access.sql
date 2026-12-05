-- Prevent service_role from bypassing the event-time gate through renamed
-- pre-gate views. Current reads must use the newly gated views or as-of RPCs.
REVOKE ALL ON TABLE mfq.verified_entity_match_history_pre_assignment_gate
  FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON TABLE mfq.verified_research_facts_pre_assignment_gate
  FROM PUBLIC, anon, authenticated, service_role;
