-- Rebuild verified views so legacy rows without scoped assignments fail closed.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  h.sport, h.competition, h.season, h.match_id, h.match_date,
  h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
  h.stats, h.lineup_context,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  h.collected_at_utc AS latest_collected_at_utc,
  h.canonical_event_key, h.canonical_entity_key,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.entity_match_history h
JOIN mfq.research_sources s
  ON s.source_id = h.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = h.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.status = 'pass'
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC');

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Reassert assignment gating on event-fact verified view.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    AND a.status = 'pass'
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,o.sport,o.competition,'event_facts','primary',o.observed_at_utc)
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
  );
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
