-- Enforce the one-Primary + one-independent-Control contract at archive write time.
-- Control evidence is audit-only and is never included in the feature-source list.

CREATE OR REPLACE FUNCTION mfq.source_role_assignment_is_active(
  p_source_id uuid,
  p_owner_id uuid,
  p_sport text,
  p_competition text,
  p_field_group text,
  p_role text,
  p_at_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT EXISTS (
    SELECT 1
    FROM mfq.source_role_assignments a
    WHERE a.source_id = p_source_id
      AND a.upstream_owner_id = p_owner_id
      AND a.sport = upper(p_sport)
      AND a.competition_scope IN (p_competition, '*')
      AND a.field_group = p_field_group
      AND a.assignment_role = p_role
      AND a.valid_from_utc <= p_at_utc
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc > p_at_utc)
      AND NOT EXISTS (
        SELECT 1 FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id
          AND c.closed_at_utc <= p_at_utc
      )
      AND (
        (p_role = 'primary' AND EXISTS (
          SELECT 1 FROM mfq.prediction_eligible_sources e
          WHERE e.source_id = a.source_id
            AND e.upstream_owner_id = a.upstream_owner_id
            AND e.rights_review_id = a.rights_review_id
        ))
        OR
        (p_role = 'control' AND EXISTS (
          SELECT 1 FROM mfq.quality_control_eligible_sources e
          WHERE e.source_id = a.source_id
            AND e.upstream_owner_id = a.upstream_owner_id
            AND e.rights_review_id = a.rights_review_id
        ))
      )
  );
$function$;

REVOKE ALL ON FUNCTION mfq.source_role_assignment_is_active(uuid,uuid,text,text,text,text,timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.source_role_assignment_is_active(uuid,uuid,text,text,text,text,timestamptz)
  TO service_role;

CREATE OR REPLACE FUNCTION mfq.assert_archive_primary_qc_assignments()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_primary_id uuid;
  v_audit_id uuid;
  v_captured_at timestamptz;
  v_audit_row mfq.source_quality_audits%ROWTYPE;
BEGIN
  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_primary_id := nullif(v_item->>'source_id','')::uuid;
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      SELECT * INTO v_audit_row
      FROM mfq.source_quality_audits
      WHERE audit_id = v_audit_id;
      IF NOT FOUND OR v_audit_row.primary_source_id <> v_primary_id
         OR v_audit_row.sport <> NEW.sport
         OR v_audit_row.field_group <> v_audit->>'field_group'
         OR v_audit_row.competition_scope NOT IN (v_audit->>'competition', '*') THEN
        RAISE EXCEPTION 'archive QC audit does not match the primary source and declared scope'
          USING ERRCODE = '42501';
      END IF;
      IF NOT mfq.source_role_assignment_is_active(
        v_primary_id, v_audit_row.primary_upstream_owner_id,
        NEW.sport, v_audit->>'competition', v_audit->>'field_group',
        'primary', v_captured_at
      ) THEN
        RAISE EXCEPTION 'archive feature source is not the assigned Primary for its exact scope'
          USING ERRCODE = '42501';
      END IF;
      IF NOT mfq.source_role_assignment_is_active(
        v_audit_row.control_source_id, v_audit_row.control_upstream_owner_id,
        NEW.sport, v_audit_row.competition_scope, v_audit_row.field_group,
        'control', v_audit_row.scope_start_utc
      ) OR NOT mfq.source_role_assignment_is_active(
        v_audit_row.control_source_id, v_audit_row.control_upstream_owner_id,
        NEW.sport, v_audit_row.competition_scope, v_audit_row.field_group,
        'control', v_audit_row.scope_end_utc - interval '1 microsecond'
      ) THEN
        RAISE EXCEPTION 'archive QC evidence is not backed by the assigned independent Control for the complete scope'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.assert_archive_primary_qc_assignments() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.assert_archive_primary_qc_assignments() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_assigned_primary_qc ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_assigned_primary_qc
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.assert_archive_primary_qc_assignments();
