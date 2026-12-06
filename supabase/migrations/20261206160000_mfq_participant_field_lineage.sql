-- Source-role assignments participate in historical as-of decisions.
-- Stamp their creation time before the existing validation trigger runs.
CREATE OR REPLACE FUNCTION mfq.stamp_source_role_assignment_creation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  NEW.created_at_utc := clock_timestamp();
  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_stamp_source_role_assignment_creation
  ON mfq.source_role_assignments;
CREATE TRIGGER trg_mfq_stamp_source_role_assignment_creation
BEFORE INSERT ON mfq.source_role_assignments
FOR EACH ROW EXECUTE FUNCTION mfq.stamp_source_role_assignment_creation();

REVOKE ALL ON FUNCTION mfq.stamp_source_role_assignment_creation()
  FROM PUBLIC, anon, authenticated;

-- Stamp the chronology fields used by as-of gates. Caller-supplied creation
-- timestamps on rights/quarantine records must never be able to backdate a decision.
CREATE OR REPLACE FUNCTION mfq.stamp_source_rights_review_creation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  NEW.created_at_utc := clock_timestamp();
  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_stamp_source_rights_review_creation
  ON mfq.source_rights_reviews;
CREATE TRIGGER trg_mfq_stamp_source_rights_review_creation
BEFORE INSERT ON mfq.source_rights_reviews
FOR EACH ROW EXECUTE FUNCTION mfq.stamp_source_rights_review_creation();

CREATE OR REPLACE FUNCTION mfq.stamp_source_qc_quarantine_creation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  NEW.created_at_utc := clock_timestamp();
  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_stamp_source_qc_quarantine_creation
  ON mfq.source_qc_quarantine_events;
CREATE TRIGGER trg_mfq_stamp_source_qc_quarantine_creation
BEFORE INSERT ON mfq.source_qc_quarantine_events
FOR EACH ROW EXECUTE FUNCTION mfq.stamp_source_qc_quarantine_creation();

REVOKE ALL ON FUNCTION mfq.stamp_source_rights_review_creation()
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.stamp_source_qc_quarantine_creation()
  FROM PUBLIC, anon, authenticated;

-- Participant-history field lineage without duplicating the canonical parent row.
-- Each source-homogeneous batch is tied to one history record and one role.
-- Each feature evidence row atomically pairs Primary and Control values for
-- the same field path; Control's raw value is hashed and discarded before storage.
-- No rights are approved and no historical data is backfilled by this migration.

CREATE TABLE IF NOT EXISTS mfq.participant_history_ingest_batches (
  batch_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  history_id uuid NOT NULL REFERENCES mfq.entity_match_history(history_id) ON DELETE RESTRICT,
  batch_role text NOT NULL CHECK (batch_role IN ('primary', 'control')),
  sport text NOT NULL CHECK (sport = upper(sport)),
  competition text NOT NULL CHECK (length(btrim(competition)) > 0),
  canonical_event_key text NOT NULL CHECK (length(btrim(canonical_event_key)) > 0),
  canonical_entity_key text NOT NULL CHECK (length(btrim(canonical_entity_key)) > 0),
  source_participant_id text NOT NULL CHECK (length(btrim(source_participant_id)) > 0),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  assignment_id uuid NOT NULL REFERENCES mfq.source_role_assignments(assignment_id) ON DELETE RESTRICT,
  rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  source_url text NOT NULL CHECK (source_url ~ '^https://'),
  source_event_id text NOT NULL CHECK (length(btrim(source_event_id)) > 0),
  source_published_at_utc timestamptz,
  source_updated_at_utc timestamptz,
  raw_payload_sha256 text NOT NULL CHECK (raw_payload_sha256 ~ '^[0-9a-f]{64}$'),
  importer_repository text NOT NULL CHECK (length(btrim(importer_repository)) > 0),
  importer_commit_sha text NOT NULL CHECK (importer_commit_sha ~ '^[0-9a-f]{40,64}$'),
  workflow_run_id text,
  workflow_run_url text,
  retrieval_adapter text NOT NULL CHECK (length(btrim(retrieval_adapter)) > 0),
  adapter_version text NOT NULL CHECK (length(btrim(adapter_version)) > 0),
  batch_status text NOT NULL CHECK (batch_status IN ('accepted', 'quarantined')),
  retrieved_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX IF NOT EXISTS participant_history_batches_lookup_idx
  ON mfq.participant_history_ingest_batches
    (history_id, batch_role, field_group, retrieved_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_participant_history_ingest_batch()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_history mfq.entity_match_history%ROWTYPE;
  v_assignment mfq.source_role_assignments%ROWTYPE;
  v_source mfq.research_sources%ROWTYPE;
  v_review mfq.source_rights_reviews%ROWTYPE;
  v_effective_at timestamptz;
  v_required_scopes text[];
BEGIN
  NEW.retrieved_at_utc := clock_timestamp();
  NEW.created_at_utc := NEW.retrieved_at_utc;

  SELECT * INTO v_history
  FROM mfq.entity_match_history
  WHERE history_id = NEW.history_id;
  IF NOT FOUND
     OR v_history.sport <> NEW.sport
     OR v_history.competition <> NEW.competition
     OR v_history.canonical_event_key IS DISTINCT FROM NEW.canonical_event_key
     OR v_history.canonical_entity_key IS DISTINCT FROM NEW.canonical_entity_key THEN
    RAISE EXCEPTION 'participant batch does not match the canonical history record'
      USING ERRCODE = '23514';
  END IF;

  v_effective_at := v_history.match_date::timestamp AT TIME ZONE 'UTC';

  SELECT * INTO v_assignment
  FROM mfq.source_role_assignments
  WHERE assignment_id = NEW.assignment_id;
  SELECT * INTO v_source
  FROM mfq.research_sources
  WHERE source_id = NEW.source_id;
  SELECT * INTO v_review
  FROM mfq.source_rights_reviews
  WHERE review_id = NEW.rights_review_id;

  IF v_assignment.assignment_id IS NULL
     OR v_source.source_id IS NULL
     OR v_review.review_id IS NULL
     OR v_assignment.assignment_role <> NEW.batch_role
     OR v_assignment.source_id <> NEW.source_id
     OR v_assignment.upstream_owner_id <> NEW.upstream_owner_id
     OR v_assignment.rights_review_id <> NEW.rights_review_id
     OR v_assignment.sport <> NEW.sport
     OR v_assignment.competition_scope NOT IN (NEW.competition, '*')
     OR v_assignment.field_group <> NEW.field_group
     OR v_assignment.created_at_utc > NEW.retrieved_at_utc
     OR v_assignment.valid_from_utc > v_effective_at
     OR (v_assignment.valid_to_utc IS NOT NULL AND v_assignment.valid_to_utc <= v_effective_at)
     OR v_source.upstream_owner_id <> NEW.upstream_owner_id
     OR v_source.enabled IS DISTINCT FROM true
     OR v_review.source_id <> NEW.source_id
     OR v_review.review_status <> 'approved'
     OR v_review.created_at_utc > NEW.retrieved_at_utc
     OR EXISTS (
       SELECT 1 FROM mfq.source_role_assignment_closures c
       WHERE c.assignment_id = NEW.assignment_id
         AND c.closed_at_utc <= v_effective_at
     )
     OR EXISTS (
       SELECT 1 FROM mfq.source_rights_reviews newer
       WHERE newer.source_id = NEW.source_id
         AND newer.review_id > NEW.rights_review_id
         AND newer.created_at_utc <= NEW.retrieved_at_utc
     ) THEN
    RAISE EXCEPTION 'participant batch source, owner, role assignment or rights review is inconsistent'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.batch_role = 'primary' THEN
    v_required_scopes := ARRAY[
      'collection','storage','model_training','prediction_generation',
      'public_output','commercial_use'
    ]::text[];
  ELSE
    -- Control payload bytes are not retained. Only the field-value digest is
    -- retained for quality validation, so Control storage rights are not assumed.
    v_required_scopes := ARRAY['collection','quality_validation']::text[];
  END IF;

  IF NOT (v_review.permitted_use_scopes @> v_required_scopes) THEN
    RAISE EXCEPTION 'participant batch rights do not authorize the requested Primary or Control use'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.source_published_at_utc > NEW.retrieved_at_utc
     OR NEW.source_updated_at_utc > NEW.retrieved_at_utc THEN
    RAISE EXCEPTION 'publisher timestamps cannot be later than server retrieval time'
      USING ERRCODE = '22023';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_participant_history_batch_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'participant ingestion manifests are append-only'
    USING ERRCODE = '55000';
END;
$function$;

CREATE TRIGGER trg_mfq_validate_participant_history_ingest_batch
BEFORE INSERT ON mfq.participant_history_ingest_batches
FOR EACH ROW EXECUTE FUNCTION mfq.validate_participant_history_ingest_batch();

CREATE TRIGGER trg_mfq_participant_history_batches_append_only
BEFORE UPDATE OR DELETE ON mfq.participant_history_ingest_batches
FOR EACH ROW EXECUTE FUNCTION mfq.reject_participant_history_batch_mutation();

ALTER TABLE mfq.participant_history_ingest_batches ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.participant_history_ingest_batches FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.participant_history_ingest_batches TO service_role;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON TABLE mfq.participant_history_ingest_batches FROM service_role;

CREATE TABLE IF NOT EXISTS mfq.participant_history_field_evidence (
  evidence_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  history_id uuid NOT NULL REFERENCES mfq.entity_match_history(history_id) ON DELETE RESTRICT,
  field_path text NOT NULL CHECK (field_path ~ '^(/([^~]|~[01])*)+$'),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  primary_batch_id uuid NOT NULL REFERENCES mfq.participant_history_ingest_batches(batch_id) ON DELETE RESTRICT,
  control_batch_id uuid NOT NULL REFERENCES mfq.participant_history_ingest_batches(batch_id) ON DELETE RESTRICT,
  primary_payload_pointer text NOT NULL CHECK (primary_payload_pointer ~ '^(/([^~]|~[01])*)+$'),
  control_payload_pointer text NOT NULL CHECK (control_payload_pointer ~ '^(/([^~]|~[01])*)+$'),
  qc_audit_id uuid NOT NULL REFERENCES mfq.source_quality_audits(audit_id) ON DELETE RESTRICT,
  primary_field_value jsonb NOT NULL,
  -- Supplied transiently by the importer. The BEFORE INSERT trigger compares
  -- and hashes it, then sets it NULL so Control payload values are not retained.
  control_field_value jsonb,
  control_value_sha256 text CHECK (
    control_value_sha256 IS NULL OR control_value_sha256 ~ '^[0-9a-f]{64}$'
  ),
  value_sha256 text NOT NULL CHECK (value_sha256 ~ '^[0-9a-f]{64}$'),
  canonicalization_version text NOT NULL DEFAULT 'postgres-jsonb-text-v1'
    CHECK (canonicalization_version = 'postgres-jsonb-text-v1'),
  observed_at_utc timestamptz NOT NULL,
  as_of_utc timestamptz NOT NULL,
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT participant_field_exact_scope CHECK (field_group = field_path),
  CONSTRAINT participant_field_distinct_batches CHECK (primary_batch_id <> control_batch_id),
  CONSTRAINT participant_field_control_not_retained CHECK (control_field_value IS NULL),
  CONSTRAINT participant_field_control_hash_required CHECK (control_value_sha256 IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS participant_history_field_evidence_lookup_idx
  ON mfq.participant_history_field_evidence
    (history_id, field_path, as_of_utc DESC, created_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_participant_history_field_evidence()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_history mfq.entity_match_history%ROWTYPE;
  v_primary_batch mfq.participant_history_ingest_batches%ROWTYPE;
  v_control_batch mfq.participant_history_ingest_batches%ROWTYPE;
  v_primary_assignment mfq.source_role_assignments%ROWTYPE;
  v_control_assignment mfq.source_role_assignments%ROWTYPE;
  v_audit mfq.source_quality_audits%ROWTYPE;
  v_effective_at timestamptz;
  v_primary_hash text;
  v_control_hash text;
  v_required_primary_scopes text[] := ARRAY[
    'collection','storage','model_training','prediction_generation',
    'public_output','commercial_use'
  ]::text[];
  v_required_control_scopes text[] := ARRAY['collection','quality_validation']::text[];
BEGIN
  NEW.created_at_utc := clock_timestamp();

  IF NEW.as_of_utc > NEW.created_at_utc THEN
    RAISE EXCEPTION 'participant field as-of cutoff cannot be in the future'
      USING ERRCODE = '22023';
  END IF;

  SELECT * INTO v_history
  FROM mfq.entity_match_history
  WHERE history_id = NEW.history_id;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'canonical participant history record does not exist'
      USING ERRCODE = '23503';
  END IF;
  v_effective_at := v_history.match_date::timestamp AT TIME ZONE 'UTC';
  NEW.observed_at_utc := v_effective_at;

  SELECT * INTO v_primary_batch
  FROM mfq.participant_history_ingest_batches
  WHERE batch_id = NEW.primary_batch_id;
  SELECT * INTO v_control_batch
  FROM mfq.participant_history_ingest_batches
  WHERE batch_id = NEW.control_batch_id;

  IF v_primary_batch.batch_id IS NULL
     OR v_control_batch.batch_id IS NULL
     OR v_primary_batch.history_id <> NEW.history_id
     OR v_control_batch.history_id <> NEW.history_id
     OR v_primary_batch.batch_role <> 'primary'
     OR v_control_batch.batch_role <> 'control'
     OR v_primary_batch.batch_status <> 'accepted'
     OR v_control_batch.batch_status <> 'accepted'
     OR v_primary_batch.sport <> v_history.sport
     OR v_control_batch.sport <> v_history.sport
     OR v_primary_batch.competition <> v_history.competition
     OR v_control_batch.competition <> v_history.competition
     OR v_primary_batch.field_group <> NEW.field_group
     OR v_control_batch.field_group <> NEW.field_group
     OR v_primary_batch.retrieved_at_utc > NEW.as_of_utc
     OR v_control_batch.retrieved_at_utc > NEW.as_of_utc
     OR v_primary_batch.created_at_utc > NEW.as_of_utc
     OR v_control_batch.created_at_utc > NEW.as_of_utc
     OR (v_primary_batch.source_published_at_utc IS NOT NULL
         AND v_primary_batch.source_published_at_utc > NEW.as_of_utc)
     OR (v_primary_batch.source_updated_at_utc IS NOT NULL
         AND v_primary_batch.source_updated_at_utc > NEW.as_of_utc)
     OR (v_control_batch.source_published_at_utc IS NOT NULL
         AND v_control_batch.source_published_at_utc > NEW.as_of_utc)
     OR (v_control_batch.source_updated_at_utc IS NOT NULL
         AND v_control_batch.source_updated_at_utc > NEW.as_of_utc) THEN
    RAISE EXCEPTION 'Primary/Control manifests do not match the history, field scope or as-of cutoff'
      USING ERRCODE = '42501';
  END IF;

  SELECT * INTO v_primary_assignment
  FROM mfq.source_role_assignments
  WHERE assignment_id = v_primary_batch.assignment_id;
  SELECT * INTO v_control_assignment
  FROM mfq.source_role_assignments
  WHERE assignment_id = v_control_batch.assignment_id;

  IF v_primary_assignment.assignment_id IS NULL
     OR v_control_assignment.assignment_id IS NULL
     OR v_primary_assignment.assignment_role <> 'primary'
     OR v_control_assignment.assignment_role <> 'control'
     OR v_primary_assignment.source_id <> v_primary_batch.source_id
     OR v_control_assignment.source_id <> v_control_batch.source_id
     OR v_primary_assignment.upstream_owner_id <> v_primary_batch.upstream_owner_id
     OR v_control_assignment.upstream_owner_id <> v_control_batch.upstream_owner_id
     OR v_primary_assignment.rights_review_id <> v_primary_batch.rights_review_id
     OR v_control_assignment.rights_review_id <> v_control_batch.rights_review_id
     OR v_primary_assignment.sport <> v_history.sport
     OR v_control_assignment.sport <> v_history.sport
     OR v_primary_assignment.field_group <> NEW.field_group
     OR v_control_assignment.field_group <> NEW.field_group
     OR v_primary_assignment.competition_scope NOT IN (v_history.competition, '*')
     OR v_control_assignment.competition_scope NOT IN (v_history.competition, '*')
     OR v_primary_assignment.created_at_utc > NEW.as_of_utc
     OR v_control_assignment.created_at_utc > NEW.as_of_utc
     OR v_primary_assignment.valid_from_utc > v_effective_at
     OR (v_primary_assignment.valid_to_utc IS NOT NULL
         AND v_primary_assignment.valid_to_utc <= v_effective_at)
     OR v_control_assignment.valid_from_utc > v_effective_at
     OR (v_control_assignment.valid_to_utc IS NOT NULL
         AND v_control_assignment.valid_to_utc <= v_effective_at)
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
    RAISE EXCEPTION 'Primary/Control assignments are invalid for this history field and event time'
      USING ERRCODE = '42501';
  END IF;

  IF v_primary_assignment.upstream_owner_id = v_control_assignment.upstream_owner_id
     OR v_primary_batch.source_id = v_control_batch.source_id THEN
    RAISE EXCEPTION 'Primary and Control must be different sources with independent upstream owners'
      USING ERRCODE = '23514';
  END IF;

  SELECT * INTO v_audit
  FROM mfq.source_quality_audits
  WHERE audit_id = NEW.qc_audit_id;

  IF NOT FOUND
     OR v_audit.primary_source_id <> v_primary_batch.source_id
     OR v_audit.control_source_id <> v_control_batch.source_id
     OR v_audit.primary_upstream_owner_id <> v_primary_batch.upstream_owner_id
     OR v_audit.control_upstream_owner_id <> v_control_batch.upstream_owner_id
     OR v_audit.primary_rights_review_id <> v_primary_batch.rights_review_id
     OR v_audit.control_rights_review_id <> v_control_batch.rights_review_id
     OR v_audit.sport <> v_history.sport
     OR v_audit.competition_scope NOT IN (v_history.competition, '*')
     OR v_audit.field_group <> NEW.field_group
     OR v_audit.scope_start_utc > v_effective_at
     OR v_audit.scope_end_utc <= v_effective_at
     OR v_audit.status <> 'pass'
     OR v_audit.unresolved_material_discrepancies <> 0
     OR v_audit.checked_at_utc > NEW.as_of_utc
     OR v_audit.expires_at_utc <= NEW.as_of_utc THEN
    RAISE EXCEPTION 'QC audit does not qualify the exact participant field Primary/Control pair'
      USING ERRCODE = '42501';
  END IF;

  IF EXISTS (
    SELECT 1 FROM mfq.source_quality_audits newer
    WHERE newer.primary_source_id = v_audit.primary_source_id
      AND newer.sport = v_audit.sport
      AND newer.competition_scope = v_audit.competition_scope
      AND newer.field_group = v_audit.field_group
      AND newer.scope_start_utc = v_audit.scope_start_utc
      AND newer.scope_end_utc = v_audit.scope_end_utc
      AND newer.checked_at_utc > v_audit.checked_at_utc
      AND newer.checked_at_utc <= NEW.as_of_utc
  ) THEN
    RAISE EXCEPTION 'participant field QC audit is not the latest audit at the requested cutoff'
      USING ERRCODE = '42501';
  END IF;

  IF EXISTS (
    SELECT 1 FROM mfq.source_qc_quarantine_events q
    WHERE q.primary_source_id = v_primary_batch.source_id
      AND q.sport = v_history.sport
      AND q.competition_scope IN (v_history.competition, '*')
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
    RAISE EXCEPTION 'participant field is inside an unresolved QC quarantine window'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_rights_reviews r
    WHERE r.review_id = v_primary_batch.rights_review_id
      AND r.source_id = v_primary_batch.source_id
      AND r.review_status = 'approved'
      AND r.permitted_use_scopes @> v_required_primary_scopes
      AND r.created_at_utc <= NEW.as_of_utc
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = r.source_id
          AND newer.review_id > r.review_id
          AND newer.created_at_utc <= NEW.as_of_utc
      )
  ) OR NOT EXISTS (
    SELECT 1 FROM mfq.source_rights_reviews r
    WHERE r.review_id = v_control_batch.rights_review_id
      AND r.source_id = v_control_batch.source_id
      AND r.review_status = 'approved'
      AND r.permitted_use_scopes @> v_required_control_scopes
      AND r.created_at_utc <= NEW.as_of_utc
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_rights_reviews newer
        WHERE newer.source_id = r.source_id
          AND newer.review_id > r.review_id
          AND newer.created_at_utc <= NEW.as_of_utc
      )
  ) THEN
    RAISE EXCEPTION 'participant field Primary/Control rights are not current and approved for their exact uses'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.as_of_utc < v_effective_at
     OR (NEW.primary_field_value IS NULL)
     OR (NEW.control_field_value IS NULL) THEN
    RAISE EXCEPTION 'participant field evidence is incomplete or predates the event'
      USING ERRCODE = '22023';
  END IF;

  v_primary_hash := encode(sha256(convert_to(NEW.primary_field_value::text, 'UTF8')), 'hex');
  v_control_hash := encode(sha256(convert_to(NEW.control_field_value::text, 'UTF8')), 'hex');

  IF NEW.primary_field_value IS DISTINCT FROM NEW.control_field_value THEN
    RAISE EXCEPTION 'Primary and Control values disagree for participant field %', NEW.field_path
      USING ERRCODE = '23514';
  END IF;

  NEW.value_sha256 := v_primary_hash;
  NEW.control_value_sha256 := v_control_hash;
  NEW.canonicalization_version := 'postgres-jsonb-text-v1';
  NEW.control_field_value := NULL;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_participant_history_field_evidence_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'participant field evidence is append-only'
    USING ERRCODE = '55000';
END;
$function$;

CREATE TRIGGER trg_mfq_validate_participant_history_field_evidence
BEFORE INSERT ON mfq.participant_history_field_evidence
FOR EACH ROW EXECUTE FUNCTION mfq.validate_participant_history_field_evidence();

CREATE TRIGGER trg_mfq_participant_history_field_evidence_append_only
BEFORE UPDATE OR DELETE ON mfq.participant_history_field_evidence
FOR EACH ROW EXECUTE FUNCTION mfq.reject_participant_history_field_evidence_mutation();

ALTER TABLE mfq.participant_history_field_evidence ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.participant_history_field_evidence FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.participant_history_field_evidence TO service_role;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON TABLE mfq.participant_history_field_evidence FROM service_role;

REVOKE ALL ON FUNCTION mfq.validate_participant_history_ingest_batch() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_participant_history_batch_mutation() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.validate_participant_history_field_evidence() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_participant_history_field_evidence_mutation() FROM PUBLIC, anon, authenticated;

-- Service-role ingestion is append-only for every chronology-bearing
-- provenance control table. Triggers alone do not protect against TRUNCATE.
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
  ON TABLE mfq.source_role_assignments,
            mfq.source_role_assignment_closures,
            mfq.source_rights_reviews,
            mfq.source_quality_audits,
            mfq.source_qc_quarantine_events
  FROM service_role;

COMMENT ON TABLE mfq.participant_history_ingest_batches IS
'Append-only source-homogeneous participant-history batch manifest. One row binds one canonical history event, one actual publisher/owner, one role assignment, one rights review and one immutable raw-payload digest. Adapter identity is metadata only.';
COMMENT ON TABLE mfq.participant_history_field_evidence IS
'Append-only per-field Primary/Control evidence against one canonical history row. Primary value is retained; Control value is compared and hashed in the insert trigger, then discarded. No duplicate parent history row is required.';
