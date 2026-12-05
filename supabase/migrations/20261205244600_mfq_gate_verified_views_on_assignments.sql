-- Rebuild verified views so legacy rows without scoped assignments fail closed.
CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  h.sport, h.competition, h.season, h.match_id, h.match_date,
  h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
  h.stats, h.lineup_context,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  h.collected_at_utc AS latest_collected_at_utc,
  h.canonical_event_key, h.canonical_entity_key,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.entity_match_history h
JOIN mfq.research_sources s
  ON s.source_id = h.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = h.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.status = 'pass'
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC');

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Reassert assignment gating on event-fact verified view.
CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
  NULL::bigint AS independent_owner_count,
  ARRAY[]::text[] AS corroborating_sources,
  o.observed_at_utc AS latest_observed_at_utc,
  o.canonical_event_key, o.canonical_fact_key,
  ARRAY[]::uuid[] AS corroborating_source_ids,
  s.source_id AS primary_source_id,
  s.source_name AS primary_source_name,
  s.upstream_owner_id AS primary_upstream_owner_id,
  true AS primary_rights_approved,
  q.control_source_id,
  q.control_upstream_owner_id,
  true AS control_rights_approved,
  q.audit_id AS qc_audit_id,
  q.status AS qc_status,
  q.checked_at_utc AS qc_checked_at_utc,
  q.expires_at_utc AS qc_expires_at_utc,
  q.policy_version AS qc_policy_version,
  q.threshold_policy AS qc_threshold_policy,
  q.sample_size AS qc_sample_size,
  q.match_count AS qc_match_count,
  q.discrepancy_count AS qc_discrepancy_count,
  q.unresolved_material_discrepancies AS qc_unresolved_material_discrepancies
FROM mfq.research_observations o
JOIN mfq.research_sources s
  ON s.source_id = o.source_id
 AND s.enabled IS TRUE
 AND s.source_role IN ('primary', 'both')
JOIN mfq.prediction_eligible_sources primary_rights
  ON primary_rights.source_id = s.source_id
  AND primary_rights.upstream_owner_id = s.upstream_owner_id
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
    AND control_rights.upstream_owner_id = a.control_upstream_owner_id
  WHERE a.primary_source_id = o.source_id
    AND a.primary_upstream_owner_id = s.upstream_owner_id
    AND a.control_upstream_owner_id <> s.upstream_owner_id
    AND a.sport = o.sport
    AND a.competition_scope IN (o.competition, '*')
    AND a.field_group = 'event_facts'
    AND a.scope_start_utc <= o.observed_at_utc
    AND a.scope_end_utc >= o.observed_at_utc
    AND a.status = 'pass'
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
    AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
  AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,o.sport,o.competition,'event_facts','primary',o.observed_at_utc)
  AND NOT EXISTS (
    SELECT 1
    FROM mfq.research_observations other_o
    JOIN mfq.research_sources other_s
      ON other_s.source_id = other_o.source_id
     AND other_s.enabled IS TRUE
     AND other_s.source_role IN ('primary', 'both')
    JOIN mfq.prediction_eligible_sources other_rights
      ON other_rights.source_id = other_s.source_id
    WHERE other_o.canonical_event_key = o.canonical_event_key
      AND other_o.canonical_fact_key = o.canonical_fact_key
      AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
  );
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Point-in-time RPCs must enforce the same assignment ledger as the views.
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
  IF NULLIF(btrim(p_sport), '') IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name, h.result, h.score,
    h.stats, h.lineup_context,
    NULL::bigint, ARRAY[]::text[],
    h.collected_at_utc, h.canonical_event_key, h.canonical_entity_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources s
    ON s.source_id = h.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
      AND control_rights.upstream_owner_id = a.control_upstream_owner_id
    WHERE a.primary_source_id = h.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
      AND a.control_upstream_owner_id <> s.upstream_owner_id
      AND a.sport = h.sport
      AND a.competition_scope IN (h.competition, '*')
      AND a.field_group = 'participant_history'
      AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.status = 'pass'
      AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
      AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_as_of_utc
      AND a.expires_at_utc > p_as_of_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE h.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC')
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_history(text,date,timestamptz) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text,date,timestamptz) TO service_role;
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
  IF NULLIF(btrim(p_sport), '') IS NULL
     OR NULLIF(btrim(p_canonical_event_key), '') IS NULL
     OR p_before_utc IS NULL THEN
    RAISE EXCEPTION 'sport, canonical event key and before timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_after_utc IS NOT NULL AND p_after_utc >= p_before_utc THEN
    RAISE EXCEPTION 'after timestamp must be earlier than before timestamp'
      USING ERRCODE = '22023';
  END IF;

  RETURN QUERY
  SELECT DISTINCT ON (o.canonical_fact_key)
    md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)),
    o.sport, o.competition, o.event_name, o.subject, o.fact_type, o.fact_value,
    NULL::bigint, ARRAY[]::text[],
    o.observed_at_utc, o.canonical_event_key, o.canonical_fact_key,
    s.source_id, s.upstream_owner_id, true,
    q.control_source_id, q.control_upstream_owner_id, true,
    q.audit_id, q.status, q.checked_at_utc, q.expires_at_utc, q.policy_version,
    q.threshold_policy, q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
  FROM mfq.research_observations o
  JOIN mfq.research_sources s
    ON s.source_id = o.source_id
   AND s.enabled IS TRUE
   AND s.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = s.source_id
    AND primary_rights.upstream_owner_id = s.upstream_owner_id
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
      AND control_rights.upstream_owner_id = a.control_upstream_owner_id
    WHERE a.primary_source_id = o.source_id
      AND a.primary_upstream_owner_id = s.upstream_owner_id
      AND a.control_upstream_owner_id <> s.upstream_owner_id
      AND a.sport = o.sport
      AND a.competition_scope IN (o.competition, '*')
      AND a.field_group = 'event_facts'
      AND a.scope_start_utc <= o.observed_at_utc
      AND a.scope_end_utc >= o.observed_at_utc
      AND a.status = 'pass'
      AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_start_utc)
      AND mfq.source_role_assignment_is_active(a.control_source_id,a.control_upstream_owner_id,a.sport,a.competition_scope,a.field_group,'control',a.scope_end_utc - interval '1 microsecond')
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_before_utc
      AND a.expires_at_utc > p_before_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE o.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(s.source_id,s.upstream_owner_id,o.sport,o.competition,'event_facts','primary',o.observed_at_utc)
    AND o.canonical_event_key = p_canonical_event_key
    AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
    AND o.observed_at_utc < p_before_utc
    AND (p_after_utc IS NULL OR o.observed_at_utc >= p_after_utc)
    AND (p_fact_types IS NULL OR o.fact_type = ANY(p_fact_types))
    AND NOT EXISTS (
      SELECT 1
      FROM mfq.research_observations other_o
      JOIN mfq.research_sources other_s
        ON other_s.source_id = other_o.source_id
       AND other_s.enabled IS TRUE
       AND other_s.source_role IN ('primary', 'both')
      JOIN mfq.prediction_eligible_sources other_rights
        ON other_rights.source_id = other_s.source_id
      WHERE other_o.canonical_event_key = o.canonical_event_key
        AND other_o.canonical_fact_key = o.canonical_fact_key
        AND (other_o.source_id <> o.source_id OR other_o.fact_value <> o.fact_value)
      AND mfq.source_role_assignment_is_active(other_s.source_id,other_s.upstream_owner_id,other_o.sport,other_o.competition,'event_facts','primary',other_o.observed_at_utc)
    )
  ORDER BY o.canonical_fact_key, o.observed_at_utc DESC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[]) TO service_role;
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
  IF p_sport IS NULL OR p_before_date IS NULL OR p_as_of_utc IS NULL THEN
    RAISE EXCEPTION 'sport, before date and as-of timestamp are required'
      USING ERRCODE = '22023';
  END IF;
  IF p_entity_keys IS NOT NULL AND cardinality(p_entity_keys) = 0 THEN
    RETURN;
  END IF;

  RETURN QUERY
  SELECT
    h.sport, h.competition, h.season, h.match_id, h.match_date,
    h.entity_type, h.entity_name, h.opponent_name,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN CASE
          WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
          WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
          ELSE 'L'
        END
      ELSE CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
    END,
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
      ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
    END,
    jsonb_build_object(
      'data_scope', 'verified_final_score_only',
      'xg_available', false,
      'shots_available', false,
      'player_metrics_available', false
    ),
    jsonb_build_object(
      'home_away', CASE
        WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
          THEN 'home' ELSE 'away' END,
      'lineups_verified', false
    ),
    NULL::bigint, ARRAY[]::text[],
    f.latest_observed_at_utc, h.canonical_event_key, h.canonical_entity_key,
    f.primary_source_id, f.primary_upstream_owner_id, f.primary_rights_approved,
    f.control_source_id, f.control_upstream_owner_id, f.control_rights_approved,
    f.qc_audit_id, f.qc_status, f.qc_checked_at_utc, f.qc_expires_at_utc,
    f.qc_policy_version, f.qc_threshold_policy, f.qc_sample_size, f.qc_match_count,
    f.qc_discrepancy_count, f.qc_unresolved_material_discrepancies
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources source
    ON source.source_id = h.source_id
   AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
   AND source.enabled IS TRUE
   AND source.source_role IN ('primary', 'both')
  JOIN mfq.prediction_eligible_sources primary_rights
    ON primary_rights.source_id = source.source_id
    AND primary_rights.upstream_owner_id = source.upstream_owner_id
  CROSS JOIN LATERAL public.mfq_verified_event_facts(
    upper(btrim(p_sport)), h.canonical_event_key, p_as_of_utc, NULL,
    ARRAY['final_score_after_90']::text[]
  ) f
  CROSS JOIN LATERAL (
    SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
  ) event_parts
  WHERE h.sport = upper(btrim(p_sport))
    AND mfq.source_role_assignment_is_active(source.source_id,source.upstream_owner_id,h.sport,h.competition,'participant_history','primary',h.match_date::timestamp AT TIME ZONE 'UTC')
    AND h.sport = 'FOOTBALL'
    AND h.entity_type = 'team'
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND f.canonical_event_key = h.canonical_event_key
    AND f.fact_type = 'final_score_after_90'
    AND f.primary_source_id = h.source_id
    AND (p_entity_keys IS NULL OR h.canonical_entity_key = ANY(p_entity_keys))
    AND (
      (
        mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
        AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
      )
      OR
      (
        mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 4)
        AND mfq.normalize_football_team(h.opponent_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      )
    )
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;
REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text,date,timestamptz,text[]) TO service_role;
