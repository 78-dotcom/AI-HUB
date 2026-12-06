-- Bulk as-of participant-history reader. A history row is returned only
-- when every requested feature path has exactly one independently valid pair.
-- No parent-row stats, result, score or opponent fields are trusted as features.
CREATE OR REPLACE FUNCTION public.mfq_verified_participant_history_fields(
  p_sport text,
  p_entity_keys text[],
  p_before_date date,
  p_as_of_utc timestamptz,
  p_field_paths text[],
  p_limit_per_entity integer DEFAULT 20
)
RETURNS TABLE (
  history_id uuid,
  sport text,
  competition text,
  season text,
  match_id text,
  match_date date,
  entity_type text,
  entity_name text,
  canonical_event_key text,
  canonical_entity_key text,
  field_values jsonb,
  field_lineage jsonb
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required for verified participant history fields'
      USING ERRCODE = '42501';
  END IF;

  IF NULLIF(btrim(p_sport), '') IS NULL
     OR upper(btrim(p_sport)) NOT IN (
       'NHL','NBA','KHL','FOOTBALL','TENNIS',
       'AMERICAN_FOOTBALL','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB'
     )
     OR p_entity_keys IS NULL
     OR cardinality(p_entity_keys) < 1
     OR cardinality(p_entity_keys) > 4
     OR EXISTS (SELECT 1 FROM unnest(p_entity_keys) k WHERE NULLIF(btrim(k), '') IS NULL)
     OR cardinality(p_entity_keys) <> (SELECT count(DISTINCT k) FROM unnest(p_entity_keys) k)
     OR p_before_date IS NULL
     OR p_as_of_utc IS NULL
     OR p_as_of_utc > clock_timestamp()
     OR p_field_paths IS NULL
     OR cardinality(p_field_paths) < 1
     OR cardinality(p_field_paths) > 64
     OR p_limit_per_entity IS NULL
     OR p_limit_per_entity < 1
     OR p_limit_per_entity > 20 THEN
    RAISE EXCEPTION 'sport, 1-4 entity keys, cutoff, as-of, 1-64 paths and 1-20 row limit are mandatory'
      USING ERRCODE = '22023';
  END IF;

  IF EXISTS (
    SELECT 1 FROM unnest(p_field_paths) path
    WHERE path IS NULL OR path !~ '^(/([^~]|~[01])*)+$'
  ) OR cardinality(p_field_paths) <> (
    SELECT count(DISTINCT path) FROM unnest(p_field_paths) path
  ) THEN
    RAISE EXCEPTION 'field paths must be unique non-root RFC 6901 JSON Pointers'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  WITH eligible AS (
    SELECT
      h.history_id,
      h.sport,
      h.competition,
      h.season,
      h.match_id::text AS match_id,
      h.match_date,
      h.entity_type,
      h.entity_name,
      h.canonical_event_key,
      h.canonical_entity_key
    FROM mfq.entity_match_history h
    JOIN mfq.participant_history_field_evidence e
      ON e.history_id = h.history_id
     AND e.field_path = ANY(p_field_paths)
     AND mfq.participant_field_evidence_valid_at(e.evidence_id, p_as_of_utc)
    WHERE h.sport = upper(btrim(p_sport))
      AND h.canonical_entity_key = ANY(p_entity_keys)
      AND h.canonical_event_key IS NOT NULL
      AND h.match_date < p_before_date
    GROUP BY
      h.history_id, h.sport, h.competition, h.season, h.match_id,
      h.match_date, h.entity_type, h.entity_name,
      h.canonical_event_key, h.canonical_entity_key
    HAVING count(*) = cardinality(p_field_paths)
       AND count(DISTINCT e.field_path) = cardinality(p_field_paths)
  ),
  unambiguous_events AS (
    SELECT eligible.canonical_entity_key, eligible.canonical_event_key
    FROM eligible
    GROUP BY eligible.canonical_entity_key, eligible.canonical_event_key
    HAVING count(*) = 1
  ),
  ranked AS (
    SELECT eligible.*,
      row_number() OVER (
        PARTITION BY eligible.canonical_entity_key
        ORDER BY eligible.match_date DESC, eligible.match_id DESC, eligible.history_id DESC
      ) AS participant_rank
    FROM eligible
    JOIN unambiguous_events
      ON unambiguous_events.canonical_entity_key = eligible.canonical_entity_key
     AND unambiguous_events.canonical_event_key = eligible.canonical_event_key
  ),
  selected AS (
    SELECT * FROM ranked
    WHERE participant_rank <= p_limit_per_entity
  )
  SELECT
    s.history_id,
    s.sport,
    s.competition,
    s.season,
    s.match_id,
    s.match_date,
    s.entity_type,
    s.entity_name,
    s.canonical_event_key,
    s.canonical_entity_key,
    evidence.field_values,
    evidence.field_lineage
  FROM selected s
  CROSS JOIN LATERAL (
    SELECT
      jsonb_object_agg(e.field_path, e.primary_field_value ORDER BY e.field_path) AS field_values,
      jsonb_agg(
        jsonb_build_object(
          'evidence_id', e.evidence_id,
          'record_kind', 'participant_history',
          'record_id', e.history_id,
          'canonical_event_key', s.canonical_event_key,
          'canonical_entity_key', s.canonical_entity_key,
          'field_path', e.field_path,
          'field_group', e.field_group,
          'primary_payload_pointer', e.primary_payload_pointer,
          'control_payload_pointer', e.control_payload_pointer,
          'primary_batch_id', pb.batch_id,
          'control_batch_id', cb.batch_id,
          'primary_assignment_id', pa.assignment_id,
          'control_assignment_id', ca.assignment_id,
          'primary_source_id', pb.source_id,
          'primary_upstream_owner_id', pb.upstream_owner_id,
          'primary_rights_approved', true,
          'control_source_id', cb.source_id,
          'control_upstream_owner_id', cb.upstream_owner_id,
          'control_rights_approved', true,
          'primary_source_url', pb.source_url,
          'control_source_url', cb.source_url,
          'primary_source_event_id', pb.source_event_id,
          'control_source_event_id', cb.source_event_id,
          'primary_source_participant_id', pb.source_participant_id,
          'control_source_participant_id', cb.source_participant_id,
          'primary_source_published_at_utc', pb.source_published_at_utc,
          'primary_source_updated_at_utc', pb.source_updated_at_utc,
          'control_source_published_at_utc', cb.source_published_at_utc,
          'control_source_updated_at_utc', cb.source_updated_at_utc,
          'primary_retrieved_at_utc', pb.retrieved_at_utc,
          'control_retrieved_at_utc', cb.retrieved_at_utc,
          'qc_audit_id', q.audit_id,
          'qc_status', q.status,
          'qc_checked_at_utc', q.checked_at_utc,
          'qc_expires_at_utc', q.expires_at_utc,
          'qc_policy_version', q.policy_version,
          'qc_threshold_policy', q.threshold_policy,
          'qc_sample_size', q.sample_size,
          'qc_match_count', q.match_count,
          'qc_discrepancy_count', q.discrepancy_count,
          'qc_unresolved_material_discrepancies', q.unresolved_material_discrepancies,
          'observed_at_utc', e.observed_at_utc,
          'ingested_at_utc', e.created_at_utc,
          'as_of_utc', e.as_of_utc,
          'field_value', e.primary_field_value,
          'value_sha256', e.value_sha256,
          'control_value_sha256', e.control_value_sha256,
          'canonicalization_version', e.canonicalization_version
        ) ORDER BY e.field_path
      ) AS field_lineage
    FROM mfq.participant_history_field_evidence e
    JOIN mfq.participant_history_ingest_batches pb ON pb.batch_id = e.primary_batch_id
    JOIN mfq.participant_history_ingest_batches cb ON cb.batch_id = e.control_batch_id
    JOIN mfq.source_role_assignments pa ON pa.assignment_id = pb.assignment_id
    JOIN mfq.source_role_assignments ca ON ca.assignment_id = cb.assignment_id
    JOIN mfq.source_quality_audits q ON q.audit_id = e.qc_audit_id
    WHERE e.history_id = s.history_id
      AND e.field_path = ANY(p_field_paths)
      AND mfq.participant_field_evidence_valid_at(e.evidence_id, p_as_of_utc)
  ) evidence
  ORDER BY s.canonical_entity_key, s.match_date DESC, s.match_id DESC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_participant_history_fields(
  text,text[],date,timestamptz,text[],integer
) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_participant_history_fields(
  text,text[],date,timestamptz,text[],integer
) TO service_role;

COMMENT ON FUNCTION public.mfq_verified_participant_history_fields(
  text,text[],date,timestamptz,text[],integer
) IS
'Bulk as-of participant-history RPC. Returns at most N rows per canonical participant and only when every requested feature path has exactly one valid independent Primary/Control evidence pair. Values are assembled exclusively from Primary field evidence; legacy parent JSON is never returned as trusted features.';
