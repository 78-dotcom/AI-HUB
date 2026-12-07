-- Protected, point-in-time research reader. Only enabled, rights-cleared,
-- rights-reviewed and owner-mapped sources are returned. This remains
-- research-only: no row is made prediction-eligible.
CREATE OR REPLACE FUNCTION public.mfq_read_research_bundle(
  p_sport text,
  p_cutoff_utc timestamp with time zone,
  p_limit integer DEFAULT 250,
  p_offset integer DEFAULT 0,
  p_fact_types text[] DEFAULT NULL::text[],
  p_entity_names text[] DEFAULT NULL::text[]
)
RETURNS jsonb
LANGUAGE plpgsql
STABLE
SECURITY INVOKER
SET search_path TO ''
SET statement_timeout TO '10s'
AS $function$
DECLARE
  v_limit integer;
  v_offset integer;
  v_sport_labels text[];
  v_observations jsonb := '[]'::jsonb;
  v_history jsonb := '[]'::jsonb;
  v_score_history jsonb := '[]'::jsonb;
  v_verified_entity_history jsonb := '[]'::jsonb;
  v_observations_total bigint := 0;
  v_history_total bigint := 0;
  v_score_history_total bigint := 0;
  v_verified_entity_history_total bigint := 0;
BEGIN
  IF NOT mfq.mfq_archive_request_authorized() THEN
    RAISE insufficient_privilege USING MESSAGE = 'Valid MFQ archive credential is required';
  END IF;
  IF p_cutoff_utc IS NULL OR p_cutoff_utc > pg_catalog.statement_timestamp() THEN
    RAISE invalid_parameter_value USING MESSAGE = 'A non-future p_cutoff_utc is required';
  END IF;
  IF p_sport IS NULL OR pg_catalog.length(pg_catalog.btrim(p_sport)) = 0 THEN
    RAISE invalid_parameter_value USING MESSAGE = 'p_sport is required';
  END IF;
  IF p_fact_types IS NOT NULL AND pg_catalog.cardinality(p_fact_types) = 0 THEN
    RAISE invalid_parameter_value USING MESSAGE = 'p_fact_types cannot be empty';
  END IF;
  IF p_entity_names IS NOT NULL AND pg_catalog.cardinality(p_entity_names) = 0 THEN
    RAISE invalid_parameter_value USING MESSAGE = 'p_entity_names cannot be empty';
  END IF;

  v_sport_labels := coalesce(mfq.mfq_sport_labels(p_sport), ARRAY[]::text[]);
  IF pg_catalog.cardinality(v_sport_labels) = 0 THEN
    RAISE invalid_parameter_value USING MESSAGE = 'Unsupported MFQ sport';
  END IF;

  v_limit := least(greatest(coalesce(p_limit, 250), 1), 500);
  v_offset := least(greatest(coalesce(p_offset, 0), 0), 10000);

  -- Avoid scanning large historical tables when this sport has no source
  -- that is enabled, rights-cleared, rights-reviewed and owner-mapped.
  IF NOT EXISTS (
    SELECT 1
    FROM mfq.research_sources rs
    JOIN mfq.source_owner_registry own
      ON own.upstream_owner_id = rs.upstream_owner_id
    WHERE rs.enabled IS TRUE
      AND rs.rights_cleared IS TRUE
      AND rs.rights_reviewed_at_utc IS NOT NULL
      AND NULLIF(pg_catalog.btrim(rs.rights_notes), '') IS NOT NULL
      AND rs.upstream_owner_id IS NOT NULL
      AND NULLIF(pg_catalog.btrim(own.owner_key), '') IS NOT NULL
      AND NULLIF(pg_catalog.btrim(own.verification_basis), '') IS NOT NULL
      AND EXISTS (
        SELECT 1
        FROM pg_catalog.unnest(rs.sport_scope) AS scope(value)
        WHERE pg_catalog.upper(scope.value) = ANY(v_sport_labels)
      )
  ) THEN
    RETURN pg_catalog.jsonb_build_object(
      'sport_filter', pg_catalog.upper(p_sport),
      'cutoff_utc', p_cutoff_utc,
      'limit', v_limit,
      'offset', v_offset,
      'prediction_eligible', false,
      'source_gate', 'no_rights_cleared_owner_mapped_source_for_sport',
      'research_observations', pg_catalog.jsonb_build_object('total', 0, 'rows', '[]'::jsonb),
      'entity_match_history', pg_catalog.jsonb_build_object('total', 0, 'rows', '[]'::jsonb),
      'verified_score_history', pg_catalog.jsonb_build_object('total', 0, 'rows', '[]'::jsonb),
      'verified_entity_match_history', pg_catalog.jsonb_build_object('total', 0, 'rows', '[]'::jsonb)
    );
  END IF;

  SELECT count(*)
  INTO v_observations_total
  FROM mfq.research_observations o
  JOIN mfq.research_sources s
    ON s.source_id = o.source_id
   AND s.enabled IS TRUE
   AND s.rights_cleared IS TRUE
   AND s.rights_reviewed_at_utc IS NOT NULL
   AND NULLIF(pg_catalog.btrim(s.rights_notes), '') IS NOT NULL
   AND s.upstream_owner_id IS NOT NULL
  JOIN mfq.source_owner_registry own
    ON own.upstream_owner_id = s.upstream_owner_id
   AND NULLIF(pg_catalog.btrim(own.owner_key), '') IS NOT NULL
   AND NULLIF(pg_catalog.btrim(own.verification_basis), '') IS NOT NULL
  WHERE o.observed_at_utc < p_cutoff_utc
    AND pg_catalog.upper(o.sport) = ANY(v_sport_labels)
    AND (p_fact_types IS NULL OR o.fact_type = ANY(p_fact_types))
    AND EXISTS (
      SELECT 1 FROM pg_catalog.unnest(s.sport_scope) AS scope(value)
      WHERE pg_catalog.upper(scope.value) = ANY(v_sport_labels)
    );

  WITH page AS (
    SELECT
      o.observation_id, o.sport, o.competition, o.event_name, o.subject,
      o.fact_type, o.fact_value, o.confidence, o.source_id, o.source_url,
      o.observed_at_utc, o.valid_for_utc, o.notes,
      o.canonical_event_key, o.canonical_fact_key,
      s.source_name, s.source_type, s.reliability_tier,
      s.enabled AS source_enabled,
      s.rights_cleared AS source_rights_cleared,
      s.rights_reviewed_at_utc, s.rights_notes, s.sport_scope, s.base_url,
      s.upstream_owner_id, own.owner_key, own.owner_name,
      own.verification_basis, own.notes AS owner_notes,
      (o.canonical_event_key IS NOT NULL AND o.canonical_fact_key IS NOT NULL)
        AS canonical_identity_complete,
      false AS prediction_eligible
    FROM mfq.research_observations o
    JOIN mfq.research_sources s
      ON s.source_id = o.source_id
     AND s.enabled IS TRUE
     AND s.rights_cleared IS TRUE
     AND s.rights_reviewed_at_utc IS NOT NULL
     AND NULLIF(pg_catalog.btrim(s.rights_notes), '') IS NOT NULL
     AND s.upstream_owner_id IS NOT NULL
    JOIN mfq.source_owner_registry own
      ON own.upstream_owner_id = s.upstream_owner_id
     AND NULLIF(pg_catalog.btrim(own.owner_key), '') IS NOT NULL
     AND NULLIF(pg_catalog.btrim(own.verification_basis), '') IS NOT NULL
    WHERE o.observed_at_utc < p_cutoff_utc
      AND pg_catalog.upper(o.sport) = ANY(v_sport_labels)
      AND (p_fact_types IS NULL OR o.fact_type = ANY(p_fact_types))
      AND EXISTS (
        SELECT 1 FROM pg_catalog.unnest(s.sport_scope) AS scope(value)
        WHERE pg_catalog.upper(scope.value) = ANY(v_sport_labels)
      )
    ORDER BY o.observed_at_utc DESC, o.observation_id
    LIMIT v_limit OFFSET v_offset
  )
  SELECT coalesce(
    pg_catalog.jsonb_agg(
      pg_catalog.to_jsonb(page)
      ORDER BY page.observed_at_utc DESC, page.observation_id
    ),
    '[]'::jsonb
  )
  INTO v_observations
  FROM page;

  SELECT count(*)
  INTO v_history_total
  FROM mfq.entity_match_history h
  JOIN mfq.research_sources s
    ON s.source_id = h.source_id
   AND s.enabled IS TRUE
   AND s.rights_cleared IS TRUE
   AND s.rights_reviewed_at_utc IS NOT NULL
   AND NULLIF(pg_catalog.btrim(s.rights_notes), '') IS NOT NULL
   AND s.upstream_owner_id IS NOT NULL
  JOIN mfq.source_owner_registry own
    ON own.upstream_owner_id = s.upstream_owner_id
   AND NULLIF(pg_catalog.btrim(own.owner_key), '') IS NOT NULL
   AND NULLIF(pg_catalog.btrim(own.verification_basis), '') IS NOT NULL
  WHERE h.collected_at_utc < p_cutoff_utc
    AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
    AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
    AND (p_entity_names IS NULL OR h.entity_name = ANY(p_entity_names))
    AND EXISTS (
      SELECT 1 FROM pg_catalog.unnest(s.sport_scope) AS scope(value)
      WHERE pg_catalog.upper(scope.value) = ANY(v_sport_labels)
    );

  WITH page AS (
    SELECT
      h.history_id, h.sport, h.competition, h.season, h.match_id,
      h.match_date, h.entity_type, h.entity_name, h.opponent_name,
      h.opponent_strength, h.venue_or_surface, h.result, h.score,
      h.stats, h.lineup_context, h.source_id, h.source_url,
      h.collected_at_utc, h.quality_status, h.notes,
      h.canonical_event_key, h.canonical_entity_key,
      s.source_name, s.source_type, s.reliability_tier,
      s.enabled AS source_enabled,
      s.rights_cleared AS source_rights_cleared,
      s.rights_reviewed_at_utc, s.rights_notes, s.sport_scope, s.base_url,
      s.upstream_owner_id, own.owner_key, own.owner_name,
      own.verification_basis, own.notes AS owner_notes,
      (h.canonical_event_key IS NOT NULL AND h.canonical_entity_key IS NOT NULL)
        AS canonical_identity_complete,
      false AS prediction_eligible
    FROM mfq.entity_match_history h
    JOIN mfq.research_sources s
      ON s.source_id = h.source_id
     AND s.enabled IS TRUE
     AND s.rights_cleared IS TRUE
     AND s.rights_reviewed_at_utc IS NOT NULL
     AND NULLIF(pg_catalog.btrim(s.rights_notes), '') IS NOT NULL
     AND s.upstream_owner_id IS NOT NULL
    JOIN mfq.source_owner_registry own
      ON own.upstream_owner_id = s.upstream_owner_id
     AND NULLIF(pg_catalog.btrim(own.owner_key), '') IS NOT NULL
     AND NULLIF(pg_catalog.btrim(own.verification_basis), '') IS NOT NULL
    WHERE h.collected_at_utc < p_cutoff_utc
      AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
      AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
      AND (p_entity_names IS NULL OR h.entity_name = ANY(p_entity_names))
      AND EXISTS (
        SELECT 1 FROM pg_catalog.unnest(s.sport_scope) AS scope(value)
        WHERE pg_catalog.upper(scope.value) = ANY(v_sport_labels)
      )
    ORDER BY h.match_date DESC, h.collected_at_utc DESC, h.history_id
    LIMIT v_limit OFFSET v_offset
  )
  SELECT coalesce(
    pg_catalog.jsonb_agg(
      pg_catalog.to_jsonb(page)
      ORDER BY page.match_date DESC, page.collected_at_utc DESC, page.history_id
    ),
    '[]'::jsonb
  )
  INTO v_history
  FROM page;

  SELECT count(*)
  INTO v_verified_entity_history_total
  FROM mfq.verified_entity_match_history_3source h
  WHERE h.latest_collected_at_utc < p_cutoff_utc
    AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
    AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
    AND (p_entity_names IS NULL OR h.entity_name = ANY(p_entity_names));

  WITH page AS (
    SELECT h.*
    FROM mfq.verified_entity_match_history_3source h
    WHERE h.latest_collected_at_utc < p_cutoff_utc
      AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
      AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
      AND (p_entity_names IS NULL OR h.entity_name = ANY(p_entity_names))
    ORDER BY h.match_date DESC, h.latest_collected_at_utc DESC,
             h.canonical_event_key, h.canonical_entity_key
    LIMIT v_limit OFFSET v_offset
  )
  SELECT coalesce(
    pg_catalog.jsonb_agg(
      pg_catalog.to_jsonb(page)
      ORDER BY page.match_date DESC, page.latest_collected_at_utc DESC,
               page.canonical_event_key, page.canonical_entity_key
    ),
    '[]'::jsonb
  )
  INTO v_verified_entity_history
  FROM page;

  -- Verified football scores are only relevant to football requests. Skipping
  -- this aggregate for other sports avoids needless work under the anon timeout.
  IF 'FOOTBALL' = ANY(v_sport_labels) THEN
    SELECT count(*)
    INTO v_score_history_total
    FROM mfq.verified_score_history h
    WHERE h.latest_collected_at_utc < p_cutoff_utc
      AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
      AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
      AND (
        p_entity_names IS NULL
        OR mfq.normalize_football_team(h.entity_name) IN (
          SELECT mfq.normalize_football_team(name)
          FROM pg_catalog.unnest(p_entity_names) AS names(name)
        )
      );

    WITH page AS (
      SELECT h.*
      FROM mfq.verified_score_history h
      WHERE h.latest_collected_at_utc < p_cutoff_utc
        AND h.match_date < (p_cutoff_utc AT TIME ZONE 'UTC')::date
        AND pg_catalog.upper(h.sport) = ANY(v_sport_labels)
        AND (
          p_entity_names IS NULL
          OR mfq.normalize_football_team(h.entity_name) IN (
            SELECT mfq.normalize_football_team(name)
            FROM pg_catalog.unnest(p_entity_names) AS names(name)
          )
        )
      ORDER BY h.match_date DESC, h.latest_collected_at_utc DESC,
               h.canonical_event_key, h.canonical_entity_key
      LIMIT v_limit OFFSET v_offset
    )
    SELECT coalesce(
      pg_catalog.jsonb_agg(
        pg_catalog.to_jsonb(page) || pg_catalog.jsonb_build_object('prediction_eligible', false)
        ORDER BY page.match_date DESC, page.latest_collected_at_utc DESC,
                 page.canonical_event_key, page.canonical_entity_key
      ),
      '[]'::jsonb
    )
    INTO v_score_history
    FROM page;
  END IF;

  RETURN pg_catalog.jsonb_build_object(
    'sport_filter', pg_catalog.upper(p_sport),
    'cutoff_utc', p_cutoff_utc,
    'limit', v_limit,
    'offset', v_offset,
    'prediction_eligible', false,
    'source_gate', 'rights_cleared_reviewed_owner_mapped',
    'research_observations', pg_catalog.jsonb_build_object('total', v_observations_total, 'rows', v_observations),
    'entity_match_history', pg_catalog.jsonb_build_object('total', v_history_total, 'rows', v_history),
    'verified_score_history', pg_catalog.jsonb_build_object('total', v_score_history_total, 'rows', v_score_history),
    'verified_entity_match_history', pg_catalog.jsonb_build_object('total', v_verified_entity_history_total, 'rows', v_verified_entity_history)
  );
END;
$function$;


REVOKE ALL ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) FROM PUBLIC, authenticated;
GRANT EXECUTE ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) TO anon, service_role;
