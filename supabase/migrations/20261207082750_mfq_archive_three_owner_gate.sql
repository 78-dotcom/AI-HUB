-- Enforce the current three-independent-upstream-owner rule at the archive boundary.
-- Odds snapshots may still be recorded from one bookmaker quote; result/prediction
-- evidence must use three independent upstream owners.
CREATE OR REPLACE FUNCTION mfq.verify_archive_sources(
    p_sources jsonb,
    p_cutoff_utc timestamptz,
    p_min_distinct_owners integer,
    p_sport text,
    p_allowed_source_types text[]
)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO 'pg_catalog', 'mfq'
AS $function$
DECLARE
    v_source_count integer;
    v_distinct_source_ids integer;
    v_distinct_owners integer;
    v_verified jsonb;
BEGIN
    IF p_min_distinct_owners NOT IN (1, 3) THEN
        RAISE EXCEPTION 'minimum distinct upstream owner count must be 1 for odds quotes or 3 for verified facts'
            USING ERRCODE = '22023';
    END IF;
    IF upper(coalesce(p_sport, '')) NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','AMERICAN_FOOTBALL','VOLLEYBALL','MLB') THEN
        RAISE EXCEPTION 'unsupported archive sport scope' USING ERRCODE = '22023';
    END IF;
    IF p_allowed_source_types IS NOT NULL AND cardinality(p_allowed_source_types) = 0 THEN
        RAISE EXCEPTION 'allowed source types cannot be empty' USING ERRCODE = '22023';
    END IF;
    IF p_cutoff_utc IS NULL OR jsonb_typeof(p_sources) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'source evidence list must be a JSON array with a cutoff' USING ERRCODE = '22023';
    END IF;
    IF jsonb_array_length(p_sources) < p_min_distinct_owners
       OR jsonb_array_length(p_sources) > 20 THEN
        RAISE EXCEPTION 'source evidence list length is invalid' USING ERRCODE = '22023';
    END IF;
    IF EXISTS (
        SELECT 1
        FROM jsonb_array_elements(p_sources) AS src(item)
        WHERE jsonb_typeof(src.item) <> 'object'
           OR coalesce(src.item->>'source_id','') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
           OR coalesce(src.item->>'url','') !~ '^https://[^/]+'
           OR coalesce(src.item->>'captured_at_utc','') !~ '(Z|[+-][0-9]{2}:[0-9]{2})$'
    ) THEN
        RAISE EXCEPTION 'each source needs a valid source_id, HTTPS URL and timezone-aware capture timestamp'
            USING ERRCODE = '22023';
    END IF;

    WITH supplied AS (
        SELECT
            (src.item->>'source_id')::uuid AS source_id,
            (src.item->>'captured_at_utc')::timestamptz AS captured_at,
            src.item->>'url' AS source_url,
            lower(regexp_replace(
                substring(src.item->>'url' from '^https://([^/:?#]+)'),
                '^www\\.', ''
            )) AS source_host
        FROM jsonb_array_elements(p_sources) AS src(item)
    ),
    valid AS (
        SELECT
            s.source_id,
            s.source_name,
            s.upstream_owner_id,
            own.owner_key,
            own.verification_basis,
            s.rights_notes,
            s.source_type,
            s.sport_scope,
            supplied.captured_at,
            supplied.source_url
        FROM supplied
        JOIN mfq.research_sources s
          ON s.source_id = supplied.source_id
         AND s.enabled IS TRUE
         AND s.rights_cleared IS TRUE
         AND (p_allowed_source_types IS NULL OR s.source_type = ANY(p_allowed_source_types))
        JOIN mfq.source_owner_registry own
          ON own.upstream_owner_id = s.upstream_owner_id
        WHERE supplied.captured_at <= p_cutoff_utc
          AND nullif(btrim(s.upstream_owner_id), '') IS NOT NULL
          AND nullif(btrim(own.owner_key), '') IS NOT NULL
          AND nullif(btrim(own.verification_basis), '') IS NOT NULL
          AND s.rights_reviewed_at_utc IS NOT NULL
          AND nullif(btrim(s.rights_notes), '') IS NOT NULL
          AND nullif(btrim(s.base_url), '') IS NOT NULL
          AND EXISTS (
                SELECT 1
                FROM unnest(s.sport_scope) AS scope(value)
                WHERE upper(scope.value) = upper(p_sport)
                   OR (upper(p_sport) = 'FOOTBALL' AND upper(scope.value) IN ('MAJOR_FOOTBALL','SOCCER'))
                   OR (upper(p_sport) = 'AMERICAN_FOOTBALL' AND upper(scope.value) IN ('NFL','NCAA_FOOTBALL','NFL_NCAA','AMERICAN_FOOTBALL_NFL_NCAA'))
                   OR (upper(p_sport) = 'TENNIS' AND upper(scope.value) IN ('ATP','WTA','ITF'))
                   OR (upper(p_sport) = 'MLB' AND upper(scope.value) = 'BASEBALL')
              )
          AND (
                supplied.source_host =
                  lower(regexp_replace(
                    substring(s.base_url from '^https?://([^/:?#]+)'),
                    '^www\\.', ''
                  ))
                OR supplied.source_host LIKE '%.' ||
                  lower(regexp_replace(
                    substring(s.base_url from '^https?://([^/:?#]+)'),
                    '^www\\.', ''
                  ))
                OR (
                    lower(regexp_replace(
                      substring(s.base_url from '^https?://([^/:?#]+)'),
                      '^www\\.', ''
                    )) = 'github.com'
                    AND supplied.source_host = 'raw.githubusercontent.com'
                )
              )
    )
    SELECT
        count(*)::integer,
        count(DISTINCT source_id)::integer,
        count(DISTINCT upstream_owner_id)::integer,
        coalesce(
            jsonb_agg(
                jsonb_build_object(
                    'source_id', source_id,
                    'name', source_name,
                    'upstream_owner_id', upstream_owner_id,
                    'owner_key', owner_key,
                    'captured_at_utc', captured_at,
                    'rights_verified', true,
                    'rights_notes', rights_notes,
                    'source_type', source_type,
                    'sport_scope', to_jsonb(sport_scope),
                    'url', source_url
                ) ORDER BY upstream_owner_id, source_name
            ),
            '[]'::jsonb
        )
    INTO v_source_count, v_distinct_source_ids, v_distinct_owners, v_verified
    FROM valid;

    IF v_source_count <> jsonb_array_length(p_sources)
       OR v_distinct_source_ids <> v_source_count
       OR v_distinct_owners < p_min_distinct_owners THEN
        RAISE EXCEPTION 'source evidence must be enabled, rights-cleared, owner-mapped and independently owned'
            USING ERRCODE = '22023';
    END IF;
    RETURN v_verified;
END;
$function$;

REVOKE ALL ON FUNCTION mfq.verify_archive_sources(jsonb, timestamptz, integer, text, text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION mfq.verify_archive_sources(jsonb, timestamptz, integer, text, text[]) TO service_role;
