-- Enforce exactly one active primary and one active control assignment
-- per sport / competition / field-group / time scope.
-- Forward-only; no source is assigned or approved by this migration.

CREATE TABLE IF NOT EXISTS mfq.source_role_assignments (
  assignment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sport text NOT NULL CHECK (sport = upper(sport)),
  competition_scope text NOT NULL CHECK (length(btrim(competition_scope)) > 0),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  assignment_role text NOT NULL CHECK (assignment_role IN ('primary', 'control')),
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  valid_from_utc timestamptz NOT NULL,
  valid_to_utc timestamptz,
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_role_assignment_period CHECK (
    valid_to_utc IS NULL OR valid_to_utc > valid_from_utc
  )
);

-- Assignment rows remain immutable. A one-way, server-timestamped closure
-- event ends an assignment without rewriting its history and permits a later
-- non-overlapping assignment.
CREATE TABLE IF NOT EXISTS mfq.source_role_assignment_closures (
  closure_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  assignment_id uuid NOT NULL UNIQUE
    REFERENCES mfq.source_role_assignments(assignment_id) ON DELETE RESTRICT,
  closed_at_utc timestamptz NOT NULL,
  reason text NOT NULL CHECK (length(btrim(reason)) > 0),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE OR REPLACE FUNCTION mfq.validate_source_role_assignment_closure()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_valid_from timestamptz;
  v_valid_to timestamptz;
BEGIN
  NEW.closed_at_utc := clock_timestamp();
  NEW.created_at_utc := NEW.closed_at_utc;

  SELECT valid_from_utc, valid_to_utc
    INTO v_valid_from, v_valid_to
  FROM mfq.source_role_assignments
  WHERE assignment_id = NEW.assignment_id;

  IF NOT FOUND OR NEW.closed_at_utc <= v_valid_from
     OR (v_valid_to IS NOT NULL AND NEW.closed_at_utc >= v_valid_to) THEN
    RAISE EXCEPTION 'assignment closure must fall inside an active assignment period'
      USING ERRCODE = '22023';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_role_assignment_closure_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'assignment closure history is append-only'
    USING ERRCODE = '55000';
END;
$function$;

CREATE TRIGGER trg_mfq_validate_source_role_assignment_closure
BEFORE INSERT ON mfq.source_role_assignment_closures
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_role_assignment_closure();

CREATE TRIGGER trg_mfq_source_role_assignment_closures_append_only
BEFORE UPDATE OR DELETE ON mfq.source_role_assignment_closures
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_role_assignment_closure_mutation();

ALTER TABLE mfq.source_role_assignment_closures ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_role_assignment_closures FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_role_assignment_closures TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_role_assignment_closure() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_role_assignment_closure_mutation() FROM PUBLIC, anon, authenticated;

CREATE INDEX IF NOT EXISTS source_role_assignments_scope_lookup_idx
  ON mfq.source_role_assignments
    (sport, competition_scope, field_group, assignment_role, valid_from_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_source_role_assignment()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_owner uuid;
  v_role text;
  v_enabled boolean;
  v_review_id bigint;
  v_status text;
  v_scopes text[];
BEGIN
  -- Serialize all role changes for this sport/field group. This also closes
  -- wildcard-vs-specific and Primary-vs-Control concurrent assignment races.
  PERFORM pg_advisory_xact_lock(hashtext(concat_ws('|', NEW.sport, NEW.field_group)));

  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_owner, v_role, v_enabled, v_review_id, v_status, v_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.source_id;

  IF NOT FOUND OR v_enabled IS DISTINCT FROM true
     OR v_owner IS DISTINCT FROM NEW.upstream_owner_id
     OR v_review_id IS DISTINCT FROM NEW.rights_review_id
     OR v_status IS DISTINCT FROM 'approved' THEN
    RAISE EXCEPTION 'source assignment requires an enabled source with current approved rights and matching owner'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.assignment_role = 'primary' THEN
    IF v_role NOT IN ('primary', 'both')
       OR NOT (coalesce(v_scopes, ARRAY[]::text[]) @> ARRAY[
         'collection', 'storage', 'model_training',
         'prediction_generation', 'public_output', 'commercial_use'
       ]::text[]) THEN
      RAISE EXCEPTION 'primary assignment lacks primary role or full prediction-use rights'
        USING ERRCODE = '42501';
    END IF;
  ELSE
    IF v_role NOT IN ('control', 'both')
       OR NOT (coalesce(v_scopes, ARRAY[]::text[]) @> ARRAY[
         'collection', 'quality_validation'
       ]::text[]) THEN
      RAISE EXCEPTION 'control assignment lacks independent QC role or quality-validation rights'
        USING ERRCODE = '42501';
    END IF;
  END IF;

  IF EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.sport = NEW.sport
      AND a.field_group = NEW.field_group
      AND a.assignment_role = NEW.assignment_role
      AND (a.competition_scope = NEW.competition_scope
           OR a.competition_scope = '*'
           OR NEW.competition_scope = '*')
      AND tstzrange(
            a.valid_from_utc,
            coalesce((SELECT c.closed_at_utc FROM mfq.source_role_assignment_closures c
                      WHERE c.assignment_id = a.assignment_id), a.valid_to_utc),
            '[)'
          ) && tstzrange(NEW.valid_from_utc, NEW.valid_to_utc, '[)')
  ) THEN
    RAISE EXCEPTION 'overlapping source-role assignment: only one primary and one control are allowed per scope'
      USING ERRCODE = '23505';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.sport = NEW.sport
      AND a.field_group = NEW.field_group
      AND (a.competition_scope = NEW.competition_scope
           OR a.competition_scope = '*'
           OR NEW.competition_scope = '*')
      AND tstzrange(
            a.valid_from_utc,
            coalesce((SELECT c.closed_at_utc FROM mfq.source_role_assignment_closures c
                      WHERE c.assignment_id = a.assignment_id), a.valid_to_utc),
            '[)'
          ) && tstzrange(NEW.valid_from_utc, NEW.valid_to_utc, '[)')
      AND a.assignment_role <> NEW.assignment_role
      AND a.upstream_owner_id = NEW.upstream_owner_id
  ) THEN
    RAISE EXCEPTION 'primary and control assignments must have independent upstream owners'
      USING ERRCODE = '23514';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_role_assignment_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'source-role assignment history is append-only; insert a superseding non-overlapping assignment'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_source_role_assignment ON mfq.source_role_assignments;
CREATE TRIGGER trg_mfq_validate_source_role_assignment
BEFORE INSERT ON mfq.source_role_assignments
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_role_assignment();

DROP TRIGGER IF EXISTS trg_mfq_source_role_assignments_append_only ON mfq.source_role_assignments;
CREATE TRIGGER trg_mfq_source_role_assignments_append_only
BEFORE UPDATE OR DELETE ON mfq.source_role_assignments
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_role_assignment_mutation();

ALTER TABLE mfq.source_role_assignments ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_role_assignments FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_role_assignments TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_role_assignment() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_role_assignment_mutation() FROM PUBLIC, anon, authenticated;

-- Every raw feature row must come from the assigned primary for its exact
-- sport / competition / field group / event-time scope.
CREATE OR REPLACE FUNCTION mfq.assert_assigned_primary_source()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_effective_at timestamptz;
  v_field_group text;
  v_owner uuid;
BEGIN
  IF TG_TABLE_NAME = 'entity_match_history' THEN
    v_effective_at := NEW.match_date::timestamp AT TIME ZONE 'UTC';
    v_field_group := 'participant_history';
  ELSIF TG_TABLE_NAME = 'research_observations' THEN
    v_effective_at := NEW.observed_at_utc;
    v_field_group := 'event_facts';
  ELSE
    RAISE EXCEPTION 'unsupported Match-Factor primary-ingestion table';
  END IF;

  SELECT upstream_owner_id INTO v_owner
  FROM mfq.research_sources
  WHERE source_id = NEW.source_id AND enabled IS TRUE;

  IF v_owner IS NULL OR NOT EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'primary'
      AND a.source_id = NEW.source_id
      AND a.upstream_owner_id = v_owner
      AND a.sport = upper(NEW.sport)
      AND a.competition_scope IN (NEW.competition, '*')
      AND a.field_group = v_field_group
      AND a.valid_from_utc <= v_effective_at
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc > v_effective_at)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc <= v_effective_at
      )
      AND EXISTS (
        SELECT 1
        FROM mfq.prediction_eligible_sources p
        JOIN mfq.source_rights_current r ON r.source_id = p.source_id
        WHERE p.source_id = a.source_id
          AND p.upstream_owner_id = a.upstream_owner_id
          AND r.review_id = a.rights_review_id
      )
  ) THEN
    RAISE EXCEPTION 'feature ingestion blocked: source is not the assigned primary for this sport, competition, field group and time'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_entity_history_assigned_primary ON mfq.entity_match_history;
CREATE TRIGGER trg_mfq_entity_history_assigned_primary
BEFORE INSERT ON mfq.entity_match_history
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_primary_source();

DROP TRIGGER IF EXISTS trg_mfq_observations_assigned_primary ON mfq.research_observations;
CREATE TRIGGER trg_mfq_observations_assigned_primary
BEFORE INSERT ON mfq.research_observations
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_primary_source();

-- A QC audit must cover the exact primary/control assignments for its entire
-- scope. Failed/warning audits remain visible as evidence but cannot qualify
-- rows; the verified RPCs continue to fail closed until a superseding pass audit.
CREATE OR REPLACE FUNCTION mfq.assert_assigned_sources_for_qc_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'primary'
      AND a.source_id = NEW.primary_source_id
      AND a.upstream_owner_id = NEW.primary_upstream_owner_id
      AND a.sport = NEW.sport
      AND a.competition_scope IN (NEW.competition_scope, '*')
      AND a.field_group = NEW.field_group
      AND a.valid_from_utc <= NEW.scope_start_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc >= NEW.scope_end_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc < NEW.scope_end_utc
      )
  ) THEN
    RAISE EXCEPTION 'QC audit primary is not assigned for the complete audit scope'
      USING ERRCODE = '42501';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM mfq.source_role_assignments a
    WHERE a.assignment_role = 'control'
      AND a.source_id = NEW.control_source_id
      AND a.upstream_owner_id = NEW.control_upstream_owner_id
      AND a.sport = NEW.sport
      AND a.competition_scope IN (NEW.competition_scope, '*')
      AND a.field_group = NEW.field_group
      AND a.valid_from_utc <= NEW.scope_start_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc >= NEW.scope_end_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id AND c.closed_at_utc < NEW.scope_end_utc
      )
  ) THEN
    RAISE EXCEPTION 'QC audit control is not assigned for the complete audit scope'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_assert_assigned_sources_for_qc_audit ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_assert_assigned_sources_for_qc_audit
BEFORE INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.assert_assigned_sources_for_qc_audit();

REVOKE ALL ON FUNCTION mfq.assert_assigned_primary_source() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.assert_assigned_sources_for_qc_audit() FROM PUBLIC, anon, authenticated;
