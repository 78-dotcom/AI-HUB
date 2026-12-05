-- Server-only, rights-filtered access to two-owner event facts.
-- The RPC is used for target-event lineup/injury checks and post-event labels.
-- It returns source IDs as well as owner/source counts so application code can
-- independently validate provenance without exposing the private mfq schema.

CREATE OR REPLACE VIEW mfq.verified_research_facts
WITH (security_invoker = true)
AS
SELECT
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) AS fact_key,
  min(o.sport) AS sport,
  min(o.competition) AS competition,
  min(o.event_name) AS event_name,
  min(o.subject) AS subject,
  min(o.fact_type) AS fact_type,
  min(o.fact_value::text)::jsonb AS fact_value,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(o.observed_at_utc) AS latest_observed_at_utc,
  min(o.canonical_event_key) AS canonical_event_key,
  min(o.canonical_fact_key) AS canonical_fact_key,
  array_agg(DISTINCT s.source_id ORDER BY s.source_id) AS corroborating_source_ids
FROM mfq.research_observations o
JOIN mfq.prediction_eligible_sources s ON s.source_id = o.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
GROUP BY o.canonical_event_key, o.canonical_fact_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;

CREATE OR REPLACE FUNCTION public.mfq_verified_event_facts(
  p_sport text,
  p_canonical_event_key text,
  p_before_utc timestamptz,
  p_after_utc timestamptz DEFAULT NULL,
  p_fact_types text[] DEFAULT NULL
)
RETURNS TABLE (
  fact_key text,
  sport text,
  competition text,
  event_name text,
  subject text,
  fact_type text,
  fact_value jsonb,
  independent_owner_count bigint,
  corroborating_sources text[],
  corroborating_source_ids uuid[],
  latest_observed_at_utc timestamptz,
  canonical_event_key text,
  canonical_fact_key text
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
  SELECT
    v.fact_key, v.sport, v.competition, v.event_name, v.subject,
    v.fact_type, v.fact_value, v.independent_owner_count,
    v.corroborating_sources, v.corroborating_source_ids,
    v.latest_observed_at_utc, v.canonical_event_key, v.canonical_fact_key
  FROM mfq.verified_research_facts v
  WHERE v.sport = upper(btrim(p_sport))
    AND v.canonical_event_key = p_canonical_event_key
    AND v.latest_observed_at_utc < p_before_utc
    AND (p_after_utc IS NULL OR v.latest_observed_at_utc >= p_after_utc)
    AND (p_fact_types IS NULL OR v.fact_type = ANY(p_fact_types))
  ORDER BY v.latest_observed_at_utc ASC, v.canonical_fact_key ASC;
END;
$function$;

REVOKE ALL ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_verified_event_facts(text, text, timestamptz, timestamptz, text[])
  TO service_role;
