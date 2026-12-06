-- Server-only, as-of field-lineage read contract.
-- Participant-history JSON is deliberately withheld: the legacy parent row
-- carries one source_id for potentially mixed-owner stats/lineup fields.
-- Event facts are one observation/value per row and can be served safely.
CREATE OR REPLACE FUNCTION public.mfq_verified_field_lineage(
  p_sport text,
  p_record_kind text,
  p_record_id uuid,
  p_as_of_utc timestamptz,
  p_field_paths text[] DEFAULT NULL
)
RETURNS TABLE (
  lineage_id uuid,
  record_kind text,
  record_id uuid,
  field_path text,
  field_group text,
  primary_assignment_id uuid,
  control_assignment_id uuid,
  primary_source_id uuid,
  primary_upstream_owner_id uuid,
  primary_rights_approved boolean,
  control_source_id uuid,
  control_upstream_owner_id uuid,
  control_rights_approved boolean,
  qc_audit_id uuid,
  qc_status text,
  qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz,
  qc_policy_version text,
  qc_threshold_policy jsonb,
  qc_sample_size integer,
  qc_match_count integer,
  qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer,
  observed_at_utc timestamptz,
  ingested_at_utc timestamptz,
  as_of_utc timestamptz,
  field_value jsonb,
  value_sha256 text,
  canonicalization_version text
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor field lineage'
      USING ERRCODE = '42501';
  END IF;

  IF NULLIF(btrim(p_sport), '') IS NULL
     OR p_record_id IS NULL
     OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, record id and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;

  IF p_record_kind IS DISTINCT FROM 'event_fact' THEN
    RAISE EXCEPTION 'participant_history is withheld until explicit per-field upstream lineage is implemented'
      USING ERRCODE = '42501';
  END IF;

  RETURN QUERY
  SELECT
    e.evidence_id,
    e.record_kind,
    e.primary_observation_id,
    e.field_path,
    e.field_group,
    e.primary_assignment_id,
    e.control_assignment_id,
    pa.source_id,
    pa.upstream_owner_id,
    (
      pr.review_status = 'approved'
      AND pr.permitted_use_scopes @> ARRAY[
        'collection','storage','model_training','prediction_generation'
      ]::text[]
    ),
    ca.source_id,
    ca.upstream_owner_id,
    (
      cr.review_status = 'approved'
      AND cr.permitted_use_scopes @> ARRAY['collection','quality_validation']::text[]
    ),
    q.audit_id,
    q.status,
    q.checked_at_utc,
    q.expires_at_utc,
    q.policy_version,
    q.threshold_policy,
    q.sample_size,
    q.match_count,
    q.discrepancy_count,
    q.unresolved_material_discrepancies,
    e.observed_at_utc,
    e.ingested_at_utc,
    e.as_of_utc,
    e.field_value,
    e.value_sha256,
    e.canonicalization_version
  FROM mfq.field_lineage_evidence e
  JOIN mfq.research_observations po
    ON po.observation_id = e.primary_observation_id
  JOIN mfq.source_role_assignments pa
    ON pa.assignment_id = e.primary_assignment_id
  JOIN mfq.source_role_assignments ca
    ON ca.assignment_id = e.control_assignment_id
  JOIN mfq.source_quality_audits q
    ON q.audit_id = e.qc_audit_id
  JOIN mfq.source_rights_reviews pr
    ON pr.review_id = pa.rights_review_id
   AND pr.source_id = pa.source_id
  JOIN mfq.source_rights_reviews cr
    ON cr.review_id = ca.rights_review_id
   AND cr.source_id = ca.source_id
  WHERE e.record_kind = 'event_fact'
    AND e.primary_observation_id = p_record_id
    AND po.sport = upper(btrim(p_sport))
    AND e.as_of_utc <= p_as_of_utc
    AND e.observed_at_utc <= p_as_of_utc
    AND e.ingested_at_utc <= p_as_of_utc
    AND e.created_at_utc <= p_as_of_utc
    AND q.checked_at_utc <= p_as_of_utc
    AND q.expires_at_utc > p_as_of_utc
    AND pa.assignment_role = 'primary'
    AND ca.assignment_role = 'control'
    AND pa.source_id = q.primary_source_id
    AND ca.source_id = q.control_source_id
    AND pa.upstream_owner_id = q.primary_upstream_owner_id
    AND ca.upstream_owner_id = q.control_upstream_owner_id
    AND q.sport = upper(btrim(p_sport))
    AND q.competition_scope IN (po.competition, '*')
    AND q.field_group = e.field_group
    AND q.scope_start_utc <= po.observed_at_utc
    AND q.scope_end_utc > po.observed_at_utc
    AND q.status = 'pass'
    AND q.unresolved_material_discrepancies = 0
    AND pr.review_status = 'approved'
    AND pr.permitted_use_scopes @> ARRAY[
      'collection','storage','model_training','prediction_generation'
    ]::text[]
    AND cr.review_status = 'approved'
    AND cr.permitted_use_scopes @> ARRAY['collection','quality_validation']::text[]
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.source_rights_reviews newer
      WHERE newer.source_id = pr.source_id
        AND newer.review_id > pr.review_id
        AND newer.created_at_utc <= p_as_of_utc
    )
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.source_rights_reviews newer
      WHERE newer.source_id = cr.source_id
        AND newer.review_id > cr.review_id
        AND newer.created_at_utc <= p_as_of_utc
    )
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.source_quality_audits newer
      WHERE newer.primary_source_id = q.primary_source_id
        AND newer.sport = q.sport
        AND newer.competition_scope = q.competition_scope
        AND newer.field_group = q.field_group
        AND newer.scope_start_utc = q.scope_start_utc
        AND newer.scope_end_utc = q.scope_end_utc
        AND newer.checked_at_utc > q.checked_at_utc
        AND newer.checked_at_utc <= p_as_of_utc
    )
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.source_qc_quarantine_events opened
      WHERE opened.primary_source_id = pa.source_id
        AND opened.sport = upper(btrim(p_sport))
        AND opened.competition_scope IN (po.competition, '*')
        AND opened.field_group = e.field_group
        AND opened.scope_start_utc <= po.observed_at_utc
        AND opened.scope_end_utc > po.observed_at_utc
        AND opened.created_at_utc <= p_as_of_utc
        AND opened.event_type = 'opened'
        AND NOT EXISTS (
          SELECT 1
          FROM mfq.source_qc_quarantine_events resolved
          WHERE resolved.event_type = 'resolved'
            AND resolved.resolves_event_id = opened.event_id
            AND resolved.created_at_utc <= p_as_of_utc
        )
    )
    AND (p_field_paths IS NULL OR e.field_path = ANY(p_field_paths))
  ORDER BY e.field_path, e.observed_at_utc DESC, e.evidence_id;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_field_lineage(text, text, uuid, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_field_lineage(text, text, uuid, timestamptz, text[])
  TO service_role;
