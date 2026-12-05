-- Primary-source + independent control-source quality gate.
-- Forward-only: preserve all earlier migration history. Existing sources remain
-- candidates; this migration creates no rights approvals and enables no source.

ALTER TABLE mfq.research_sources
  ADD COLUMN IF NOT EXISTS source_role text NOT NULL DEFAULT 'candidate';

ALTER TABLE mfq.research_sources
  DROP CONSTRAINT IF EXISTS research_sources_source_role_check;
ALTER TABLE mfq.research_sources
  ADD CONSTRAINT research_sources_source_role_check
  CHECK (source_role IN ('candidate', 'primary', 'control', 'both'));

ALTER TABLE mfq.source_rights_reviews
  DROP CONSTRAINT IF EXISTS source_rights_scopes_allowed;
ALTER TABLE mfq.source_rights_reviews
  ADD CONSTRAINT source_rights_scopes_allowed CHECK (
    permitted_use_scopes <@ ARRAY[
      'collection',
      'storage',
      'model_training',
      'prediction_generation',
      'public_output',
      'commercial_use',
      'redistribution',
      'quality_validation'
    ]::text[]
  );

-- QC is evidence about the primary feed. It is not a second model-feature feed.
-- The table stores audit metadata only; control payload retention is not implied.
CREATE TABLE IF NOT EXISTS mfq.source_quality_audits (
  audit_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  primary_source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  control_source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  primary_upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  control_upstream_owner_id uuid NOT NULL REFERENCES mfq.source_owner_registry(upstream_owner_id) ON DELETE RESTRICT,
  primary_rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  control_rights_review_id bigint NOT NULL REFERENCES mfq.source_rights_reviews(review_id) ON DELETE RESTRICT,
  sport text NOT NULL CHECK (sport = upper(sport)),
  competition_scope text NOT NULL CHECK (length(btrim(competition_scope)) > 0),
  field_group text NOT NULL CHECK (length(btrim(field_group)) > 0),
  scope_start_utc timestamptz NOT NULL,
  scope_end_utc timestamptz NOT NULL,
  checked_at_utc timestamptz NOT NULL,
  expires_at_utc timestamptz NOT NULL,
  policy_version text NOT NULL CHECK (length(btrim(policy_version)) > 0),
  sample_size integer NOT NULL CHECK (sample_size > 0),
  match_count integer NOT NULL CHECK (match_count >= 0),
  discrepancy_count integer NOT NULL CHECK (discrepancy_count >= 0),
  unresolved_material_discrepancies integer NOT NULL DEFAULT 0
    CHECK (unresolved_material_discrepancies >= 0),
  threshold_policy jsonb NOT NULL CHECK (
    jsonb_typeof(threshold_policy) = 'object'
    AND threshold_policy ? 'min_sample_size'
    AND jsonb_typeof(threshold_policy->'min_sample_size') = 'number'
    AND (threshold_policy->>'min_sample_size') ~ '^[1-9][0-9]*$'
    AND (threshold_policy->>'min_sample_size')::numeric <= 2147483647
    AND threshold_policy ? 'max_discrepancy_rate'
    AND jsonb_typeof(threshold_policy->'max_discrepancy_rate') = 'number'
    AND (threshold_policy->>'max_discrepancy_rate')::numeric BETWEEN 0 AND 1
  ),
  discrepancy_refs jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(discrepancy_refs) = 'array'),
  status text NOT NULL CHECK (status IN ('pass', 'warning', 'fail', 'expired')),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_quality_audit_distinct_source CHECK (primary_source_id <> control_source_id),
  CONSTRAINT source_quality_audit_distinct_owner CHECK (primary_upstream_owner_id <> control_upstream_owner_id),
  CONSTRAINT source_quality_audit_scope_order CHECK (scope_end_utc > scope_start_utc),
  CONSTRAINT source_quality_audit_expiry_order CHECK (expires_at_utc > checked_at_utc),
  CONSTRAINT source_quality_audit_denominator CHECK (match_count + discrepancy_count = sample_size),
  CONSTRAINT source_quality_audit_pass_meets_field_threshold
    CHECK (
      status <> 'pass' OR (
        unresolved_material_discrepancies = 0
        AND sample_size >= (threshold_policy->>'min_sample_size')::integer
        AND discrepancy_count::numeric / sample_size
            <= (threshold_policy->>'max_discrepancy_rate')::numeric
      )
    )
);

CREATE INDEX IF NOT EXISTS source_quality_audits_lookup_idx
  ON mfq.source_quality_audits
    (primary_source_id, sport, competition_scope, field_group, checked_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_source_quality_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_primary_owner uuid;
  v_control_owner uuid;
  v_primary_role text;
  v_control_role text;
  v_primary_enabled boolean;
  v_control_enabled boolean;
  v_primary_review_id bigint;
  v_control_review_id bigint;
  v_primary_status text;
  v_control_status text;
  v_primary_scopes text[];
  v_control_scopes text[];
BEGIN
  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_primary_owner, v_primary_role, v_primary_enabled,
         v_primary_review_id, v_primary_status, v_primary_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.primary_source_id;

  IF NOT FOUND OR v_primary_enabled IS DISTINCT FROM true
     OR v_primary_role NOT IN ('primary', 'both')
     OR v_primary_owner IS DISTINCT FROM NEW.primary_upstream_owner_id
     OR v_primary_review_id IS DISTINCT FROM NEW.primary_rights_review_id
     OR v_primary_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_primary_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'storage', 'model_training',
       'prediction_generation', 'public_output', 'commercial_use'
     ]::text[]) THEN
    RAISE EXCEPTION 'primary source lacks current role, owner provenance or full prediction-use rights'
      USING ERRCODE = '42501';
  END IF;

  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_control_owner, v_control_role, v_control_enabled,
         v_control_review_id, v_control_status, v_control_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.control_source_id;

  IF NOT FOUND OR v_control_enabled IS DISTINCT FROM true
     OR v_control_role NOT IN ('control', 'both')
     OR v_control_owner IS DISTINCT FROM NEW.control_upstream_owner_id
     OR v_control_review_id IS DISTINCT FROM NEW.control_rights_review_id
     OR v_control_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_control_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'quality_validation'
     ]::text[]) THEN
    RAISE EXCEPTION 'control source lacks current independent QC-use rights or provenance'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.primary_source_id = NEW.control_source_id
     OR NEW.primary_upstream_owner_id = NEW.control_upstream_owner_id THEN
    RAISE EXCEPTION 'primary and control sources must have genuinely independent upstream owners'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_quality_audit_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'source quality audit history is append-only; insert a superseding audit'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_source_quality_audit ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_validate_source_quality_audit
BEFORE INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_quality_audit();

DROP TRIGGER IF EXISTS trg_mfq_source_quality_audits_append_only ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_source_quality_audits_append_only
BEFORE UPDATE OR DELETE ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_quality_audit_mutation();

ALTER TABLE mfq.source_quality_audits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_quality_audits FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_quality_audits TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_quality_audit() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_quality_audit_mutation() FROM PUBLIC, anon, authenticated;

-- A control source needs collection + QC-validation permission, not blanket
-- permission to train models, generate predictions, or redistribute its data.
CREATE OR REPLACE VIEW mfq.quality_control_eligible_sources
WITH (security_invoker = true)
AS
SELECT
  s.source_id,
  s.source_name,
  s.enabled,
  s.source_role,
  s.upstream_owner_id,
  r.review_id AS rights_review_id,
  r.reviewed_at_utc AS rights_reviewed_at_utc,
  r.basis_url AS rights_basis_url
FROM mfq.research_sources s
JOIN mfq.source_rights_current r ON r.source_id = s.source_id
WHERE s.enabled IS TRUE
  AND s.source_role IN ('control', 'both')
  AND s.upstream_owner_id IS NOT NULL
  AND r.rights_review_status = 'approved'
  AND r.permitted_use_scopes @> ARRAY['collection', 'quality_validation']::text[];

REVOKE ALL ON TABLE mfq.quality_control_eligible_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.quality_control_eligible_sources TO service_role;

-- Current operational views are retained for service-side inspection. Historical
-- prediction reads use the as-of RPCs below so later audits cannot leak backward.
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
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
  WHERE a.primary_source_id = h.source_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL;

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
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
  WHERE a.primary_source_id = o.source_id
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
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Point-in-time participant RPC: QC must have passed before the target kickoff
-- and remain unexpired at that kickoff. A later audit cannot leak into a backtest.
DROP FUNCTION IF EXISTS public.mfq_verified_history(text, date);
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
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
    WHERE a.primary_source_id = h.source_id
      AND a.sport = h.sport
      AND a.competition_scope IN (h.competition, '*')
      AND a.field_group = 'participant_history'
      AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_as_of_utc
      AND a.expires_at_utc > p_as_of_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE h.sport = upper(btrim(p_sport))
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  TO service_role;

-- Point-in-time target facts and post-event labels use one primary source plus
-- a separate QC audit; the control source is never returned as a model feature.
DROP FUNCTION IF EXISTS public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[]);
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
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
    WHERE a.primary_source_id = o.source_id
      AND a.sport = o.sport
      AND a.competition_scope IN (o.competition, '*')
      AND a.field_group = 'event_facts'
      AND a.scope_start_utc <= o.observed_at_utc
      AND a.scope_end_utc >= o.observed_at_utc
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_before_utc
      AND a.expires_at_utc > p_before_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE o.sport = upper(btrim(p_sport))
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
    )
  ORDER BY o.canonical_fact_key, o.observed_at_utc DESC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;

COMMENT ON TABLE mfq.source_quality_audits IS
'Append-only independent QC evidence for rights-approved primary feeds. Does not grant rights or promote sources.';
COMMENT ON VIEW mfq.quality_control_eligible_sources IS
'Control sources approved only for collection and quality_validation; not automatically eligible as model features.';


-- Score-only football history remains a separate, non-feature dataset. It uses
-- the same primary/QC provenance and as-of cutoff, but never supplies missing
-- sport-specific model statistics.
DROP FUNCTION IF EXISTS public.mfq_verified_score_history(text, date, text[]);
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
  CROSS JOIN LATERAL public.mfq_verified_event_facts(
    upper(btrim(p_sport)), h.canonical_event_key, p_as_of_utc, NULL,
    ARRAY['final_score_after_90']::text[]
  ) f
  CROSS JOIN LATERAL (
    SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
  ) event_parts
  WHERE h.sport = upper(btrim(p_sport))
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

REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  TO service_role;
COMMENT ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[]) IS
'Server-only score-only history reader using one rights-approved primary source, independent QC valid at the requested as-of timestamp, and no raw-data fallback. Score-only rows never satisfy detailed model-statistics requirements.';


-- Archive RPC now accepts primary feature sources; the database trigger
-- validates every independent QC audit reference before persistence.
CREATE OR REPLACE FUNCTION public.mfq_archive_rpc(p_action text, p_payload jsonb DEFAULT '{}'::jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'mfq'
AS $function$
DECLARE
    v_id uuid;
    v_prediction_id uuid;
    v_event_id text;
    v_sport text;
    v_market text;
    v_model_name text;
    v_model_version text;
    v_kickoff timestamptz;
    v_prediction_time timestamptz;
    v_captured timestamptz;
    v_settled timestamptz;
    v_probabilities jsonb;
    v_odds jsonb;
    v_sources jsonb;
    v_actual text;
    v_source_count integer;
    v_distinct_domains integer;
    v_total numeric;
    v_bad integer;
BEGIN
    IF p_payload IS NULL OR jsonb_typeof(p_payload) <> 'object' THEN
        RAISE EXCEPTION 'payload must be a JSON object' USING ERRCODE = '22023';
    END IF;

    IF p_action = 'health' THEN
        RETURN jsonb_build_object(
            'ok', true, 'archive', 'mfq', 'storage', 'supabase-postgres',
            'append_only', true,
            'predictions', (SELECT count(*) FROM mfq.predictions),
            'odds_snapshots', (SELECT count(*) FROM mfq.odds_snapshots),
            'settlements', (SELECT count(*) FROM mfq.settlements)
        );
    ELSIF p_action = 'prediction' THEN
        v_event_id := nullif(btrim(p_payload->>'event_id'), '');
        v_sport := upper(nullif(btrim(p_payload->>'sport'), ''));
        v_market := nullif(btrim(p_payload->>'market'), '');
        v_model_name := nullif(btrim(p_payload->>'model_name'), '');
        v_model_version := nullif(btrim(p_payload->>'model_version'), '');
        v_kickoff := (p_payload->>'kickoff_utc')::timestamptz;
        v_prediction_time := (p_payload->>'prediction_time_utc')::timestamptz;
        v_probabilities := p_payload->'probabilities';
        v_sources := p_payload->'data_sources';
        IF v_event_id IS NULL OR v_market IS NULL OR v_model_name IS NULL OR v_model_version IS NULL THEN
            RAISE EXCEPTION 'required prediction fields are missing' USING ERRCODE = '22023';
        END IF;
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
            RAISE EXCEPTION 'unsupported sport' USING ERRCODE = '22023';
        END IF;
        IF v_kickoff IS NULL OR v_prediction_time IS NULL OR v_prediction_time >= v_kickoff
           OR clock_timestamp() >= v_kickoff OR v_prediction_time > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'prediction must be archived before kickoff with a valid timestamp' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_probabilities) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'probabilities must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_probabilities);
        IF v_bad < 2 OR v_bad > 10 THEN
            RAISE EXCEPTION 'probabilities must contain 2 to 10 outcomes' USING ERRCODE = '22023';
        END IF;
        SELECT sum(value::numeric) INTO v_total FROM jsonb_each_text(v_probabilities);
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities)
         WHERE key = '' OR value::numeric < 0 OR value::numeric > 1;
        IF v_bad > 0 OR abs(v_total - 1) > 0.000001 THEN
            RAISE EXCEPTION 'probabilities must be in [0,1] and sum to 1' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_sources) <> 'array' OR jsonb_array_length(v_sources) < 1
           OR jsonb_array_length(v_sources) > 20 THEN
            RAISE EXCEPTION 'at least one rights-approved primary source with QC audit evidence is required' USING ERRCODE = '22023';
        END IF;
        SELECT count(*), count(DISTINCT lower(substring(item->>'url' from '^https://([^/:?#]+)')))
          INTO v_source_count, v_distinct_domains
          FROM jsonb_array_elements(v_sources) item
         WHERE item->>'rights_verified' = 'true'
           AND (item->>'name') IS NOT NULL
           AND (item->>'captured_at_utc')::timestamptz <= v_prediction_time
           AND (item->>'url') ~ '^https://[^/]+';
        IF v_source_count <> jsonb_array_length(v_sources) THEN
            RAISE EXCEPTION 'sources need server-validated rights and pre-prediction timestamps' USING ERRCODE = '22023';
        END IF;
        IF p_payload ? 'feature_snapshot_sha256'
           AND p_payload->>'feature_snapshot_sha256' IS NOT NULL
           AND p_payload->>'feature_snapshot_sha256' !~ '^[0-9a-fA-F]{64}$' THEN
            RAISE EXCEPTION 'feature snapshot hash must be SHA-256 hex' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.predictions (
            event_id,sport,market,kickoff_utc,prediction_time_utc,probabilities,
            model_name,model_version,data_sources,feature_snapshot_sha256,notes
        ) VALUES (
            v_event_id,v_sport,v_market,v_kickoff,v_prediction_time,v_probabilities,
            v_model_name,v_model_version,v_sources,
            nullif(p_payload->>'feature_snapshot_sha256',''),coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT DO NOTHING RETURNING prediction_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT prediction_id INTO v_id FROM mfq.predictions
             WHERE event_id=v_event_id AND market=v_market
               AND model_name=v_model_name AND model_version=v_model_version;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'prediction_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'prediction_id',v_id);

    ELSIF p_action = 'odds' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_captured := (p_payload->>'captured_at_utc')::timestamptz;
        v_odds := p_payload->'odds';
        IF v_prediction_id IS NULL OR nullif(btrim(p_payload->>'bookmaker'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required odds snapshot fields are missing' USING ERRCODE = '22023';
        END IF;
        IF (p_payload->>'idempotency_key') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'valid idempotency_key UUID is required' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_captured IS NULL OR v_captured >= v_kickoff OR clock_timestamp() >= v_kickoff
           OR v_captured > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'odds snapshot must be captured and archived before kickoff' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_odds) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'odds must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_odds);
        IF v_bad <> (SELECT count(*) FROM jsonb_object_keys(v_probabilities)) THEN
            RAISE EXCEPTION 'odds must include the complete outcome set' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities) p
          LEFT JOIN jsonb_each_text(v_odds) o ON o.key=p.key
         WHERE o.key IS NULL OR o.value::numeric <= 1;
        IF v_bad > 0 THEN RAISE EXCEPTION 'odds must match outcomes and be greater than 1' USING ERRCODE = '22023'; END IF;
        INSERT INTO mfq.odds_snapshots (
            prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            (p_payload->>'idempotency_key')::uuid
        ) ON CONFLICT DO NOTHING RETURNING odds_snapshot_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT odds_snapshot_id INTO v_id FROM mfq.odds_snapshots
             WHERE idempotency_key=(p_payload->>'idempotency_key')::uuid;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'odds_snapshot_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'odds_snapshot_id',v_id);

    ELSIF p_action = 'settlement' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_actual := nullif(btrim(p_payload->>'actual'),'');
        v_settled := (p_payload->>'settled_at_utc')::timestamptz;
        IF v_prediction_id IS NULL OR v_actual IS NULL
           OR nullif(btrim(p_payload->>'settlement_rule'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required settlement fields are missing' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_settled IS NULL OR v_settled < v_kickoff
           OR v_settled > clock_timestamp() + interval '30 seconds'
           OR clock_timestamp() < v_kickoff THEN
            RAISE EXCEPTION 'settlement must occur after kickoff' USING ERRCODE = '22023';
        END IF;
        IF NOT (v_probabilities ? v_actual) THEN
            RAISE EXCEPTION 'actual outcome is not in archived market outcomes' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.settlements (
            prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes
        ) VALUES (
            v_prediction_id,v_actual,left(p_payload->>'settlement_rule',500),v_settled,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT (prediction_id) DO NOTHING;
        GET DIAGNOSTICS v_bad = ROW_COUNT;
        RETURN jsonb_build_object('ok',true,'duplicate',v_bad=0,'prediction_id',v_prediction_id);
    ELSE
        RAISE EXCEPTION 'unsupported archive action' USING ERRCODE = '22023';
    END IF;
END;
$function$;



-- Replace the historical two-owner archive guard. The prediction snapshot
-- contains primary feature sources only; QC audit references are nested on
-- each primary source record and the control feed is never recorded as a feature.
CREATE OR REPLACE FUNCTION mfq.validate_prediction_archive_sources()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_total integer;
  v_unique_sources integer;
  v_source_id uuid;
  v_source_name text;
  v_source_url text;
  v_source_host text;
  v_base_host text;
  v_captured_at timestamptz;
  v_primary_owner uuid;
  v_audit_id uuid;
  v_audit_matches integer;
  v_seen_audit_ids uuid[] := ARRAY[]::uuid[];
BEGIN
  IF NEW.sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
    RAISE EXCEPTION 'unsupported Match-Factor archive sport' USING ERRCODE = '22023';
  END IF;
  IF jsonb_typeof(NEW.data_sources) IS DISTINCT FROM 'array' THEN
    RAISE EXCEPTION 'archive data_sources must be an array' USING ERRCODE = '22023';
  END IF;
  v_total := jsonb_array_length(NEW.data_sources);
  IF v_total < 1 OR v_total > 20 THEN
    RAISE EXCEPTION 'archive requires between one and twenty primary feature sources' USING ERRCODE = '22023';
  END IF;
  SELECT count(DISTINCT item->>'source_id') INTO v_unique_sources
  FROM jsonb_array_elements(NEW.data_sources) item;
  IF v_unique_sources <> v_total THEN
    RAISE EXCEPTION 'archive primary source IDs must be unique' USING ERRCODE = '22023';
  END IF;

  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_source_id := nullif(v_item->>'source_id','')::uuid;
    v_source_name := nullif(btrim(v_item->>'name'),'');
    v_source_url := nullif(btrim(v_item->>'url'),'');
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    IF v_source_id IS NULL OR v_source_name IS NULL OR v_source_url IS NULL
       OR v_captured_at IS NULL OR v_captured_at > NEW.prediction_time_utc
       OR v_item->>'rights_verified' IS DISTINCT FROM 'true' THEN
      RAISE EXCEPTION 'archive primary source record is incomplete or not pre-prediction'
        USING ERRCODE = '22023';
    END IF;
    IF v_source_url !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'archive primary source URL must use HTTPS' USING ERRCODE = '22023';
    END IF;

    SELECT eligible.upstream_owner_id, registry.base_url
      INTO v_primary_owner, v_base_host
    FROM mfq.prediction_eligible_sources eligible
    JOIN mfq.research_sources registry ON registry.source_id = eligible.source_id
    WHERE eligible.source_id = v_source_id
      AND eligible.source_name = v_source_name
      AND registry.source_role IN ('primary', 'both');
    IF NOT FOUND OR v_primary_owner IS NULL THEN
      RAISE EXCEPTION 'archive source is not an approved primary feature source'
        USING ERRCODE = '42501';
    END IF;

    IF v_base_host IS NULL OR v_base_host !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'registered primary source has no valid HTTPS base URL'
        USING ERRCODE = '42501';
    END IF;
    v_source_host := lower(substring(v_source_url FROM '^https://([^/:?#]+)'));
    v_base_host := lower(regexp_replace(substring(v_base_host FROM '^https://([^/:?#]+)'), '^www[.]', ''));
    IF v_source_host <> v_base_host AND v_source_host NOT LIKE '%.' || v_base_host THEN
      RAISE EXCEPTION 'archive URL does not match the registered primary source'
        USING ERRCODE = '42501';
    END IF;

    IF jsonb_typeof(v_item->'qc_audits') IS DISTINCT FROM 'array'
       OR jsonb_array_length(v_item->'qc_audits') < 1
       OR jsonb_array_length(v_item->'qc_audits') > 20 THEN
      RAISE EXCEPTION 'each primary source requires one or more QC audit references'
        USING ERRCODE = '22023';
    END IF;

    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      IF v_audit_id IS NULL
         OR nullif(btrim(v_audit->>'field_group'),'') IS NULL
         OR nullif(btrim(v_audit->>'competition'),'') IS NULL
         OR nullif(btrim(v_audit->>'policy_version'),'') IS NULL
         OR v_audit_id = ANY(v_seen_audit_ids) THEN
        RAISE EXCEPTION 'QC audit references must be complete and unique'
          USING ERRCODE = '22023';
      END IF;
      v_seen_audit_ids := array_append(v_seen_audit_ids, v_audit_id);

      SELECT count(*) INTO v_audit_matches
      FROM mfq.source_quality_audits audit
      JOIN mfq.quality_control_eligible_sources control_eligible
        ON control_eligible.source_id = audit.control_source_id
       AND control_eligible.upstream_owner_id = audit.control_upstream_owner_id
      WHERE audit.audit_id = v_audit_id
        AND audit.primary_source_id = v_source_id
        AND audit.primary_upstream_owner_id = v_primary_owner
        AND audit.sport = NEW.sport
        AND audit.competition_scope IN (v_audit->>'competition', '*')
        AND audit.field_group = v_audit->>'field_group'
        AND audit.policy_version = v_audit->>'policy_version'
        AND audit.status = 'pass'
        AND audit.unresolved_material_discrepancies = 0
        AND audit.checked_at_utc <= NEW.prediction_time_utc
        AND audit.expires_at_utc > NEW.prediction_time_utc
        AND audit.control_upstream_owner_id <> v_primary_owner;
      IF v_audit_matches <> 1 THEN
        RAISE EXCEPTION 'archive QC audit is missing, stale, failed, unlicensed or not independent'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.validate_prediction_archive_sources() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.validate_prediction_archive_sources() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_two_owner_sources ON mfq.predictions;
DROP TRIGGER IF EXISTS trg_mfq_archive_primary_qc_sources ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_primary_qc_sources
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.validate_prediction_archive_sources();

    AND (threshold_policy->>'min_sample_size')::numeric <= 2147483647
    AND threshold_policy ? 'max_discrepancy_rate'
    AND jsonb_typeof(threshold_policy->'max_discrepancy_rate') = 'number'
    AND (threshold_policy->>'max_discrepancy_rate')::numeric BETWEEN 0 AND 1
  ),
  discrepancy_refs jsonb NOT NULL DEFAULT '[]'::jsonb
    CHECK (jsonb_typeof(discrepancy_refs) = 'array'),
  status text NOT NULL CHECK (status IN ('pass', 'warning', 'fail', 'expired')),
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT source_quality_audit_distinct_source CHECK (primary_source_id <> control_source_id),
  CONSTRAINT source_quality_audit_distinct_owner CHECK (primary_upstream_owner_id <> control_upstream_owner_id),
  CONSTRAINT source_quality_audit_scope_order CHECK (scope_end_utc > scope_start_utc),
  CONSTRAINT source_quality_audit_expiry_order CHECK (expires_at_utc > checked_at_utc),
  CONSTRAINT source_quality_audit_denominator CHECK (match_count + discrepancy_count = sample_size),
  CONSTRAINT source_quality_audit_pass_has_no_unresolved_material
    CHECK (status <> 'pass' OR unresolved_material_discrepancies = 0)
);

CREATE INDEX IF NOT EXISTS source_quality_audits_lookup_idx
  ON mfq.source_quality_audits
    (primary_source_id, sport, competition_scope, field_group, checked_at_utc DESC);

CREATE OR REPLACE FUNCTION mfq.validate_source_quality_audit()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_primary_owner uuid;
  v_control_owner uuid;
  v_primary_role text;
  v_control_role text;
  v_primary_enabled boolean;
  v_control_enabled boolean;
  v_primary_review_id bigint;
  v_control_review_id bigint;
  v_primary_status text;
  v_control_status text;
  v_primary_scopes text[];
  v_control_scopes text[];
BEGIN
  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_primary_owner, v_primary_role, v_primary_enabled,
         v_primary_review_id, v_primary_status, v_primary_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.primary_source_id;

  IF NOT FOUND OR v_primary_enabled IS DISTINCT FROM true
     OR v_primary_role NOT IN ('primary', 'both')
     OR v_primary_owner IS DISTINCT FROM NEW.primary_upstream_owner_id
     OR v_primary_review_id IS DISTINCT FROM NEW.primary_rights_review_id
     OR v_primary_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_primary_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'storage', 'model_training',
       'prediction_generation', 'public_output', 'commercial_use'
     ]::text[]) THEN
    RAISE EXCEPTION 'primary source lacks current role, owner provenance or full prediction-use rights'
      USING ERRCODE = '42501';
  END IF;

  SELECT s.upstream_owner_id, s.source_role, s.enabled,
         r.review_id, r.rights_review_status, r.permitted_use_scopes
    INTO v_control_owner, v_control_role, v_control_enabled,
         v_control_review_id, v_control_status, v_control_scopes
  FROM mfq.research_sources s
  JOIN mfq.source_rights_current r ON r.source_id = s.source_id
  WHERE s.source_id = NEW.control_source_id;

  IF NOT FOUND OR v_control_enabled IS DISTINCT FROM true
     OR v_control_role NOT IN ('control', 'both')
     OR v_control_owner IS DISTINCT FROM NEW.control_upstream_owner_id
     OR v_control_review_id IS DISTINCT FROM NEW.control_rights_review_id
     OR v_control_status IS DISTINCT FROM 'approved'
     OR NOT (coalesce(v_control_scopes, ARRAY[]::text[]) @> ARRAY[
       'collection', 'quality_validation'
     ]::text[]) THEN
    RAISE EXCEPTION 'control source lacks current independent QC-use rights or provenance'
      USING ERRCODE = '42501';
  END IF;

  IF NEW.primary_source_id = NEW.control_source_id
     OR NEW.primary_upstream_owner_id = NEW.control_upstream_owner_id THEN
    RAISE EXCEPTION 'primary and control sources must have genuinely independent upstream owners'
      USING ERRCODE = '42501';
  END IF;

  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION mfq.reject_source_quality_audit_mutation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'source quality audit history is append-only; insert a superseding audit'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_validate_source_quality_audit ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_validate_source_quality_audit
BEFORE INSERT ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.validate_source_quality_audit();

DROP TRIGGER IF EXISTS trg_mfq_source_quality_audits_append_only ON mfq.source_quality_audits;
CREATE TRIGGER trg_mfq_source_quality_audits_append_only
BEFORE UPDATE OR DELETE ON mfq.source_quality_audits
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_quality_audit_mutation();

ALTER TABLE mfq.source_quality_audits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_quality_audits FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_quality_audits TO service_role;
REVOKE ALL ON FUNCTION mfq.validate_source_quality_audit() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION mfq.reject_source_quality_audit_mutation() FROM PUBLIC, anon, authenticated;

-- A control source needs collection + QC-validation permission, not blanket
-- permission to train models, generate predictions, or redistribute its data.
CREATE OR REPLACE VIEW mfq.quality_control_eligible_sources
WITH (security_invoker = true)
AS
SELECT
  s.source_id,
  s.source_name,
  s.enabled,
  s.source_role,
  s.upstream_owner_id,
  r.review_id AS rights_review_id,
  r.reviewed_at_utc AS rights_reviewed_at_utc,
  r.basis_url AS rights_basis_url
FROM mfq.research_sources s
JOIN mfq.source_rights_current r ON r.source_id = s.source_id
WHERE s.enabled IS TRUE
  AND s.source_role IN ('control', 'both')
  AND s.upstream_owner_id IS NOT NULL
  AND r.rights_review_status = 'approved'
  AND r.permitted_use_scopes @> ARRAY['collection', 'quality_validation']::text[];

REVOKE ALL ON TABLE mfq.quality_control_eligible_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.quality_control_eligible_sources TO service_role;

-- Current operational views are retained for service-side inspection. Historical
-- prediction reads use the as-of RPCs below so later audits cannot leak backward.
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
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
  WHERE a.primary_source_id = h.source_id
    AND a.sport = h.sport
    AND a.competition_scope IN (h.competition, '*')
    AND a.field_group = 'participant_history'
    AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
    AND a.status = 'pass'
    AND a.unresolved_material_discrepancies = 0
    AND a.checked_at_utc <= clock_timestamp()
    AND a.expires_at_utc > clock_timestamp()
  ORDER BY a.checked_at_utc DESC
  LIMIT 1
) q ON true
WHERE NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL;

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
JOIN LATERAL (
  SELECT a.*
  FROM mfq.source_quality_audits a
  JOIN mfq.quality_control_eligible_sources control_rights
    ON control_rights.source_id = a.control_source_id
  WHERE a.primary_source_id = o.source_id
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
  );

REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

-- Point-in-time participant RPC: QC must have passed before the target kickoff
-- and remain unexpired at that kickoff. A later audit cannot leak into a backtest.
DROP FUNCTION IF EXISTS public.mfq_verified_history(text, date);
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
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
    WHERE a.primary_source_id = h.source_id
      AND a.sport = h.sport
      AND a.competition_scope IN (h.competition, '*')
      AND a.field_group = 'participant_history'
      AND a.scope_start_utc <= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.scope_end_utc >= (h.match_date::timestamp AT TIME ZONE 'UTC')
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_as_of_utc
      AND a.expires_at_utc > p_as_of_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE h.sport = upper(btrim(p_sport))
    AND h.match_date < p_before_date
    AND h.collected_at_utc < (p_before_date::timestamp AT TIME ZONE 'UTC')
    AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
    AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
  ORDER BY h.match_date ASC, h.canonical_event_key ASC, h.canonical_entity_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_history(text, date, timestamptz)
  TO service_role;

-- Point-in-time target facts and post-event labels use one primary source plus
-- a separate QC audit; the control source is never returned as a model feature.
DROP FUNCTION IF EXISTS public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[]);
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
  JOIN LATERAL (
    SELECT a.*
    FROM mfq.source_quality_audits a
    JOIN mfq.quality_control_eligible_sources control_rights
      ON control_rights.source_id = a.control_source_id
    WHERE a.primary_source_id = o.source_id
      AND a.sport = o.sport
      AND a.competition_scope IN (o.competition, '*')
      AND a.field_group = 'event_facts'
      AND a.scope_start_utc <= o.observed_at_utc
      AND a.scope_end_utc >= o.observed_at_utc
      AND a.status = 'pass'
      AND a.unresolved_material_discrepancies = 0
      AND a.checked_at_utc <= p_before_utc
      AND a.expires_at_utc > p_before_utc
    ORDER BY a.checked_at_utc DESC
    LIMIT 1
  ) q ON true
  WHERE o.sport = upper(btrim(p_sport))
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
    )
  ORDER BY o.canonical_fact_key, o.observed_at_utc DESC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;

COMMENT ON TABLE mfq.source_quality_audits IS
'Append-only independent QC evidence for rights-approved primary feeds. Does not grant rights or promote sources.';
COMMENT ON VIEW mfq.quality_control_eligible_sources IS
'Control sources approved only for collection and quality_validation; not automatically eligible as model features.';


-- Score-only football history remains a separate, non-feature dataset. It uses
-- the same primary/QC provenance and as-of cutoff, but never supplies missing
-- sport-specific model statistics.
DROP FUNCTION IF EXISTS public.mfq_verified_score_history(text, date, text[]);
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
  CROSS JOIN LATERAL public.mfq_verified_event_facts(
    upper(btrim(p_sport)), h.canonical_event_key, p_as_of_utc, NULL,
    ARRAY['final_score_after_90']::text[]
  ) f
  CROSS JOIN LATERAL (
    SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
  ) event_parts
  WHERE h.sport = upper(btrim(p_sport))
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

REVOKE ALL ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[])
  TO service_role;
COMMENT ON FUNCTION public.mfq_verified_score_history(text, date, timestamptz, text[]) IS
'Server-only score-only history reader using one rights-approved primary source, independent QC valid at the requested as-of timestamp, and no raw-data fallback. Score-only rows never satisfy detailed model-statistics requirements.';


-- Archive RPC now accepts primary feature sources; the database trigger
-- validates every independent QC audit reference before persistence.
CREATE OR REPLACE FUNCTION public.mfq_archive_rpc(p_action text, p_payload jsonb DEFAULT '{}'::jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'mfq'
AS $function$
DECLARE
    v_id uuid;
    v_prediction_id uuid;
    v_event_id text;
    v_sport text;
    v_market text;
    v_model_name text;
    v_model_version text;
    v_kickoff timestamptz;
    v_prediction_time timestamptz;
    v_captured timestamptz;
    v_settled timestamptz;
    v_probabilities jsonb;
    v_odds jsonb;
    v_sources jsonb;
    v_actual text;
    v_source_count integer;
    v_distinct_domains integer;
    v_total numeric;
    v_bad integer;
BEGIN
    IF p_payload IS NULL OR jsonb_typeof(p_payload) <> 'object' THEN
        RAISE EXCEPTION 'payload must be a JSON object' USING ERRCODE = '22023';
    END IF;

    IF p_action = 'health' THEN
        RETURN jsonb_build_object(
            'ok', true, 'archive', 'mfq', 'storage', 'supabase-postgres',
            'append_only', true,
            'predictions', (SELECT count(*) FROM mfq.predictions),
            'odds_snapshots', (SELECT count(*) FROM mfq.odds_snapshots),
            'settlements', (SELECT count(*) FROM mfq.settlements)
        );
    ELSIF p_action = 'prediction' THEN
        v_event_id := nullif(btrim(p_payload->>'event_id'), '');
        v_sport := upper(nullif(btrim(p_payload->>'sport'), ''));
        v_market := nullif(btrim(p_payload->>'market'), '');
        v_model_name := nullif(btrim(p_payload->>'model_name'), '');
        v_model_version := nullif(btrim(p_payload->>'model_version'), '');
        v_kickoff := (p_payload->>'kickoff_utc')::timestamptz;
        v_prediction_time := (p_payload->>'prediction_time_utc')::timestamptz;
        v_probabilities := p_payload->'probabilities';
        v_sources := p_payload->'data_sources';
        IF v_event_id IS NULL OR v_market IS NULL OR v_model_name IS NULL OR v_model_version IS NULL THEN
            RAISE EXCEPTION 'required prediction fields are missing' USING ERRCODE = '22023';
        END IF;
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
            RAISE EXCEPTION 'unsupported sport' USING ERRCODE = '22023';
        END IF;
        IF v_kickoff IS NULL OR v_prediction_time IS NULL OR v_prediction_time >= v_kickoff
           OR clock_timestamp() >= v_kickoff OR v_prediction_time > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'prediction must be archived before kickoff with a valid timestamp' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_probabilities) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'probabilities must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_probabilities);
        IF v_bad < 2 OR v_bad > 10 THEN
            RAISE EXCEPTION 'probabilities must contain 2 to 10 outcomes' USING ERRCODE = '22023';
        END IF;
        SELECT sum(value::numeric) INTO v_total FROM jsonb_each_text(v_probabilities);
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities)
         WHERE key = '' OR value::numeric < 0 OR value::numeric > 1;
        IF v_bad > 0 OR abs(v_total - 1) > 0.000001 THEN
            RAISE EXCEPTION 'probabilities must be in [0,1] and sum to 1' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_sources) <> 'array' OR jsonb_array_length(v_sources) < 1
           OR jsonb_array_length(v_sources) > 20 THEN
            RAISE EXCEPTION 'at least one rights-approved primary source with QC audit evidence is required' USING ERRCODE = '22023';
        END IF;
        SELECT count(*), count(DISTINCT lower(substring(item->>'url' from '^https://([^/:?#]+)')))
          INTO v_source_count, v_distinct_domains
          FROM jsonb_array_elements(v_sources) item
         WHERE item->>'rights_verified' = 'true'
           AND (item->>'name') IS NOT NULL
           AND (item->>'captured_at_utc')::timestamptz <= v_prediction_time
           AND (item->>'url') ~ '^https://[^/]+';
        IF v_source_count <> jsonb_array_length(v_sources) THEN
            RAISE EXCEPTION 'sources need server-validated rights and pre-prediction timestamps' USING ERRCODE = '22023';
        END IF;
        IF p_payload ? 'feature_snapshot_sha256'
           AND p_payload->>'feature_snapshot_sha256' IS NOT NULL
           AND p_payload->>'feature_snapshot_sha256' !~ '^[0-9a-fA-F]{64}$' THEN
            RAISE EXCEPTION 'feature snapshot hash must be SHA-256 hex' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.predictions (
            event_id,sport,market,kickoff_utc,prediction_time_utc,probabilities,
            model_name,model_version,data_sources,feature_snapshot_sha256,notes
        ) VALUES (
            v_event_id,v_sport,v_market,v_kickoff,v_prediction_time,v_probabilities,
            v_model_name,v_model_version,v_sources,
            nullif(p_payload->>'feature_snapshot_sha256',''),coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT DO NOTHING RETURNING prediction_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT prediction_id INTO v_id FROM mfq.predictions
             WHERE event_id=v_event_id AND market=v_market
               AND model_name=v_model_name AND model_version=v_model_version;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'prediction_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'prediction_id',v_id);

    ELSIF p_action = 'odds' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_captured := (p_payload->>'captured_at_utc')::timestamptz;
        v_odds := p_payload->'odds';
        IF v_prediction_id IS NULL OR nullif(btrim(p_payload->>'bookmaker'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required odds snapshot fields are missing' USING ERRCODE = '22023';
        END IF;
        IF (p_payload->>'idempotency_key') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'valid idempotency_key UUID is required' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_captured IS NULL OR v_captured >= v_kickoff OR clock_timestamp() >= v_kickoff
           OR v_captured > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'odds snapshot must be captured and archived before kickoff' USING ERRCODE = '22023';
        END IF;
        IF jsonb_typeof(v_odds) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'odds must be a JSON object' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_object_keys(v_odds);
        IF v_bad <> (SELECT count(*) FROM jsonb_object_keys(v_probabilities)) THEN
            RAISE EXCEPTION 'odds must include the complete outcome set' USING ERRCODE = '22023';
        END IF;
        SELECT count(*) INTO v_bad FROM jsonb_each_text(v_probabilities) p
          LEFT JOIN jsonb_each_text(v_odds) o ON o.key=p.key
         WHERE o.key IS NULL OR o.value::numeric <= 1;
        IF v_bad > 0 THEN RAISE EXCEPTION 'odds must match outcomes and be greater than 1' USING ERRCODE = '22023'; END IF;
        INSERT INTO mfq.odds_snapshots (
            prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            (p_payload->>'idempotency_key')::uuid
        ) ON CONFLICT DO NOTHING RETURNING odds_snapshot_id INTO v_id;
        IF v_id IS NULL THEN
            SELECT odds_snapshot_id INTO v_id FROM mfq.odds_snapshots
             WHERE idempotency_key=(p_payload->>'idempotency_key')::uuid;
            RETURN jsonb_build_object('ok',true,'duplicate',true,'odds_snapshot_id',v_id);
        END IF;
        RETURN jsonb_build_object('ok',true,'duplicate',false,'odds_snapshot_id',v_id);

    ELSIF p_action = 'settlement' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_actual := nullif(btrim(p_payload->>'actual'),'');
        v_settled := (p_payload->>'settled_at_utc')::timestamptz;
        IF v_prediction_id IS NULL OR v_actual IS NULL
           OR nullif(btrim(p_payload->>'settlement_rule'),'') IS NULL
           OR nullif(btrim(p_payload->>'source_name'),'') IS NULL THEN
            RAISE EXCEPTION 'required settlement fields are missing' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities INTO v_kickoff,v_probabilities
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_settled IS NULL OR v_settled < v_kickoff
           OR v_settled > clock_timestamp() + interval '30 seconds'
           OR clock_timestamp() < v_kickoff THEN
            RAISE EXCEPTION 'settlement must occur after kickoff' USING ERRCODE = '22023';
        END IF;
        IF NOT (v_probabilities ? v_actual) THEN
            RAISE EXCEPTION 'actual outcome is not in archived market outcomes' USING ERRCODE = '22023';
        END IF;
        INSERT INTO mfq.settlements (
            prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,notes
        ) VALUES (
            v_prediction_id,v_actual,left(p_payload->>'settlement_rule',500),v_settled,
            left(p_payload->>'source_name',120),coalesce(left(p_payload->>'source_url',1000),''),
            coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT (prediction_id) DO NOTHING;
        GET DIAGNOSTICS v_bad = ROW_COUNT;
        RETURN jsonb_build_object('ok',true,'duplicate',v_bad=0,'prediction_id',v_prediction_id);
    ELSE
        RAISE EXCEPTION 'unsupported archive action' USING ERRCODE = '22023';
    END IF;
END;
$function$;



-- Replace the historical two-owner archive guard. The prediction snapshot
-- contains primary feature sources only; QC audit references are nested on
-- each primary source record and the control feed is never recorded as a feature.
CREATE OR REPLACE FUNCTION mfq.validate_prediction_archive_sources()
RETURNS trigger
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $function$
DECLARE
  v_item jsonb;
  v_audit jsonb;
  v_total integer;
  v_unique_sources integer;
  v_source_id uuid;
  v_source_name text;
  v_source_url text;
  v_source_host text;
  v_base_host text;
  v_captured_at timestamptz;
  v_primary_owner uuid;
  v_audit_id uuid;
  v_audit_matches integer;
  v_seen_audit_ids uuid[] := ARRAY[]::uuid[];
BEGIN
  IF NEW.sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','NFL','NCAA_FOOTBALL','VOLLEYBALL','MLB') THEN
    RAISE EXCEPTION 'unsupported Match-Factor archive sport' USING ERRCODE = '22023';
  END IF;
  IF jsonb_typeof(NEW.data_sources) IS DISTINCT FROM 'array' THEN
    RAISE EXCEPTION 'archive data_sources must be an array' USING ERRCODE = '22023';
  END IF;
  v_total := jsonb_array_length(NEW.data_sources);
  IF v_total < 1 OR v_total > 20 THEN
    RAISE EXCEPTION 'archive requires between one and twenty primary feature sources' USING ERRCODE = '22023';
  END IF;
  SELECT count(DISTINCT item->>'source_id') INTO v_unique_sources
  FROM jsonb_array_elements(NEW.data_sources) item;
  IF v_unique_sources <> v_total THEN
    RAISE EXCEPTION 'archive primary source IDs must be unique' USING ERRCODE = '22023';
  END IF;

  FOR v_item IN SELECT value FROM jsonb_array_elements(NEW.data_sources)
  LOOP
    v_source_id := nullif(v_item->>'source_id','')::uuid;
    v_source_name := nullif(btrim(v_item->>'name'),'');
    v_source_url := nullif(btrim(v_item->>'url'),'');
    v_captured_at := nullif(v_item->>'captured_at_utc','')::timestamptz;
    IF v_source_id IS NULL OR v_source_name IS NULL OR v_source_url IS NULL
       OR v_captured_at IS NULL OR v_captured_at > NEW.prediction_time_utc
       OR v_item->>'rights_verified' IS DISTINCT FROM 'true' THEN
      RAISE EXCEPTION 'archive primary source record is incomplete or not pre-prediction'
        USING ERRCODE = '22023';
    END IF;
    IF v_source_url !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'archive primary source URL must use HTTPS' USING ERRCODE = '22023';
    END IF;

    SELECT eligible.upstream_owner_id, registry.base_url
      INTO v_primary_owner, v_base_host
    FROM mfq.prediction_eligible_sources eligible
    JOIN mfq.research_sources registry ON registry.source_id = eligible.source_id
    WHERE eligible.source_id = v_source_id
      AND eligible.source_name = v_source_name
      AND registry.source_role IN ('primary', 'both');
    IF NOT FOUND OR v_primary_owner IS NULL THEN
      RAISE EXCEPTION 'archive source is not an approved primary feature source'
        USING ERRCODE = '42501';
    END IF;

    IF v_base_host IS NULL OR v_base_host !~ '^https://[^/]+' THEN
      RAISE EXCEPTION 'registered primary source has no valid HTTPS base URL'
        USING ERRCODE = '42501';
    END IF;
    v_source_host := lower(substring(v_source_url FROM '^https://([^/:?#]+)'));
    v_base_host := lower(regexp_replace(substring(v_base_host FROM '^https://([^/:?#]+)'), '^www[.]', ''));
    IF v_source_host <> v_base_host AND v_source_host NOT LIKE '%.' || v_base_host THEN
      RAISE EXCEPTION 'archive URL does not match the registered primary source'
        USING ERRCODE = '42501';
    END IF;

    IF jsonb_typeof(v_item->'qc_audits') IS DISTINCT FROM 'array'
       OR jsonb_array_length(v_item->'qc_audits') < 1
       OR jsonb_array_length(v_item->'qc_audits') > 20 THEN
      RAISE EXCEPTION 'each primary source requires one or more QC audit references'
        USING ERRCODE = '22023';
    END IF;

    FOR v_audit IN SELECT value FROM jsonb_array_elements(v_item->'qc_audits')
    LOOP
      v_audit_id := nullif(v_audit->>'audit_id','')::uuid;
      IF v_audit_id IS NULL
         OR nullif(btrim(v_audit->>'field_group'),'') IS NULL
         OR nullif(btrim(v_audit->>'competition'),'') IS NULL
         OR nullif(btrim(v_audit->>'policy_version'),'') IS NULL
         OR v_audit_id = ANY(v_seen_audit_ids) THEN
        RAISE EXCEPTION 'QC audit references must be complete and unique'
          USING ERRCODE = '22023';
      END IF;
      v_seen_audit_ids := array_append(v_seen_audit_ids, v_audit_id);

      SELECT count(*) INTO v_audit_matches
      FROM mfq.source_quality_audits audit
      JOIN mfq.quality_control_eligible_sources control_eligible
        ON control_eligible.source_id = audit.control_source_id
       AND control_eligible.upstream_owner_id = audit.control_upstream_owner_id
      WHERE audit.audit_id = v_audit_id
        AND audit.primary_source_id = v_source_id
        AND audit.primary_upstream_owner_id = v_primary_owner
        AND audit.sport = NEW.sport
        AND audit.competition_scope IN (v_audit->>'competition', '*')
        AND audit.field_group = v_audit->>'field_group'
        AND audit.policy_version = v_audit->>'policy_version'
        AND audit.status = 'pass'
        AND audit.unresolved_material_discrepancies = 0
        AND audit.checked_at_utc <= NEW.prediction_time_utc
        AND audit.expires_at_utc > NEW.prediction_time_utc
        AND audit.control_upstream_owner_id <> v_primary_owner;
      IF v_audit_matches <> 1 THEN
        RAISE EXCEPTION 'archive QC audit is missing, stale, failed, unlicensed or not independent'
          USING ERRCODE = '42501';
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.validate_prediction_archive_sources() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.validate_prediction_archive_sources() TO service_role;
DROP TRIGGER IF EXISTS trg_mfq_archive_two_owner_sources ON mfq.predictions;
DROP TRIGGER IF EXISTS trg_mfq_archive_primary_qc_sources ON mfq.predictions;
CREATE TRIGGER trg_mfq_archive_primary_qc_sources
BEFORE INSERT ON mfq.predictions
FOR EACH ROW EXECUTE FUNCTION mfq.validate_prediction_archive_sources();
