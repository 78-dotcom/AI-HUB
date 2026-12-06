-- Field-level, append-only evidence linking each model feature to its own
-- Primary row, independent Control row, scoped assignments, rights decisions,
-- and the exact QC audit valid at the requested as-of cutoff.
-- This migration is intentionally additive: it does not backfill or approve
-- existing rows and does not change any existing verified read path.

CREATE OR REPLACE FUNCTION mfq.jsonb_pointer_value(p_document jsonb, p_pointer text)
RETURNS jsonb
LANGUAGE plpgsql
IMMUTABLE
STRICT
SET search_path = ''
AS $function$
DECLARE
  v_tokens text[];
  v_token text;
  v_result jsonb;
BEGIN
  IF p_pointer = '' OR left(p_pointer, 1) <> '/' OR p_pointer = '/' THEN
    RAISE EXCEPTION 'field_path must be a non-root RFC 6901 JSON Pointer'
      USING ERRCODE = '22023';
  END IF;
  IF p_pointer ~ '~([^01]|$)' THEN
    RAISE EXCEPTION 'field_path contains an invalid RFC 6901 escape'
      USING ERRCODE = '22023';
  END IF;

  v_tokens := string_to_array(substr(p_pointer, 2), '/');
  FOR i IN 1..array_length(v_tokens, 1) LOOP
    v_tokens[i] := replace(replace(v_tokens[i], '~1', '/'), '~0', '~');
  END LOOP;
  v_result := p_document #> v_tokens;
  IF v_result IS NULL THEN
    RAISE EXCEPTION 'field_path does not resolve in the source JSON document'
      USING ERRCODE = '22023';
  END IF;
  RETURN v_result;
END;
$function$;

CREATE TABLE IF NOT EXISTS mfq.field_lineage_evidence (
  evidence_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  record_kind text NOT NULL CHECK (record_kind IN ('participant_history', 'event_fact')),
  primary_history_id uuid REFERENCES mfq.entity_match_history(history_id) ON DELETE RESTRICT,
  control_history_id uuid REFERENCES mfq.entity_match_history(history_id) ON DELETE RESTRICT,
  primary_observation_id uuid REFERENCES mfq.research_observations(observation_id) ON DELETE RESTRICT,
  control_observation_id uuid REFERENCES mfq.research_observations(observation_id) ON DELETE RESTRICT,
  field_path text NOT NULL CHECK (left(field_path, 1) = '/' AND field_path <> '/'),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  primary_assignment_id uuid NOT NULL REFERENCES mfq.source_role_assignments(assignment_id) ON DELETE RESTRICT,
  control_assignment_id uuid NOT NULL REFERENCES mfq.source_role_assignments(assignment_id) ON DELETE RESTRICT,
  qc_audit_id uuid NOT NULL REFERENCES mfq.source_quality_audits(audit_id) ON DELETE RESTRICT,
  observed_at_utc timestamptz NOT NULL,
  ingested_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  as_of_utc timestamptz NOT NULL,
  field_value jsonb NOT NULL,
  value_sha256 text NOT NULL CHECK (value_sha256 ~ '^[0-9a-f]{64}$'),
  canonicalization_version text NOT NULL DEFAULT 'postgres-jsonb-text-v1'
    CHECK (canonicalization_version = 'postgres-jsonb-text-v1'),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT field_lineage_exact_record_pair CHECK (
    (
      record_kind = 'participant_history'
      AND primary_history_id IS NOT NULL AND control_history_id IS NOT NULL
      AND primary_observation_id IS NULL AND control_observation_id IS NULL
      AND field_group = 'participant_history'
    )
    OR
    (
      record_kind = 'event_fact'
      AND primary_observation_id IS NOT NULL AND control_observation_id IS NOT NULL
      AND primary_history_id IS NULL AND control_history_id IS NULL
      AND field_group = 'event_facts'
    )
  ),
  CONSTRAINT field_lineage_distinct_assignments CHECK (primary_assignment_id <> control_assignment_id),
  CONSTRAINT field_lineage_time_order CHECK (
    ingested_at_utc >= observed_at_utc AND as_of_utc >= ingested_at_utc
  ),
  CONSTRAINT field_lineage_unique_evidence UNIQUE (
    record_kind, primary_history_id, control_history_id,
    primary_observation_id, control_observation_id, field_path,
    primary_assignment_id, control_assignment_id, qc_audit_id
  )
);

CREATE INDEX IF NOT EXISTS field_lineage_history_lookup_idx
  ON mfq.field_lineage_evidence (primary_history_id, field_path, as_of_utc DESC)
  WHERE record_kind = 'participant_history';
CREATE INDEX IF NOT EXISTS field_lineage_fact_lookup_idx
  ON mfq.field_lineage_evidence (primary_observation_id, field_path, as_of_utc DESC)
  WHERE record_kind = 'event_fact';

CREATE OR REPLACE FUNCTION mfq.validate_field_lineage_evidence()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_primary_source_id uuid;
  v_control_source_id uuid;
  v_primary_owner_id uuid;
  v_control_owner_id uuid;
  v_primary_rights_id bigint;
  v_control_rights_id bigint;
  v_sport text;
  v_competition text;
  v_effective_at timestamptz;
  v_primary_document jsonb;
  v_control_document jsonb;
  v_primary_value jsonb;
  v_control_value jsonb;
  v_audit mfq.source_quality_audits%ROWTYPE;
  v_primary_assignment mfq.source_role_assignments%ROWTYPE;
  v_control_assignment mfq.source_role_assignments%ROWTYPE;
BEGIN
  IF NEW.record_kind = 'participant_history' THEN
    SELECT h.source_id, h.sport, h.competition,
           h.match_date::timestamp AT TIME ZONE 'UTC', jsonb_build_object('stats', h.stats),
           h.collected_at_utc
      INTO v_primary_source_id, v_sport, v_competition,
           v_effective_at, v_primary_document, NEW.observed_at_utc
    FROM mfq.entity_match_history h
    WHERE h.history_id = NEW.primary_history_id;

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Primary participant-history row does not exist'
        USING ERRCODE = '23503';
    END IF;

    SELECT h.source_id, jsonb_build_object('stats', h.stats)
      INTO v_control_source_id, v_control_document
    FROM mfq.entity_match_history h
    JOIN mfq.entity_match_history p
      ON p.history_id = NEW.primary_history_id
     AND h.sport = p.sport
     AND h.competition = p.competition
     AND h.match_id = p.match_id
     AND h.match_date = p.match_date
     AND h.entity_type = p.entity_type
     AND h.entity_name = p.entity_name
     AND h.opponent_name = p.opponent_name
    WHERE h.history_id = NEW.control_history_id;

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Control history row does not match the same event and entity'
        USING ERRCODE = '23514';
    END IF;
  ELSE
    SELECT o.source_id, o.sport, o.competition, o.observed_at_utc, jsonb_build_object('fact_value', o.fact_value),
           o.observed_at_utc
      INTO v_primary_source_id, v_sport, v_competition,
           v_effective_at, v_primary_document, NEW.observed_at_utc
    FROM mfq.research_observations o
    WHERE o.observation_id = NEW.primary_observation_id;

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Primary event-fact observation does not exist'
        USING ERRCODE = '23503';
    END IF;

    SELECT o.source_id, jsonb_build_object('fact_value', o.fact_value)
      INTO v_control_source_id, v_control_document
    FROM mfq.research_observations o
    JOIN mfq.research_observations p
      ON p.observation_id = NEW.primary_observation_id
     AND o.sport = p.sport
     AND o.competition = p.competition
     AND o.canonical_event_key = p.canonical_event_key
     AND o.canonical_fact_key = p.canonical_fact_key
     AND o.observed_at_utc = p.observed_at_utc
     AND o.fact_value = p.fact_value
    WHERE o.observation_id = NEW.control_observation_id;

    IF NOT FOUND THEN
      RAISE EXCEPTION 'Control observation does not corroborate the exact Primary fact, value, and timestamp'
        USING ERRCODE = '23514';
    END IF;
  END IF;

  v_primary_value := mfq.jsonb_pointer_value(v_primary_document, NEW.field_path);
  v_control_value := mfq.jsonb_pointer_value(v_control_document, NEW.field_path);
  IF v_primary_value IS DISTINCT FROM v_control_value THEN
    RAISE EXCEPTION 'Primary and Control values differ at field path %', NEW.field_path
      USING ERRCODE = '23514';
  END IF;

  SELECT * INTO v_primary_assignment
  FROM mfq.source_role_assignments
  WHERE assignment_id = NEW.primary_assignment_id;
  SELECT * INTO v_control_assignment
  FROM mfq.source_role_assignments
  WHERE assignment_id = NEW.control_assignment_id;

  IF v_primary_assignment.assignment_id IS NULL
     OR v_control_assignment.assignment_id IS NULL THEN
    RAISE EXCEPTION 'Both scoped source assignments must exist'
      USING ERRCODE = '23503';
  END IF;

  IF v_primary_assignment.assignment_role <> 'primary'
     OR v_control_assignment.assignment_role <> 'control'
     OR v_primary_assignment.source_id <> v_primary_source_id
     OR v_control_assignment.source_id <> v_control_source_id
     OR v_primary_assignment.sport <> upper(v_sport)
     OR v_control_assignment.sport <> upper(v_sport)
     OR v_primary_assignment.field_group <> NEW.field_group
     OR v_control_assignment.field_group <> NEW.field_group
     OR v_primary_assignment.competition_scope NOT IN (v_competition, '*')
     OR v_control_assignment.competition_scope NOT IN (v_competition, '*')
     OR v_primary_assignment.created_at_utc > NEW.as_of_utc
     OR v_control_assignment.created_at_utc > NEW.as_of_utc
     OR v_primary_assignment.valid_from_utc > v_effective_at
     OR (v_primary_assignment.valid_to_utc IS NOT NULL AND v_primary_assignment.valid_to_utc <= v_effective_at)
     OR v_control_assignment.valid_from_utc > v_effective_at
     OR (v_control_assignment.valid_to_utc IS NOT NULL AND v_control_assignment.valid_to_utc <= v_effective_at)
     OR EXISTS (
       SELECT 1 FROM mfq.source_role_assignment_closures c
       WHERE c.assignment_id = v_primary_assignment.assignment_id
         AND c.closed_at_utc <= v_effective_at
     )
     OR EXISTS (
       SELECT 1 FROM mfq.source_role_assignment_closures c
       WHERE c.assignment_id = v_control_assignment.assignment_id
         AND c.closed_at_utc <= v_effective_at
     ) THEN
    RAISE EXCEPTION 'Primary/Control assignments do not match the exact field, event, role, or as-of scope'
      USING ERRCODE = '42501';
  END IF;

  IF v_primary_assignment.upstream_owner_id = v_control_assignment.upstream_owner_id THEN
    RAISE EXCEPTION 'Primary and Control must have independent upstream owners'
      USING ERRCODE = '23514';
  END IF;

  SELECT * INTO v_audit
  FROM mfq.source_quality_audits
  WHERE audit_id = NEW.qc_audit_id;

  IF NOT FOUND
     OR v_audit.primary_source_id <> v_primary_source_id
     OR v_audit.control_source_id <> v_control_source_id
     OR v_audit.primary_upstream_owner_id <> v_primary_assignment.upstream_owner_id
     OR v_audit.control_upstream_owner_id <> v_control_assignment.upstream_owner_id
     OR v_audit.primary_rights_review_id <> v_primary_assignment.rights_review_id
     OR v_audit.control_rights_review_id <> v_control_assignment.rights_review_id
     OR v_audit.sport <> upper(v_sport)
     OR v_audit.competition_scope NOT IN (v_competition, '*')
     OR v_audit.field_group <> NEW.field_group
     OR v_audit.scope_start_utc > v_effective_at
     OR v_audit.scope_end_utc <= v_effective_at
     OR v_audit.status <> 'pass'
     OR v_audit.unresolved_material_discrepancies <> 0
     OR v_audit.checked_at_utc > NEW.as_of_utc
     OR v_audit.expires_at_utc <= NEW.as_of_utc THEN
    RAISE EXCEPTION 'QC audit does not match the exact Primary/Control field scope or is not valid at as-of time'
      USING ERRCODE = '42501';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM mfq.source_quality_audits newer
    WHERE newer.primary_source_id = v_audit.primary_source_id
      AND newer.control_source_id = v_audit.control_source_id
      AND newer.sport = v_audit.sport
      AND newer.competition_scope = v_audit.competition_scope
      AND newer.field_group = v_audit.field_group
      AND newer.scope_start_utc = v_audit.scope_start_utc
      AND newer.scope_end_utc = v_audit.scope_end_utc
      AND newer.checked_at_utc > v_audit.checked_at_utc
      AND newer.checked_at_utc <= NEW.as_of_utc
  ) THEN
    RAISE EXCEPTION 'Referenced QC audit is not the latest audit at the requested as-of cutoff'
      USING ERRCODE = '42501';
  END IF;

  IF EXISTS (
    SELECT 1 FROM mfq.source_qc_quarantine_events q
    WHERE q.primary_source_id = v_primary_source_id
      AND q.sport = upper(v_sport)
      AND q.competition_scope IN (v_competition, '*')
      AND q.field_group = NEW.field_group
      AND q.scope_start_utc <= v_effective_at
      AND q.scope_end_utc > v_effective_at
      AND q.created_at_utc <= NEW.as_of_utc
      AND q.event_type = 'opened'
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_qc_quarantine_events resolved
        WHERE resolved.event_type = 'resolved'
          AND resolved.resolves_event_id = q.event_id
          AND resolved.created_at_utc <= NEW.as_of_utc
      )
  ) THEN
    RAISE EXCEPTION 'Field is inside an unresolved QC quarantine window'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_rights_reviews r
    WHERE r.review_id = v_primary_assignment.rights_review_id
      AND r.source_id = v_primary_source_id
      AND r.review_status = 'approved'
      AND r.permitted_use_scopes @> ARRAY['collection','storage','model_training','prediction_generation']::text[]
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = v_primary_source_id
          AND newer.review_id > v_primary_assignment.rights_review_id
          AND newer.created_at_utc <= NEW.as_of_utc
      )
  ) OR NOT EXISTS (
    SELECT 1 FROM mfq.source_rights_reviews r
    WHERE r.review_id = v_control_assignment.rights_review_id
      AND r.source_id = v_control_source_id
      AND r.review_status = 'approved'
      AND r.permitted_use_scopes @> ARRAY['collection','quality_validation']::text[]
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = v_control_source_id
          AND newer.review_id > v_control_assignment.rights_review_id
          AND newer.created_at_utc <= NEW.as_of_utc
      )
  ) THEN
    RAISE EXCEPTION 'Primary/Control rights do not authorize their respective field-evidence uses'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.observed_at_utc > NEW.as_of_utc OR NEW.ingested_at_utc > NEW.as_of_utc THEN
    RAISE EXCEPTION 'Field evidence was not available at the requested as-of cutoff'
      USING ERRCODE = '42501';
  END IF;

  NEW.field_value := v_primary_value;
  NEW.value_sha256 := encode(sha256(convert_to(v_primary_value::text, 'UTF8')), 'hex');
  NEW.canonicalization_version := 'postgres-jsonb-text-v1';
  NEW.created_at_utc := clock_timestamp();
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_field_lineage_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'Field lineage evidence is append-only; UPDATE and DELETE are forbidden'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_field_lineage_evidence ON mfq.field_lineage_evidence;
CREATE TRIGGER trg_mfq_validate_field_lineage_evidence
BEFORE INSERT ON mfq.field_lineage_evidence
FOR EACH ROW EXECUTE FUNCTION mfq.validate_field_lineage_evidence();

DROP TRIGGER IF EXISTS trg_mfq_field_lineage_append_only ON mfq.field_lineage_evidence;
CREATE TRIGGER trg_mfq_field_lineage_append_only
BEFORE UPDATE OR DELETE ON mfq.field_lineage_evidence
FOR EACH ROW EXECUTE FUNCTION mfq.reject_field_lineage_mutation();

ALTER TABLE mfq.field_lineage_evidence ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.field_lineage_evidence FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.field_lineage_evidence TO service_role;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON TABLE mfq.field_lineage_evidence FROM service_role;

REVOKE ALL ON FUNCTION mfq.jsonb_pointer_value(jsonb, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.validate_field_lineage_evidence() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_field_lineage_mutation() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.jsonb_pointer_value(jsonb, text) TO service_role;
GRANT EXECUTE ON FUNCTION mfq.validate_field_lineage_evidence() TO service_role;
GRANT EXECUTE ON FUNCTION mfq.reject_field_lineage_mutation() TO service_role;

COMMENT ON TABLE mfq.field_lineage_evidence IS
'Append-only per-feature provenance. Each feature has an exact Primary row, independently owned Control row, scoped assignments, rights evidence, latest applicable QC audit, point-in-time cutoff, DB-computed JSONB-text SHA-256, and no client write path except service_role.';
COMMENT ON COLUMN mfq.field_lineage_evidence.value_sha256 IS
'SHA-256 of PostgreSQL jsonb::text UTF-8 bytes; canonicalization version is postgres-jsonb-text-v1. This is intentionally DB-computed and is not Python json.dumps canonicalization.';
