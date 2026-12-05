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
    jsonb_typeof(threshold_policy) = 'object' AND threshold_policy <> '{}'::jsonb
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
  qc_expires_at_utc timestamptz, qc_policy_version text,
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
    q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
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
  qc_expires_at_utc timestamptz, qc_policy_version text,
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
    q.sample_size, q.match_count, q.discrepancy_count, q.unresolved_material_discrepancies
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
  qc_expires_at_utc timestamptz, qc_policy_version text,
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
    f.qc_policy_version, f.qc_sample_size, f.qc_match_count,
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
