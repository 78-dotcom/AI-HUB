-- Keep the direct verified event-facts view aligned with the point-in-time RPC:
-- a QC audit alone is not a Control observation. Require an independent
-- Control observation for the same canonical fact, value, and observation
-- timestamp, then validate that observation against the same QC audit and
-- its own effective timestamp.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = false)
AS
SELECT v.*
FROM mfq.verified_research_facts_pre_assignment_gate v
JOIN LATERAL (
  SELECT o.observed_at_utc, o.valid_for_utc
  FROM mfq.research_observations o
  WHERE o.source_id = v.primary_source_id
    AND o.canonical_event_key = v.canonical_event_key
    AND o.canonical_fact_key = v.canonical_fact_key
    AND o.observed_at_utc = v.latest_observed_at_utc
    AND o.fact_value = v.fact_value
  ORDER BY o.created_at_utc DESC, o.observation_id DESC
  LIMIT 1
) effective ON true
WHERE mfq.observation_assignment_valid_at(
        v.primary_source_id, v.primary_upstream_owner_id,
        v.sport, v.competition, 'event_facts', 'primary',
        effective.observed_at_utc, effective.valid_for_utc,
        clock_timestamp(), v.qc_audit_id
      )
  AND EXISTS (
    SELECT 1
    FROM mfq.research_observations control_o
    WHERE control_o.source_id = v.control_source_id
      AND control_o.canonical_event_key = v.canonical_event_key
      AND control_o.canonical_fact_key = v.canonical_fact_key
      AND control_o.observed_at_utc = v.latest_observed_at_utc
      AND control_o.fact_value = v.fact_value
      AND mfq.observation_assignment_valid_at(
        v.control_source_id, v.control_upstream_owner_id,
        v.sport, v.competition, 'event_facts', 'control',
        control_o.observed_at_utc, control_o.valid_for_utc,
        clock_timestamp(), v.qc_audit_id
      )
  );

COMMENT ON VIEW mfq.verified_research_facts IS
'Current-time verified event-facts snapshot. Requires a matching Primary observation and an independent Control observation for the same canonical fact, value, and observation timestamp; both assignments and the shared QC audit must be valid now. Historical point-in-time reads must use public.mfq_verified_event_facts with an explicit as-of cutoff.';

REVOKE ALL ON TABLE mfq.verified_research_facts
  FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
