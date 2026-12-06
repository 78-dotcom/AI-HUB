-- Close two temporal gaps in the verified Match-Factor read gates.
-- Participant history stores a calendar date, not a kickoff timestamp. Require
-- the assignment to cover the complete UTC day so a midnight surrogate cannot
-- admit a source that became eligible later that day (or closed during it).
-- Event observations use valid_for_utc as their effective event timestamp;
-- NULL means the fact is effective at observation time.

CREATE OR REPLACE FUNCTION mfq.source_assignment_covers_utc_day(
  p_sport text,
  p_competition text,
  p_field_group text,
  p_source_id uuid,
  p_owner_id uuid,
  p_role text,
  p_match_date date,
  p_as_of_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT p_match_date IS NOT NULL
    AND p_as_of_utc IS NOT NULL
    AND mfq.source_assignment_valid_at(
      p_sport, p_competition, p_field_group, p_source_id, p_owner_id,
      p_role, p_match_date::timestamp AT TIME ZONE 'UTC', p_as_of_utc
    )
    AND mfq.source_assignment_valid_at(
      p_sport, p_competition, p_field_group, p_source_id, p_owner_id,
      p_role, ((p_match_date + 1)::timestamp AT TIME ZONE 'UTC') - interval '1 microsecond',
      p_as_of_utc
    );
$function$;

COMMENT ON FUNCTION mfq.source_assignment_covers_utc_day(
  text,text,text,uuid,uuid,text,date,timestamptz
) IS 'Fail-closed date-only history gate: requires one assignment to cover the entire UTC calendar day, including both boundaries, and to exist by the as-of cutoff.';

CREATE OR REPLACE FUNCTION mfq.observation_assignment_valid_at(
  p_source_id uuid,
  p_owner_id uuid,
  p_sport text,
  p_competition text,
  p_field_group text,
  p_role text,
  p_observed_at_utc timestamptz,
  p_valid_for_utc timestamptz,
  p_as_of_utc timestamptz,
  p_audit_id uuid
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT COALESCE(p_valid_for_utc, p_observed_at_utc) IS NOT NULL
    AND p_as_of_utc IS NOT NULL
    AND mfq.source_assignment_valid_at(
      p_sport, p_competition, p_field_group, p_source_id, p_owner_id,
      p_role, COALESCE(p_valid_for_utc, p_observed_at_utc), p_as_of_utc
    )
    AND EXISTS (
      SELECT 1
      FROM mfq.source_quality_audits a
      WHERE a.audit_id = p_audit_id
        AND a.sport = upper(btrim(p_sport))
        AND a.competition_scope IN (p_competition, '*')
        AND a.field_group = p_field_group
        AND a.scope_start_utc <= COALESCE(p_valid_for_utc, p_observed_at_utc)
        AND a.scope_end_utc >= COALESCE(p_valid_for_utc, p_observed_at_utc)
        AND a.checked_at_utc <= p_as_of_utc
        AND a.expires_at_utc > p_as_of_utc
        AND a.status = 'pass'
        AND a.unresolved_material_discrepancies = 0
        AND (
          (p_role = 'primary'
            AND a.primary_source_id = p_source_id
            AND a.primary_upstream_owner_id = p_owner_id)
          OR
          (p_role = 'control'
            AND a.control_source_id = p_source_id
            AND a.control_upstream_owner_id = p_owner_id)
        )
    );
$function$;

COMMENT ON FUNCTION mfq.observation_assignment_valid_at(
  uuid,uuid,text,text,text,text,timestamptz,timestamptz,timestamptz,uuid
) IS 'Checks the source assignment and independent QC audit at valid_for_utc (or observed_at_utc when NULL), while requiring both to have existed by the prediction as-of cutoff.';

COMMENT ON COLUMN mfq.research_observations.valid_for_utc IS
'Effective timestamp for the event/fact represented by this observation. When NULL, the observation is treated as effective at observed_at_utc.';

REVOKE ALL ON FUNCTION mfq.source_assignment_covers_utc_day(
  text,text,text,uuid,uuid,text,date,timestamptz
) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.observation_assignment_valid_at(
  uuid,uuid,text,text,text,text,timestamptz,timestamptz,timestamptz,uuid
) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.source_assignment_covers_utc_day(
  text,text,text,uuid,uuid,text,date,timestamptz
) TO service_role;
GRANT EXECUTE ON FUNCTION mfq.observation_assignment_valid_at(
  uuid,uuid,text,text,text,text,timestamptz,timestamptz,timestamptz,uuid
) TO service_role;

-- The date-only history model cannot assert an exact kickoff. Requiring coverage
-- at both ends of the UTC day is conservative and rejects partial-day coverage.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = false)
AS
SELECT v.*
FROM mfq.verified_entity_match_history_pre_assignment_gate v
WHERE mfq.source_assignment_covers_utc_day(
        v.sport, v.competition, 'participant_history',
        v.primary_source_id, v.primary_upstream_owner_id,
        'primary', v.match_date, clock_timestamp()
      )
  AND mfq.source_assignment_covers_utc_day(
        v.sport, v.competition, 'participant_history',
        v.control_source_id, v.control_upstream_owner_id,
        'control', v.match_date, clock_timestamp()
      );
REVOKE ALL ON TABLE mfq.verified_entity_match_history
  FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;

-- For event facts, use the fact's effective timestamp, not merely when it was
-- observed. The same audit must cover that effective timestamp as well.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = false)
AS
SELECT v.*
FROM mfq.verified_research_facts_pre_assignment_gate v
JOIN LATERAL (
  SELECT o.observed_at_utc, o.valid_for_utc
  FROM mfq.research_observations o
  WHERE o.source_id = v.primary_source_id
    AND o.canonical_event_key = v.canonical_event_key
    AND o.canonical_fact_key = v.canonical_fact_key
    AND o.observed_at_utc = v.latest_observed_at_utc
    AND o.fact_value = v.fact_value
  ORDER BY o.created_at_utc DESC, o.observation_id DESC
  LIMIT 1
) effective ON true
WHERE mfq.observation_assignment_valid_at(
        v.primary_source_id, v.primary_upstream_owner_id,
        v.sport, v.competition, 'event_facts', 'primary',
        effective.observed_at_utc, effective.valid_for_utc,
        clock_timestamp(), v.qc_audit_id
      )
  AND mfq.observation_assignment_valid_at(
        v.control_source_id, v.control_upstream_owner_id,
        v.sport, v.competition, 'event_facts', 'control',
        effective.observed_at_utc, effective.valid_for_utc,
        clock_timestamp(), v.qc_audit_id
      );
REVOKE ALL ON TABLE mfq.verified_research_facts
  FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Preserve the existing RPC result contracts while applying the stricter
-- temporal predicates to their point-in-time reads.
CREATE OR REPLACE FUNCTION public.mfq_verified_history(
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
  WHERE mfq.source_assignment_covers_utc_day(
      h.sport, h.competition, 'participant_history',
      h.primary_source_id, h.primary_upstream_owner_id,
      'primary', h.match_date, p_as_of_utc
    )
    AND mfq.source_assignment_covers_utc_day(
      h.sport, h.competition, 'participant_history',
      h.control_source_id, h.control_upstream_owner_id,
      'control', h.match_date, p_as_of_utc
    );
END;
$function$;

CREATE OR REPLACE FUNCTION public.mfq_verified_score_history(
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
  WHERE mfq.source_assignment_covers_utc_day(
      h.sport, h.competition, 'participant_history',
      h.primary_source_id, h.primary_upstream_owner_id,
      'primary', h.match_date, p_as_of_utc
    )
    AND mfq.source_assignment_covers_utc_day(
      h.sport, h.competition, 'participant_history',
      h.control_source_id, h.control_upstream_owner_id,
      'control', h.match_date, p_as_of_utc
    );
END;
$function$;

CREATE OR REPLACE FUNCTION public.mfq_verified_event_facts(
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
  WHERE EXISTS (
    SELECT 1
    FROM mfq.research_observations o
    WHERE o.source_id = f.primary_source_id
      AND o.canonical_event_key = f.canonical_event_key
      AND o.canonical_fact_key = f.canonical_fact_key
      AND o.observed_at_utc = f.latest_observed_at_utc
      AND o.fact_value = f.fact_value
      AND mfq.observation_assignment_valid_at(
        f.primary_source_id, f.primary_upstream_owner_id,
        f.sport, f.competition, 'event_facts', 'primary',
        o.observed_at_utc, o.valid_for_utc, p_before_utc, f.qc_audit_id
      )
  )
  AND EXISTS (
    SELECT 1
    FROM mfq.research_observations o
    WHERE o.source_id = f.primary_source_id
      AND o.canonical_event_key = f.canonical_event_key
      AND o.canonical_fact_key = f.canonical_fact_key
      AND o.observed_at_utc = f.latest_observed_at_utc
      AND o.fact_value = f.fact_value
      AND mfq.observation_assignment_valid_at(
        f.control_source_id, f.control_upstream_owner_id,
        f.sport, f.competition, 'event_facts', 'control',
        o.observed_at_utc, o.valid_for_utc, p_before_utc, f.qc_audit_id
      )
  );
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_history(text,date,timestamptz)
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])
  FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text,date,timestamptz)
  TO service_role;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])
  TO service_role;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[])
  TO service_role;
