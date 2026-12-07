-- Restore the protected anon-key path used by the read-only research adapter.
-- SECURITY INVOKER views and RPC continue to enforce archive-key RLS policies.
GRANT SELECT ON TABLE
  mfq.verified_research_facts,
  mfq.verified_entity_match_history,
  mfq.verified_score_history
TO anon, service_role;

GRANT EXECUTE ON FUNCTION
  public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[])
TO anon, service_role;
