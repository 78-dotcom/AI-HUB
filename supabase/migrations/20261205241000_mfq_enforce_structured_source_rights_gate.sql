-- Structured, auditable rights clearance for every source used by the
-- Match-Factor prediction pipeline. No source is approved by default.
-- Rights decisions are append-only; the latest decision is authoritative.
-- Prediction views require explicit collection, storage, training,
-- prediction-generation, public-output and commercial-use permission.

CREATE TABLE IF NOT EXISTS mfq.source_rights_reviews (
  review_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id) ON DELETE RESTRICT,
  review_status text NOT NULL CHECK (review_status IN ('approved', 'restricted', 'rejected')),
  permitted_use_scopes text[] NOT NULL DEFAULT '{}'::text[],
  reviewed_at_utc timestamptz NOT NULL,
  reviewed_by text NOT NULL CHECK (length(btrim(reviewed_by)) > 0),
  basis_url text NOT NULL CHECK (basis_url ~ '^https://'),
  review_notes text NOT NULL CHECK (length(btrim(review_notes)) > 0),
  created_at_utc timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT source_rights_scopes_allowed CHECK (
    permitted_use_scopes <@ ARRAY[
      'collection',
      'storage',
      'model_training',
      'prediction_generation',
      'public_output',
      'commercial_use',
      'redistribution'
    ]::text[]
  ),
  CONSTRAINT source_rights_decision_scopes_consistent CHECK (
    (review_status = 'approved' AND cardinality(permitted_use_scopes) > 0)
    OR
    (review_status IN ('restricted', 'rejected') AND cardinality(permitted_use_scopes) = 0)
  )
);

CREATE INDEX IF NOT EXISTS source_rights_reviews_latest_idx
  ON mfq.source_rights_reviews (source_id, review_id DESC);

CREATE OR REPLACE FUNCTION mfq.reject_source_rights_review_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $function$
BEGIN
  RAISE EXCEPTION 'source rights review history is append-only; insert a superseding review'
    USING ERRCODE = '55000';
END;
$function$;

DROP TRIGGER IF EXISTS trg_mfq_source_rights_reviews_append_only
  ON mfq.source_rights_reviews;
CREATE TRIGGER trg_mfq_source_rights_reviews_append_only
BEFORE UPDATE OR DELETE ON mfq.source_rights_reviews
FOR EACH ROW EXECUTE FUNCTION mfq.reject_source_rights_review_mutation();

ALTER TABLE mfq.source_rights_reviews ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE mfq.source_rights_reviews FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON TABLE mfq.source_rights_reviews TO service_role;
GRANT USAGE, SELECT ON SEQUENCE mfq.source_rights_reviews_review_id_seq TO service_role;
REVOKE ALL ON FUNCTION mfq.reject_source_rights_review_mutation() FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE VIEW mfq.source_rights_current
WITH (security_invoker = true)
AS
SELECT
  s.source_id,
  s.source_name,
  s.enabled,
  s.upstream_owner_id,
  COALESCE(r.review_status, 'unreviewed') AS rights_review_status,
  COALESCE(r.permitted_use_scopes, ARRAY[]::text[]) AS permitted_use_scopes,
  r.reviewed_at_utc,
  r.reviewed_by,
  r.basis_url,
  r.review_notes,
  r.review_id
FROM mfq.research_sources s
LEFT JOIN LATERAL (
  SELECT rr.*
  FROM mfq.source_rights_reviews rr
  WHERE rr.source_id = s.source_id
  ORDER BY rr.review_id DESC
  LIMIT 1
) r ON true;

CREATE OR REPLACE VIEW mfq.prediction_eligible_sources
WITH (security_invoker = true)
AS
SELECT
  source_id,
  source_name,
  enabled,
  upstream_owner_id,
  permitted_use_scopes,
  review_id AS rights_review_id,
  reviewed_at_utc AS rights_reviewed_at_utc,
  basis_url AS rights_basis_url
FROM mfq.source_rights_current
WHERE enabled IS TRUE
  AND upstream_owner_id IS NOT NULL
  AND rights_review_status = 'approved'
  AND permitted_use_scopes @> ARRAY[
    'collection',
    'storage',
    'model_training',
    'prediction_generation',
    'public_output',
    'commercial_use'
  ]::text[];

REVOKE ALL ON TABLE mfq.source_rights_current FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.prediction_eligible_sources FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.source_rights_current TO service_role;
GRANT SELECT ON TABLE mfq.prediction_eligible_sources TO service_role;

-- Enforce the same rights gate at the raw-data persistence boundary. This
-- prevents service-role ingestion from bypassing the verified views.
CREATE OR REPLACE FUNCTION mfq.require_prediction_source_rights()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog
AS $function$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM mfq.prediction_eligible_sources eligible
    WHERE eligible.source_id = NEW.source_id
  ) THEN
    RAISE EXCEPTION
      'Source % is not approved for Match-Factor collection, storage, model training, prediction generation, public output and commercial use',
      NEW.source_id
      USING ERRCODE = '42501';
  END IF;
  RETURN NEW;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.require_prediction_source_rights() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.research_observations;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.research_observations
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.entity_match_history;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.entity_match_history
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

DROP TRIGGER IF EXISTS trg_mfq_require_prediction_source_rights
  ON mfq.openligadb_match_staging;
CREATE TRIGGER trg_mfq_require_prediction_source_rights
BEFORE INSERT OR UPDATE ON mfq.openligadb_match_staging
FOR EACH ROW EXECUTE FUNCTION mfq.require_prediction_source_rights();

-- Reassert Match-Factor's current two-independent-owner corroboration gate.
-- Two genuinely independent upstream owners are sufficient; aliases and mirrors count once.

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
  min(o.canonical_fact_key) AS canonical_fact_key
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

CREATE OR REPLACE VIEW mfq.verified_entity_match_history
WITH (security_invoker = true)
AS
SELECT
  min(h.sport) AS sport,
  min(h.competition) AS competition,
  min(h.season) AS season,
  min(h.match_id) AS match_id,
  min(h.match_date) AS match_date,
  min(h.entity_type) AS entity_type,
  min(h.entity_name) AS entity_name,
  min(h.opponent_name) AS opponent_name,
  min(h.result) AS result,
  min(h.score) AS score,
  min(h.stats::text)::jsonb AS stats,
  min(h.lineup_context::text)::jsonb AS lineup_context,
  count(DISTINCT s.upstream_owner_id) AS independent_owner_count,
  array_agg(DISTINCT s.source_name ORDER BY s.source_name) AS corroborating_sources,
  max(h.collected_at_utc) AS latest_collected_at_utc,
  min(h.canonical_event_key) AS canonical_event_key,
  min(h.canonical_entity_key) AS canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.prediction_eligible_sources s ON s.source_id = h.source_id
WHERE s.enabled IS TRUE
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(h.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(h.canonical_entity_key), '') IS NOT NULL
GROUP BY h.canonical_event_key, h.canonical_entity_key
HAVING count(DISTINCT s.upstream_owner_id) >= 2
   AND count(DISTINCT h.sport) = 1
   AND count(DISTINCT h.competition) = 1
   AND count(DISTINCT h.season) = 1
   AND count(DISTINCT h.match_date) = 1
   AND count(DISTINCT h.entity_type) = 1
   AND count(DISTINCT h.entity_name) = 1
   AND count(DISTINCT h.opponent_name) = 1
   AND count(DISTINCT h.result) = 1
   AND count(DISTINCT h.score) = 1
   AND count(DISTINCT h.stats) = 1
   AND count(DISTINCT h.lineup_context) = 1;

CREATE OR REPLACE VIEW mfq.verified_score_history
WITH (security_invoker = true)
AS
SELECT
  h.sport,
  h.competition,
  h.season,
  h.match_id,
  h.match_date,
  h.entity_type,
  h.entity_name,
  h.opponent_name,
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN
      CASE
        WHEN (f.fact_value ->> 'home_score')::integer > (f.fact_value ->> 'away_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'home_score')::integer = (f.fact_value ->> 'away_score')::integer THEN 'D'
        ELSE 'L'
      END
    ELSE
      CASE
        WHEN (f.fact_value ->> 'away_score')::integer > (f.fact_value ->> 'home_score')::integer THEN 'W'
        WHEN (f.fact_value ->> 'away_score')::integer = (f.fact_value ->> 'home_score')::integer THEN 'D'
        ELSE 'L'
      END
  END AS result,
  CASE
    WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3)
      THEN (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
    ELSE (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
  END AS score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) AS stats,
  jsonb_build_object(
    'home_away',
    CASE
      WHEN mfq.normalize_football_team(h.entity_name) = mfq.normalize_football_team(event_parts.parts ->> 3) THEN 'home'
      ELSE 'away'
    END,
    'lineups_verified', false
  ) AS lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc AS latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key
FROM mfq.entity_match_history h
JOIN mfq.prediction_eligible_sources source
  ON source.source_id = h.source_id
 AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 AND source.enabled IS TRUE
JOIN mfq.verified_research_facts f
  ON f.canonical_event_key = h.canonical_event_key
 AND f.sport = 'FOOTBALL'
 AND f.competition = h.competition
 AND f.fact_type = 'final_score_after_90'
 AND f.independent_owner_count >= 2
CROSS JOIN LATERAL (
  SELECT substring(h.canonical_event_key, '^mfq:v1:event:(.*)$')::jsonb AS parts
) event_parts
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.canonical_event_key IS NOT NULL
  AND h.canonical_entity_key IS NOT NULL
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
  );

REVOKE ALL ON TABLE mfq.verified_research_facts FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE mfq.verified_score_history FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE mfq.verified_research_facts TO service_role;
GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;
GRANT SELECT ON TABLE mfq.verified_score_history TO service_role;
