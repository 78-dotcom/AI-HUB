-- Enforce event-time Primary AND Control assignments on every verified read.
-- Assignment validity may describe historical coverage for present-day history
-- reconstruction, but its server-stamped creation time prevents use before it
-- actually existed at a historical prediction cutoff.
-- Existing raw rows remain untouched.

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

CREATE OR REPLACE FUNCTION mfq.source_assignment_valid_at(
  p_sport text,
  p_competition text,
  p_field_group text,
  p_source_id uuid,
  p_owner_id uuid,
  p_role text,
  p_effective_at timestamptz,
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
    FROM mfq.source_role_assignments a
    WHERE a.sport = upper(btrim(p_sport))
      AND a.competition_scope IN (p_competition, '*')
      AND a.field_group = p_field_group
      AND a.source_id = p_source_id
      AND a.upstream_owner_id = p_owner_id
      AND a.assignment_role = p_role
      -- The assignment must have existed by the requested prediction
      -- cutoff. It need not predate the historical match: backfilled history
      -- can be used for present-day forecasts, but never for earlier cutoffs.
      AND a.created_at_utc <= p_as_of_utc
      AND a.valid_from_utc <= p_effective_at
      AND (a.valid_to_utc IS NULL OR a.valid_to_utc > p_effective_at)
      AND NOT EXISTS (
        SELECT 1
        FROM mfq.source_role_assignment_closures c
        WHERE c.assignment_id = a.assignment_id
          AND c.closed_at_utc <= p_effective_at
      )
  );
$function$;

REVOKE ALL ON FUNCTION mfq.stamp_source_role_assignment_creation()
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.source_assignment_valid_at(
  text, text, text, uuid, uuid, text, timestamptz, timestamptz
) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.source_assignment_valid_at(
  text, text, text, uuid, uuid, text, timestamptz, timestamptz
) TO service_role;

-- Archive writes must obey the same historical as-of rule as verified reads.
-- An assignment may describe historical data coverage, but it must already
-- have been recorded by the prediction timestamp being archived.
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
  v_captured_at timestamptz;
  v_audit_row mfq.source_quality_audits%ROWTYPE;
BEGIN
  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_primary_id := nullif(v_item->>'source_id','')::uuid;
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;

    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      SELECT * INTO v_audit_row
      FROM mfq.source_quality_audits
      WHERE audit_id = nullif(v_audit->>'audit_id','')::uuid;

      IF NOT FOUND
         OR v_audit_row.primary_source_id <> v_primary_id
         OR v_audit_row.sport <> NEW.sport
         OR v_audit_row.field_group <> v_audit->>'field_group'
         OR v_audit_row.competition_scope NOT IN (v_audit->>'competition', '*')
         OR v_audit_row.checked_at_utc > NEW.prediction_time_utc
         OR v_audit_row.expires_at_utc <= NEW.prediction_time_utc THEN
        RAISE EXCEPTION 'archive QC audit is missing, mismatched, or not valid at prediction time'
          USING ERRCODE = '42501';
      END IF;

      IF NOT mfq.source_role_assignment_is_active(
        v_primary_id, v_audit_row.primary_upstream_owner_id,
        NEW.sport, v_audit->>'competition', v_audit->>'field_group',
        'primary', v_captured_at
      ) OR NOT EXISTS (
        SELECT 1
        FROM mfq.source_role_assignments a
        WHERE a.assignment_role = 'primary'
          AND a.source_id = v_primary_id
          AND a.upstream_owner_id = v_audit_row.primary_upstream_owner_id
          AND a.sport = upper(NEW.sport)
          AND a.competition_scope IN (v_audit->>'competition', '*')
          AND a.field_group = v_audit->>'field_group'
          AND a.created_at_utc <= NEW.prediction_time_utc
          AND a.valid_from_utc <= v_captured_at
          AND (a.valid_to_utc IS NULL OR a.valid_to_utc > v_captured_at)
          AND NOT EXISTS (
            SELECT 1 FROM mfq.source_role_assignment_closures c
            WHERE c.assignment_id = a.assignment_id
              AND c.closed_at_utc <= v_captured_at
          )
      ) THEN
        RAISE EXCEPTION 'archive feature source assignment did not exist by prediction time or did not cover capture time'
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
      ) OR NOT EXISTS (
        SELECT 1
        FROM mfq.source_role_assignments a
        WHERE a.assignment_role = 'control'
          AND a.source_id = v_audit_row.control_source_id
          AND a.upstream_owner_id = v_audit_row.control_upstream_owner_id
          AND a.sport = upper(NEW.sport)
          AND a.competition_scope IN (v_audit_row.competition_scope, '*')
          AND a.field_group = v_audit_row.field_group
          AND a.created_at_utc <= NEW.prediction_time_utc
          AND a.valid_from_utc <= v_audit_row.scope_start_utc
          AND (a.valid_to_utc IS NULL OR a.valid_to_utc >= v_audit_row.scope_end_utc)
          AND NOT EXISTS (
            SELECT 1 FROM mfq.source_role_assignment_closures c
            WHERE c.assignment_id = a.assignment_id
              AND c.closed_at_utc < v_audit_row.scope_end_utc
          )
      ) THEN
        RAISE EXCEPTION 'archive independent Control assignment did not exist by prediction time or did not cover the complete QC scope'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

-- Preserve the existing rights/QC logic as an internal base view, then apply
-- the additional event-time assignment predicate at the public verified-view name.
ALTER VIEW mfq.verified_entity_match_history
  RENAME TO verified_entity_match_history_pre_assignment_gate;
REVOKE ALL ON TABLE mfq.verified_entity_match_history_pre_assignment_gate
  FROM PUBLIC, anon, authenticated, service_role;
CREATE VIEW mfq.verified_entity_match_history
WITH (security_invoker = false)
AS
SELECT v.*
FROM mfq.verified_entity_match_history_pre_assignment_gate v
WHERE mfq.source_assignment_valid_at(
        v.sport, v.competition, 'participant_history',
        v.primary_source_id, v.primary_upstream_owner_id,
        'primary', v.match_date::timestamp AT TIME ZONE 'UTC',
        clock_timestamp()
      )
  AND mfq.source_assignment_valid_at(
        v.sport, v.competition, 'participant_history',
        v.control_source_id, v.control_upstream_owner_id,
        'control', v.match_date::timestamp AT TIME ZONE 'UTC',
        clock_timestamp()
      );
REVOKE ALL ON TABLE mfq.verified_entity_match_history
  FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;

ALTER VIEW mfq.verified_research_facts
  RENAME TO verified_research_facts_pre_assignment_gate;
REVOKE ALL ON TABLE mfq.verified_research_facts_pre_assignment_gate
  FROM PUBLIC, anon, authenticated, service_role;
CREATE VIEW mfq.verified_research_facts
WITH (security_invoker = false)
AS
SELECT v.*
FROM mfq.verified_research_facts_pre_assignment_gate v
WHERE mfq.source_assignment_valid_at(
        v.sport, v.competition, 'event_facts',
        v.primary_source_id, v.primary_upstream_owner_id,
        'primary', v.latest_observed_at_utc, clock_timestamp()
      )
  AND mfq.source_assignment_valid_at(
        v.sport, v.competition, 'event_facts',
        v.control_source_id, v.control_upstream_owner_id,
        'control', v.latest_observed_at_utc, clock_timestamp()
      );
REVOKE ALL ON TABLE mfq.verified_research_facts
  FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- The legacy score-history view depends on the pre-gate research-facts view.
-- Model code uses the dedicated as-of RPC, not this direct view. Retire its
-- direct service-role read path so renaming the dependency cannot leave a bypass.
ALTER VIEW mfq.verified_score_history
  RENAME TO verified_score_history_pre_assignment_gate;
REVOKE ALL ON TABLE mfq.verified_score_history_pre_assignment_gate
  FROM PUBLIC, anon, authenticated, service_role;

-- Rename the existing RPC implementations, retaining their rights/QC and
-- point-in-time checks. The public RPCs below add the missing assignment gate.
ALTER FUNCTION public.mfq_verified_history(text, date, timestamptz)
  RENAME TO mfq_verified_history_pre_assignment_gate;
ALTER FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  RENAME TO mfq_verified_event_facts_pre_assignment_gate;
ALTER FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  RENAME TO mfq_verified_score_history_pre_assignment_gate;

CREATE FUNCTION public.mfq_verified_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor history'
      USING ERRCODE = '42501';
  END IF;
  RETURN QUERY
  SELECT h.*
  FROM public.mfq_verified_history_pre_assignment_gate(
    p_sport, p_before_date, p_as_of_utc
  ) h
  WHERE mfq.source_assignment_valid_at(
      h.sport, h.competition, 'participant_history',
      h.primary_source_id, h.primary_upstream_owner_id,
      'primary', h.match_date::timestamp AT TIME ZONE 'UTC', p_as_of_utc
    )
    AND mfq.source_assignment_valid_at(
      h.sport, h.competition, 'participant_history',
      h.control_source_id, h.control_upstream_owner_id,
      'control', h.match_date::timestamp AT TIME ZONE 'UTC', p_as_of_utc
    );
END;
$function$;

CREATE FUNCTION public.mfq_verified_event_facts(
  p_sport text,
  p_canonical_event_key text,
  p_before_utc timestamptz,
  p_after_utc timestamptz DEFAULT NULL,
  p_fact_types text[] DEFAULT NULL
)
RETURNS TABLE (
  fact_key text, sport text, competition text, event_name text, subject text,
  fact_type text, fact_value jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_observed_at_utc timestamptz, canonical_event_key text, canonical_fact_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor event facts'
      USING ERRCODE = '42501';
  END IF;
  RETURN QUERY
  SELECT f.*
  FROM public.mfq_verified_event_facts_pre_assignment_gate(
    p_sport, p_canonical_event_key, p_before_utc, p_after_utc, p_fact_types
  ) f
  WHERE mfq.source_assignment_valid_at(
      f.sport, f.competition, 'event_facts',
      f.primary_source_id, f.primary_upstream_owner_id,
      'primary', f.latest_observed_at_utc, p_before_utc
    )
    AND mfq.source_assignment_valid_at(
      f.sport, f.competition, 'event_facts',
      f.control_source_id, f.control_upstream_owner_id,
      'control', f.latest_observed_at_utc, p_before_utc
    );
END;
$function$;

CREATE FUNCTION public.mfq_verified_score_history(
  p_sport text,
  p_before_date date,
  p_as_of_utc timestamptz,
  p_entity_keys text[] DEFAULT NULL
)
RETURNS TABLE (
  sport text, competition text, season text, match_id text, match_date date,
  entity_type text, entity_name text, opponent_name text, result text, score text,
  stats jsonb, lineup_context jsonb,
  independent_owner_count bigint, corroborating_sources text[],
  latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
  primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean,
  control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean,
  qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamptz,
  qc_expires_at_utc timestamptz, qc_policy_version text, qc_threshold_policy jsonb,
  qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer,
  qc_unresolved_material_discrepancies integer
)
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  IF current_user <> 'service_role' THEN
    RAISE EXCEPTION 'service_role is required to read verified Match-Factor score history'
      USING ERRCODE = '42501';
  END IF;
  RETURN QUERY
  SELECT h.*
  FROM public.mfq_verified_score_history_pre_assignment_gate(
    p_sport, p_before_date, p_as_of_utc, p_entity_keys
  ) h
  WHERE mfq.source_assignment_valid_at(
      h.sport, h.competition, 'participant_history',
      h.primary_source_id, h.primary_upstream_owner_id,
      'primary', h.match_date::timestamp AT TIME ZONE 'UTC', p_as_of_utc
    )
    AND mfq.source_assignment_valid_at(
      h.sport, h.competition, 'participant_history',
      h.control_source_id, h.control_upstream_owner_id,
      'control', h.match_date::timestamp AT TIME ZONE 'UTC', p_as_of_utc
    );
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  TO service_role;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  TO service_role;

COMMENT ON FUNCTION mfq.source_assignment_valid_at(
  text, text, text, uuid, uuid, text, timestamptz, timestamptz
) IS 'Requires a server-recorded Primary or Control assignment to exist by the requested as-of cutoff and to cover the effective event timestamp; prevents historical-cutoff leakage.';
