-- Append-only QC quarantine events. A later failing audit must supersede
-- an older pass; a passing replacement explicitly resolves open events.

CREATE TABLE IF NOT EXISTS mfq.source_qc_quarantine_events (
  event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  audit_id uuid NOT NULL REFERENCES mfq.source_quality_audits(audit_id) ON DELETE RESTRICT,
  resolves_event_id uuid REFERENCES mfq.source_qc_quarantine_events(event_id) ON DELETE RESTRICT,
  event_type text NOT NULL CHECK (event_type IN ('opened', 'resolved')),
  primary_source_id uuid NOT NULL,
  control_source_id uuid NOT NULL,
  sport text NOT NULL,
  competition_scope text NOT NULL,
  field_group text NOT NULL,
  scope_start_utc timestamptz NOT NULL,
  scope_end_utc timestamptz NOT NULL,
  reason text NOT NULL,
  discrepancy_refs jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(discrepancy_refs) = 'array'),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_qc_quarantine_resolution_reference CHECK (
    (event_type = 'opened' AND resolves_event_id IS NULL)
    OR (event_type = 'resolved' AND resolves_event_id IS NOT NULL)
  )
);

CREATE INDEX IF NOT EXISTS source_qc_quarantine_scope_idx
  ON mfq.source_qc_quarantine_events
    (primary_source_id, sport, competition_scope, field_group, scope_start_utc, scope_end_utc, created_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.record_source_qc_quarantine_event()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_open record;
  v_reason text;
BEGIN
  IF NEW.status <> 'pass' OR NEW.unresolved_material_discrepancies > 0 THEN
    v_reason := format(
      'QC audit status=%s; unresolved_material_discrepancies=%s; discrepancy_count=%s; sample_size=%s',
      NEW.status, NEW.unresolved_material_discrepancies, NEW.discrepancy_count, NEW.sample_size
    );
    INSERT INTO mfq.source_qc_quarantine_events (
      audit_id, event_type, primary_source_id, control_source_id, sport,
      competition_scope, field_group, scope_start_utc, scope_end_utc,
      reason, discrepancy_refs
    ) VALUES (
      NEW.audit_id, 'opened', NEW.primary_source_id, NEW.control_source_id,
      NEW.sport, NEW.competition_scope, NEW.field_group,
      NEW.scope_start_utc, NEW.scope_end_utc, v_reason, NEW.discrepancy_refs
    );
  ELSE
    FOR v_open IN
      SELECT opened.event_id
      FROM mfq.source_qc_quarantine_events opened
      WHERE opened.event_type = 'opened'
        AND opened.primary_source_id = NEW.primary_source_id
        AND opened.sport = NEW.sport
        AND opened.competition_scope = NEW.competition_scope
        AND opened.field_group = NEW.field_group
        AND opened.scope_start_utc = NEW.scope_start_utc
        AND opened.scope_end_utc = NEW.scope_end_utc
        AND NOT EXISTS (
          SELECT 1
          FROM mfq.source_qc_quarantine_events resolved
          WHERE resolved.event_type = 'resolved'
            AND resolved.resolves_event_id = opened.event_id
        )
    LOOP
      INSERT INTO mfq.source_qc_quarantine_events (
        audit_id, resolves_event_id, event_type, primary_source_id,
        control_source_id, sport, competition_scope, field_group,
        scope_start_utc, scope_end_utc, reason, discrepancy_refs
      ) VALUES (
        NEW.audit_id, v_open.event_id, 'resolved', NEW.primary_source_id,
        NEW.control_source_id, NEW.sport, NEW.competition_scope,
        NEW.field_group, NEW.scope_start_utc, NEW.scope_end_utc,
        'Superseded by a passing QC audit with zero unresolved material discrepancies.',
        NEW.discrepancy_refs
      );
    END LOOP;
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_qc_quarantine_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'QC quarantine history is append-only'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_record_source_qc_quarantine ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_record_source_qc_quarantine
AFTER INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.record_source_qc_quarantine_event();

DROP TRIGGER IF EXISTS trg_mfq_source_qc_quarantine_append_only ON mfq.source_qc_quarantine_events;
CREATE TRIGGER trg_mfq_source_qc_quarantine_append_only
BEFORE UPDATE OR DELETE ON mfq.source_qc_quarantine_events
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_qc_quarantine_mutation();

ALTER TABLE mfq.source_qc_quarantine_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_qc_quarantine_events FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_qc_quarantine_events TO service_role;
REVOKE ALL ON FUNCTION mfq.record_source_qc_quarantine_event() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_qc_quarantine_mutation() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE VIEW mfq.source_qc_quarantine_current
WITH (security_invoker = true)
AS
SELECT
  latest.event_id,
  latest.audit_id,
  latest.primary_source_id,
  latest.control_source_id,
  latest.sport,
  latest.competition_scope,
  latest.field_group,
  latest.scope_start_utc,
  latest.scope_end_utc,
  latest.reason,
  latest.discrepancy_refs,
  latest.created_at_utc
FROM (
  SELECT DISTINCT ON (e.primary_source_id, e.sport, e.competition_scope,
                      e.field_group, e.scope_start_utc, e.scope_end_utc)
    e.*
  FROM mfq.source_qc_quarantine_events e
  ORDER BY e.primary_source_id, e.sport, e.competition_scope,
           e.field_group, e.scope_start_utc, e.scope_end_utc,
           e.created_at_utc DESC, e.event_id DESC
) latest
WHERE latest.event_type = 'opened';

REVOKE ALL ON TABLE mfq.source_qc_quarantine_current FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.source_qc_quarantine_current TO service_role;

-- A referenced pass audit is not usable if a later applicable audit
-- (including warning/fail) existed by the prediction cutoff.
CREATE OR REPLACE FUNCTION mfq.assert_archive_latest_qc_audit()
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
      IF NOT FOUND THEN
        RAISE EXCEPTION 'archive references an unknown QC audit'
          USING ERRCODE = '42501';
      END IF;
      IF EXISTS (
        SELECT 1
        FROM mfq.source_quality_audits newer
        WHERE newer.primary_source_id = v_primary_id
          AND newer.sport = v_audit_row.sport
          AND newer.field_group = v_audit_row.field_group
          AND newer.competition_scope IN (v_audit->>'competition', '*')
          AND newer.scope_start_utc <= v_captured_at
          AND newer.scope_end_utc >= v_captured_at
          AND newer.checked_at_utc > v_audit_row.checked_at_utc
          AND newer.checked_at_utc <= NEW.prediction_time_utc
      ) THEN
        RAISE EXCEPTION 'archive references a stale QC audit superseded before the prediction cutoff'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.assert_archive_latest_qc_audit() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.assert_archive_latest_qc_audit() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_latest_qc_audit ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_latest_qc_audit
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.assert_archive_latest_qc_audit();
