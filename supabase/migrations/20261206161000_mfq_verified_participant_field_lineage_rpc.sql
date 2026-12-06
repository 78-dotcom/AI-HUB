-- Server-only participant field reader. Every requested path must have
-- exactly one currently valid Primary/Control pair at the requested cutoff.
-- It returns Primary values only; Control is corroboration metadata.
CREATE OR REPLACE FUNCTION mfq.participant_field_evidence_valid_at(
  p_evidence_id uuid,
  p_as_of_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT EXISTS (
    SELECT 1
    FROM mfq.participant_history_field_evidence e
    JOIN mfq.entity_match_history h
      ON h.history_id = e.history_id
    JOIN mfq.participant_history_ingest_batches pb
      ON pb.batch_id = e.primary_batch_id
    JOIN mfq.participant_history_ingest_batches cb
      ON cb.batch_id = e.control_batch_id
    JOIN mfq.source_role_assignments pa
      ON pa.assignment_id = pb.assignment_id
    JOIN mfq.source_role_assignments ca
      ON ca.assignment_id = cb.assignment_id
    JOIN mfq.source_quality_audits q
      ON q.audit_id = e.qc_audit_id
    JOIN mfq.source_rights_reviews pr
      ON pr.review_id = pb.rights_review_id
     AND pr.source_id = pb.source_id
    JOIN mfq.source_rights_reviews cr
      ON cr.review_id = cb.rights_review_id
     AND cr.source_id = cb.source_id
    JOIN mfq.research_sources ps
      ON ps.source_id = pb.source_id
    JOIN mfq.research_sources cs
      ON cs.source_id = cb.source_id
    WHERE e.evidence_id = p_evidence_id
      AND e.as_of_utc <= p_as_of_utc
      AND e.created_at_utc <= p_as_of_utc
      AND e.observed_at_utc <= p_as_of_utc
      AND pb.batch_status = 'accepted'
      AND cb.batch_status = 'accepted'
      AND pb.retrieved_at_utc <= p_as_of_utc
      AND cb.retrieved_at_utc <= p_as_of_utc
      AND pb.created_at_utc <= p_as_of_utc
      AND cb.created_at_utc <= p_as_of_utc
      AND (pb.source_published_at_utc IS NULL OR pb.source_published_at_utc <= p_as_of_utc)
      AND (pb.source_updated_at_utc IS NULL OR pb.source_updated_at_utc <= p_as_of_utc)
      AND (cb.source_published_at_utc IS NULL OR cb.source_published_at_utc <= p_as_of_utc)
      AND (cb.source_updated_at_utc IS NULL OR cb.source_updated_at_utc <= p_as_of_utc)
      AND ps.enabled IS TRUE
      AND cs.enabled IS TRUE
      AND pb.source_id <> cb.source_id
      AND pb.upstream_owner_id <> cb.upstream_owner_id
      AND pb.batch_role = 'primary'
      AND cb.batch_role = 'control'
      AND pb.history_id = h.history_id
      AND cb.history_id = h.history_id
      AND pb.canonical_event_key = h.canonical_event_key
      AND cb.canonical_event_key = h.canonical_event_key
      AND pb.canonical_entity_key = h.canonical_entity_key
      AND cb.canonical_entity_key = h.canonical_entity_key
      AND pb.sport = h.sport
      AND cb.sport = h.sport
      AND pb.competition = h.competition
      AND cb.competition = h.competition
      AND pb.field_group = e.field_group
      AND cb.field_group = e.field_group
      AND pa.assignment_role = 'primary'
      AND ca.assignment_role = 'control'
      AND pa.source_id = pb.source_id
      AND ca.source_id = cb.source_id
      AND pa.upstream_owner_id = pb.upstream_owner_id
      AND ca.upstream_owner_id = cb.upstream_owner_id
      AND pa.rights_review_id = pb.rights_review_id
      AND ca.rights_review_id = cb.rights_review_id
      AND pa.sport = h.sport
      AND ca.sport = h.sport
      AND pa.field_group = e.field_group
      AND ca.field_group = e.field_group
      AND pa.competition_scope IN (h.competition, '*')
      AND ca.competition_scope IN (h.competition, '*')
      AND pa.created_at_utc <= p_as_of_utc
      AND ca.created_at_utc <= p_as_of_utc
      AND pa.valid_from_utc <= e.observed_at_utc
      AND (pa.valid_to_utc IS NULL OR pa.valid_to_utc > e.observed_at_utc)
      AND ca.valid_from_utc <= e.observed_at_utc
      AND (ca.valid_to_utc IS NULL OR ca.valid_to_utc > e.observed_at_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures x
        WHERE x.assignment_id IN (pa.assignment_id, ca.assignment_id)
          AND x.closed_at_utc <= e.observed_at_utc
      )
      AND q.primary_source_id = pb.source_id
      AND q.control_source_id = cb.source_id
      AND q.primary_upstream_owner_id = pb.upstream_owner_id
      AND q.control_upstream_owner_id = cb.upstream_owner_id
      AND q.primary_rights_review_id = pb.rights_review_id
      AND q.control_rights_review_id = cb.rights_review_id
      AND q.sport = h.sport
      AND q.competition_scope IN (h.competition, '*')
      AND q.field_group = e.field_group
      AND q.scope_start_utc <= e.observed_at_utc
      AND q.scope_end_utc > e.observed_at_utc
      AND q.status = 'pass'
      AND q.unresolved_material_discrepancies = 0
      AND q.checked_at_utc <= p_as_of_utc
      AND q.created_at_utc <= p_as_of_utc
      AND q.expires_at_utc > p_as_of_utc
      AND pr.review_status = 'approved'
      AND pr.permitted_use_scopes @> ARRAY[
        'collection','storage','model_training','prediction_generation',
        'public_output','commercial_use'
      ]::text[]
      AND pr.created_at_utc <= p_as_of_utc
      AND cr.review_status = 'approved'
      AND cr.permitted_use_scopes @> ARRAY['collection','quality_validation']::text[]
      AND cr.created_at_utc <= p_as_of_utc
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = pr.source_id
          AND newer.review_id > pr.review_id
          AND newer.created_at_utc <= p_as_of_utc
      )
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = cr.source_id
          AND newer.review_id > cr.review_id
          AND newer.created_at_utc <= p_as_of_utc
      )
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_quality_audits newer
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
        SELECT 1 FROM mfq.source_qc_quarantine_events opened
        WHERE opened.primary_source_id = pb.source_id
          AND opened.sport = h.sport
          AND opened.competition_scope IN (h.competition, '*')
          AND opened.field_group = e.field_group
          AND opened.scope_start_utc <= e.observed_at_utc
          AND opened.scope_end_utc > e.observed_at_utc
          AND opened.created_at_utc <= p_as_of_utc
          AND opened.event_type = 'opened'
          AND NOT EXISTS (
            SELECT 1 FROM mfq.source_qc_quarantine_events resolved
            WHERE resolved.event_type = 'resolved'
              AND resolved.resolves_event_id = opened.event_id
              AND resolved.created_at_utc <= p_as_of_utc
          )
      )
  );
$function$;

CREATE OR REPLACE FUNCTION public.mfq_verified_participant_field_lineage(
  p_sport text,
  p_history_id uuid,
  p_as_of_utc timestamptz,
  p_field_paths text[]
)
RETURNS TABLE (
  evidence_id uuid,
  record_kind text,
  record_id uuid,
  canonical_event_key text,
  canonical_entity_key text,
  field_path text,
  field_group text,
  primary_payload_pointer text,
  control_payload_pointer text,
  primary_batch_id uuid,
  control_batch_id uuid,
  primary_assignment_id uuid,
  control_assignment_id uuid,
  primary_source_id uuid,
  primary_upstream_owner_id uuid,
  primary_rights_approved boolean,
  control_source_id uuid,
  control_upstream_owner_id uuid,
  control_rights_approved boolean,
  primary_source_url text,
  control_source_url text,
  primary_source_event_id text,
  control_source_event_id text,
  primary_source_participant_id text,
  control_source_participant_id text,
  primary_source_published_at_utc timestamptz,
  primary_source_updated_at_utc timestamptz,
  control_source_published_at_utc timestamptz,
  control_source_updated_at_utc timestamptz,
  primary_retrieved_at_utc timestamptz,
  control_retrieved_at_utc timestamptz,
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
  control_value_sha256 text,
  canonicalization_version text
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_path text;
  v_count integer;
  v_history_sport text;
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required for verified participant field lineage'
      USING ERRCODE = '42501';
  END IF;

  IF NULLIF(btrim(p_sport), '') IS NULL
     OR p_history_id IS NULL
     OR p_as_of_utc IS NULL
     OR p_field_paths IS NULL
     OR cardinality(p_field_paths) = 0
     OR cardinality(p_field_paths) > 64
     OR p_as_of_utc > clock_timestamp() THEN
    RAISE EXCEPTION 'sport, history id, as-of cutoff and 1-64 required field paths are mandatory'
      USING ERRCODE = '22023';
  END IF;

  IF EXISTS (
    SELECT 1 FROM unnest(p_field_paths) path
    WHERE path IS NULL OR path !~ '^(/([^~]|~[01])*)+$'
  ) OR cardinality(p_field_paths) <> (
    SELECT count(DISTINCT path) FROM unnest(p_field_paths) path
  ) THEN
    RAISE EXCEPTION 'field paths must be unique, non-root RFC 6901 JSON Pointers'
      USING ERRCODE = '22023';
  END IF;

  SELECT h.sport INTO v_history_sport
  FROM mfq.entity_match_history h
  WHERE h.history_id = p_history_id;
  IF NOT FOUND OR v_history_sport <> upper(btrim(p_sport)) THEN
    RAISE EXCEPTION 'participant history id does not belong to the requested sport'
      USING ERRCODE = '22023';
  END IF;

  FOREACH v_path IN ARRAY p_field_paths LOOP
    SELECT count(*) INTO v_count
    FROM mfq.participant_history_field_evidence e
    WHERE e.history_id = p_history_id
      AND e.field_path = v_path
      AND mfq.participant_field_evidence_valid_at(e.evidence_id, p_as_of_utc);
    IF v_count <> 1 THEN
      RAISE EXCEPTION 'required participant field % has % valid evidence pairs; exactly one is required',
        v_path, v_count
        USING ERRCODE = '42501';
    END IF;
  END LOOP;

  RETURN QUERY
  SELECT
    e.evidence_id,
    'participant_history'::text,
    e.history_id,
    h.canonical_event_key,
    h.canonical_entity_key,
    e.field_path,
    e.field_group,
    e.primary_payload_pointer,
    e.control_payload_pointer,
    pb.batch_id,
    cb.batch_id,
    pa.assignment_id,
    ca.assignment_id,
    pb.source_id,
    pb.upstream_owner_id,
    true,
    cb.source_id,
    cb.upstream_owner_id,
    true,
    pb.source_url,
    cb.source_url,
    pb.source_event_id,
    cb.source_event_id,
    pb.source_participant_id,
    cb.source_participant_id,
    pb.source_published_at_utc,
    pb.source_updated_at_utc,
    cb.source_published_at_utc,
    cb.source_updated_at_utc,
    pb.retrieved_at_utc,
    cb.retrieved_at_utc,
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
    e.created_at_utc,
    e.as_of_utc,
    e.primary_field_value,
    e.value_sha256,
    e.control_value_sha256,
    e.canonicalization_version
  FROM mfq.participant_history_field_evidence e
  JOIN mfq.entity_match_history h ON h.history_id = e.history_id
  JOIN mfq.participant_history_ingest_batches pb ON pb.batch_id = e.primary_batch_id
  JOIN mfq.participant_history_ingest_batches cb ON cb.batch_id = e.control_batch_id
  JOIN mfq.source_role_assignments pa ON pa.assignment_id = pb.assignment_id
  JOIN mfq.source_role_assignments ca ON ca.assignment_id = cb.assignment_id
  JOIN mfq.source_quality_audits q ON q.audit_id = e.qc_audit_id
  WHERE e.history_id = p_history_id
    AND e.field_path = ANY(p_field_paths)
    AND mfq.participant_field_evidence_valid_at(e.evidence_id, p_as_of_utc)
  ORDER BY array_position(p_field_paths, e.field_path), e.evidence_id;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.participant_field_evidence_valid_at(uuid,timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.participant_field_evidence_valid_at(uuid,timestamptz)
  TO service_role;
REVOKE ALL ON FUNCTION public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])
  TO service_role;

COMMENT ON FUNCTION public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[]) IS
'Server-only participant-history field reader. Fails closed unless every requested field has exactly one valid independent Primary/Control evidence pair at the as-of cutoff. Returns Primary value only; Control raw value is never returned or retained.';
