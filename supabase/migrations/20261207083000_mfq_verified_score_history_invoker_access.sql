-- Permit the protected SECURITY INVOKER research RPC to read the
-- already-verified football score views under the same archive-key RLS gate.
-- The underlying base tables retain their existing anon SELECT grants and RLS.
ALTER VIEW mfq.verified_research_facts SET (security_invoker = true);
ALTER VIEW mfq.verified_score_history SET (security_invoker = true);

GRANT SELECT ON mfq.verified_research_facts TO anon;
GRANT SELECT ON mfq.verified_score_history TO anon;
GRANT EXECUTE ON FUNCTION mfq.normalize_football_team(text) TO anon;
