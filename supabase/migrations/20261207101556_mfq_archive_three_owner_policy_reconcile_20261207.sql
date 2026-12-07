-- Reconcile production after applied legacy 1+1 migrations 20261207100047 and 20261207100459.
-- Rebuild the three-source views and archive/read RPCs. Odds quotes remain one-source only.
DROP VIEW IF EXISTS mfq.verified_score_history CASCADE;
DROP VIEW IF EXISTS mfq.verified_research_facts CASCADE;

-- Final forward enforcement after legacy two-source migrations. Current policy is 1 source for odds quotes and 3 independent owners for factual verification/settlement.

-- Tighten all three-source verified views: owner provenance and registered source-host matching are mandatory.

-- Verified entity match history across all eight sports.
-- A row is admitted only when three or more distinct, enabled upstream owners
-- independently report the same canonical event/entity and agree on the
-- essential historical fields. Raw history is never promoted by its label.

create or replace view mfq.verified_entity_match_history_3source as
select
  h.sport,
  min(h.competition) as competition,
  min(h.season) as season,
  min(h.match_date) as match_date,
  min(h.entity_type) as entity_type,
  min(h.entity_name) as entity_name,
  min(h.opponent_name) as opponent_name,
  min(h.venue_or_surface) as venue_or_surface,
  min(h.result) as result,
  min(h.score) as score,
  h.canonical_event_key,
  h.canonical_entity_key,
  count(distinct s.upstream_owner_id)::integer as independent_owner_count,
  array_agg(distinct own.owner_key order by own.owner_key) as corroborating_owner_keys,
  array_agg(distinct s.upstream_owner_id::text order by s.upstream_owner_id::text) as corroborating_upstream_owner_ids,
  array_agg(distinct s.source_name order by s.source_name) as corroborating_sources,
  array_agg(distinct h.source_url order by h.source_url) as source_urls,
  max(h.collected_at_utc) as latest_collected_at_utc,
  false as prediction_eligible
from mfq.entity_match_history h
join mfq.research_sources s
  on s.source_id = h.source_id
 and s.enabled is true
 and s.rights_cleared is true
 and s.rights_reviewed_at_utc is not null
 and nullif(btrim(s.rights_notes), '') is not null
 and s.upstream_owner_id is not null
join mfq.source_owner_registry own
  on own.upstream_owner_id = s.upstream_owner_id
where nullif(btrim(own.owner_key), '') is not null
  and nullif(btrim(own.verification_basis), '') is not null
  and nullif(btrim(s.base_url), '') is not null
  and h.source_url ~ '^https://[^/:?#]+'
  and (
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    or lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) like '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    or (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      and lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  and nullif(btrim(h.canonical_event_key), '') is not null
  and nullif(btrim(h.canonical_entity_key), '') is not null
  and h.match_date is not null
  and nullif(btrim(h.entity_name), '') is not null
  and nullif(btrim(h.opponent_name), '') is not null
  and nullif(btrim(h.result), '') is not null
  and nullif(btrim(h.score), '') is not null
group by h.sport, h.canonical_event_key, h.canonical_entity_key
having count(distinct s.upstream_owner_id) >= 3
   and count(distinct h.season) <= 1
   and count(distinct h.match_date) = 1
   and count(distinct h.competition) = 1
   and count(distinct h.entity_type) = 1
   and count(distinct h.entity_name) = 1
   and count(distinct h.opponent_name) = 1
   and count(distinct h.result) = 1
   and count(distinct h.score) = 1
   and count(distinct h.venue_or_surface) <= 1;

comment on view mfq.verified_entity_match_history is
'Legacy two-source corroboration only. Not eligible under the current three-independent-source policy; use mfq.verified_entity_match_history_3source for verified history.';

comment on view mfq.verified_entity_match_history_3source is
'Historical entity results verified by at least three independent enabled upstream owners with exact agreement on canonical identity, date, competition, entity/opponent, result and score. Not prediction-eligible until the feature pipeline validates its point-in-time window.';


CREATE OR REPLACE FUNCTION mfq.normalize_football_team(p_name text)
RETURNS text
LANGUAGE sql
IMMUTABLE
PARALLEL SAFE
SET search_path TO ''
AS $function$
  with normalized as (
    select btrim(regexp_replace(
      lower(translate(coalesce(p_name, ''), 'ÄÖÜäöüß', 'aouaous')),
      '[^a-z0-9]+', ' ', 'g'
    )) as value
  )
  select case value
    when '1 fc heidenheim 1846' then 'heidenheim'
    when 'heidenheim' then 'heidenheim'
    when 'vfl wolfsburg' then 'wolfsburg'
    when 'wolfsburg' then 'wolfsburg'
    when '1 fc union berlin' then 'union berlin'
    when 'fc union berlin' then 'union berlin'
    when 'union berlin' then 'union berlin'
    when 'fc st pauli 1910' then 'st pauli'
    when 'fc st pauli' then 'st pauli'
    when 'st pauli' then 'st pauli'
    when 'sc freiburg' then 'freiburg'
    when 'freiburg' then 'freiburg'
    when '1 fsv mainz 05' then 'mainz'
    when 'mainz 05' then 'mainz'
    when 'mainz' then 'mainz'
    when 'sv werder bremen' then 'werder bremen'
    when 'werder bremen' then 'werder bremen'
    when '1 fc koln' then 'koln'
    when 'fc koln' then 'koln'
    when 'koln' then 'koln'
    when 'bayer 04 leverkusen' then 'bayer leverkusen'
    when 'bayer leverkusen' then 'bayer leverkusen'
    when 'borussia m gladbach' then 'borussia monchengladbach'
    when 'borussia monchengladbach' then 'borussia monchengladbach'
    when 'fc bayern munchen' then 'bayern munchen'
    when 'bayern munchen' then 'bayern munchen'
    when 'bayern munich' then 'bayern munchen'
    when 'fc augsburg' then 'augsburg'
    when 'augsburg' then 'augsburg'
    when 'tsg 1899 hoffenheim' then 'tsg hoffenheim'
    when 'tsg hoffenheim' then 'tsg hoffenheim'
    when 'dortmund' then 'borussia dortmund'
    when 'borussia dortmund' then 'borussia dortmund'
    when 'frankfurt' then 'eintracht frankfurt'
    when 'eintracht frankfurt' then 'eintracht frankfurt'
    when 'hamburg' then 'hamburger sv'
    when 'hsv' then 'hamburger sv'
    when 'hamburger sv' then 'hamburger sv'
    when 'leipzig' then 'rb leipzig'
    when 'rb leipzig' then 'rb leipzig'
    when 'stuttgart' then 'vfb stuttgart'
    when 'vfb stuttgart' then 'vfb stuttgart'
    else value
  end
  from normalized;
$function$;

-- Rebuild verified facts under the current three-independent-owner and
-- rights-cleared policy. Two-source rows remain unverified and are excluded.
CREATE OR REPLACE VIEW mfq.verified_research_facts AS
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
  array_agg(DISTINCT s.upstream_owner_id::text ORDER BY s.upstream_owner_id::text)
    AS corroborating_upstream_owner_ids
FROM mfq.research_observations o
JOIN mfq.research_sources s ON s.source_id = o.source_id
JOIN mfq.source_owner_registry own ON own.upstream_owner_id = s.upstream_owner_id
WHERE s.enabled IS TRUE
  AND s.rights_cleared IS TRUE
  AND s.rights_reviewed_at_utc IS NOT NULL
  AND NULLIF(btrim(s.rights_notes), '') IS NOT NULL
  AND s.upstream_owner_id IS NOT NULL
  AND NULLIF(btrim(own.owner_key), '') IS NOT NULL
  AND NULLIF(btrim(own.verification_basis), '') IS NOT NULL
  AND NULLIF(btrim(s.base_url), '') IS NOT NULL
  AND o.source_url ~ '^https://[^/:?#]+'
  AND (
    lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(o.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  AND NULLIF(btrim(o.canonical_event_key), '') IS NOT NULL
  AND NULLIF(btrim(o.canonical_fact_key), '') IS NOT NULL
GROUP BY o.canonical_event_key, o.canonical_fact_key
HAVING count(DISTINCT s.upstream_owner_id) >= 3
   AND count(DISTINCT o.fact_value) = 1
   AND count(DISTINCT o.sport) = 1
   AND count(DISTINCT o.competition) = 1
   AND count(DISTINCT o.event_name) = 1
   AND count(DISTINCT o.subject) = 1
   AND count(DISTINCT o.fact_type) = 1;

-- The score view is a projection of facts confirmed by three independent
-- rights-cleared upstream owners. The OpenFootball entity row must itself be
-- one of those owners and its team-oriented score must match the fact value.
CREATE OR REPLACE VIEW mfq.verified_score_history AS
SELECT
  h.sport,
  h.competition,
  h.season,
  h.match_id,
  h.match_date,
  h.entity_type,
  h.entity_name,
  h.opponent_name,
  upper(h.result) AS result,
  h.score,
  jsonb_build_object(
    'data_scope', 'verified_final_score_only',
    'xg_available', false,
    'shots_available', false,
    'player_metrics_available', false
  ) AS stats,
  jsonb_build_object(
    'home_away',
    CASE
      WHEN lower(coalesce(h.venue_or_surface, '')) IN ('home', 'away')
        THEN lower(h.venue_or_surface)
      ELSE NULL
    END,
    'lineups_verified', false
  ) AS lineup_context,
  f.independent_owner_count,
  f.corroborating_sources,
  f.latest_observed_at_utc AS latest_collected_at_utc,
  h.canonical_event_key,
  h.canonical_entity_key,
  f.corroborating_upstream_owner_ids
FROM mfq.entity_match_history h
JOIN mfq.research_sources source
  ON source.source_id = h.source_id
 AND source.source_name = 'OpenFootball Public Domain Results and Fixtures'
 AND source.enabled IS TRUE
 AND source.rights_cleared IS TRUE
 AND source.rights_reviewed_at_utc IS NOT NULL
 AND NULLIF(btrim(source.rights_notes), '') IS NOT NULL
 AND NULLIF(btrim(source.base_url), '') IS NOT NULL
JOIN mfq.source_owner_registry source_owner
  ON source_owner.upstream_owner_id = source.upstream_owner_id
 AND NULLIF(btrim(source_owner.owner_key), '') IS NOT NULL
 AND NULLIF(btrim(source_owner.verification_basis), '') IS NOT NULL
JOIN mfq.verified_research_facts f
  ON f.canonical_event_key = h.canonical_event_key
 AND f.sport = 'FOOTBALL'
 AND f.competition = h.competition
 AND f.fact_type = 'final_score_after_90'
 AND f.independent_owner_count >= 3
WHERE h.sport = 'FOOTBALL'
  AND h.entity_type = 'team'
  AND h.canonical_event_key IS NOT NULL
  AND h.canonical_entity_key IS NOT NULL
  AND source.upstream_owner_id::text = ANY(f.corroborating_upstream_owner_ids)
  AND h.source_url ~ '^https://[^/:?#]+'
  AND (
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) LIKE '%.' ||
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    OR (
      lower(regexp_replace(substring(source.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      AND lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  AND h.score ~ '^[0-9]+-[0-9]+$'
  AND (
    h.score = (f.fact_value ->> 'home_score') || '-' || (f.fact_value ->> 'away_score')
    OR h.score = (f.fact_value ->> 'away_score') || '-' || (f.fact_value ->> 'home_score')
  )
  AND upper(h.result) = CASE
    WHEN split_part(h.score, '-', 1)::integer > split_part(h.score, '-', 2)::integer THEN 'W'
    WHEN split_part(h.score, '-', 1)::integer = split_part(h.score, '-', 2)::integer THEN 'D'
    ELSE 'L'
  END;

COMMENT ON VIEW mfq.verified_research_facts IS
'Facts requiring three independent rights-cleared upstream owners with exact field agreement.';

COMMENT ON VIEW mfq.verified_score_history IS
'Football score history requiring three independent rights-cleared upstream owners; entity source must be part of the corroborating owner set and its score must match. Not prediction-eligible until the feature pipeline validates its point-in-time window.';

ALTER VIEW mfq.verified_research_facts SET (security_invoker = true);
ALTER VIEW mfq.verified_score_history SET (security_invoker = true);

GRANT SELECT ON mfq.verified_research_facts TO anon;
GRANT SELECT ON mfq.verified_score_history TO anon;
GRANT EXECUTE ON FUNCTION mfq.normalize_football_team(text) TO anon;


ALTER VIEW mfq.verified_entity_match_history_3source SET (security_invoker = true);

GRANT SELECT ON TABLE mfq.verified_entity_match_history_3source TO anon, service_role;

COMMENT ON VIEW mfq.verified_entity_match_history_3source IS 'Three independent upstream owners, rights reviewed and cleared, owner verification documented, source URLs restricted to registered provider domains, exact event/entity agreement.';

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

    IF p_min_distinct_owners = 1 AND jsonb_array_length(p_sources) <> 1 THEN
        RAISE EXCEPTION 'odds snapshots require exactly one quote source'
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
                '^www\.', ''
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
          AND s.upstream_owner_id IS NOT NULL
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
                    '^www\.', ''
                  ))
                OR supplied.source_host LIKE '%.' ||
                  lower(regexp_replace(
                    substring(s.base_url from '^https?://([^/:?#]+)'),
                    '^www\.', ''
                  ))
                OR (
                    lower(regexp_replace(
                      substring(s.base_url from '^https?://([^/:?#]+)'),
                      '^www\.', ''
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


-- Source validation alone never makes a candidate prediction-eligible.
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
    v_verified_sources jsonb;
    v_source jsonb;
    v_source_id uuid;
    v_source_owner_key text;
    v_source_count integer;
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
    ELSIF p_action = 'validate_sources' THEN
        v_sport := upper(nullif(btrim(p_payload->>'sport'), ''));
        v_prediction_time := (p_payload->>'cutoff_utc')::timestamptz;
        v_sources := p_payload->'data_sources';
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','AMERICAN_FOOTBALL','VOLLEYBALL','MLB') THEN
            RAISE EXCEPTION 'unsupported sport for source validation' USING ERRCODE = '22023';
        END IF;
        IF v_prediction_time IS NULL OR v_prediction_time > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'source validation cutoff must be a valid non-future timestamp' USING ERRCODE = '22023';
        END IF;
        v_verified_sources := mfq.verify_archive_sources(
            v_sources,
            v_prediction_time,
            3,
            v_sport,
            ARRAY['official_league','statistics','analytics','news','community']
        );
        SELECT count(DISTINCT source->>'upstream_owner_id')::integer
          INTO v_source_count
          FROM jsonb_array_elements(v_verified_sources) AS item(source);
        RETURN jsonb_build_object(
            'ok', true,
            'action', 'validate_sources',
            'sport', v_sport,
            'cutoff_utc', v_prediction_time,
            'distinct_owner_count', v_source_count,
            'verified_sources', v_verified_sources,
            'evidence_validation_passed', true,
            'prediction_eligible', false
        );
    ELSIF p_action = 'prediction' THEN
        -- Fail closed until model calibration has been independently audited,
        -- approved and represented in a database-enforced provenance record.
        RAISE EXCEPTION 'prediction archival is disabled until calibration is independently audited and approved'
            USING ERRCODE = '55000';
    ELSIF p_action = 'odds' THEN
        v_prediction_id := (p_payload->>'prediction_id')::uuid;
        v_captured := (p_payload->>'captured_at_utc')::timestamptz;
        v_odds := p_payload->'odds';
        v_source_id := (p_payload->>'source_id')::uuid;
        v_sources := jsonb_build_array(jsonb_build_object(
            'source_id', v_source_id,
            'captured_at_utc', p_payload->>'captured_at_utc',
            'url', p_payload->>'source_url'
        ));
        IF v_prediction_id IS NULL OR nullif(btrim(p_payload->>'bookmaker'),'') IS NULL
           OR v_source_id IS NULL OR nullif(btrim(p_payload->>'source_url'),'') IS NULL THEN
            RAISE EXCEPTION 'required odds snapshot fields are missing' USING ERRCODE = '22023';
        END IF;
        IF (p_payload->>'idempotency_key') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' THEN
            RAISE EXCEPTION 'valid idempotency_key UUID is required' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,prediction_time_utc,probabilities,sport INTO v_kickoff,v_prediction_time,v_probabilities,v_sport
          FROM mfq.predictions WHERE prediction_id=v_prediction_id;
        IF NOT FOUND THEN RAISE EXCEPTION 'prediction_id does not exist' USING ERRCODE = '22023'; END IF;
        IF v_captured IS NULL OR v_captured > v_prediction_time OR v_captured >= v_kickoff
           OR clock_timestamp() >= v_kickoff OR v_captured > clock_timestamp() + interval '30 seconds' THEN
            RAISE EXCEPTION 'odds snapshot must be captured no later than prediction time and before kickoff' USING ERRCODE = '22023';
        END IF;
        v_verified_sources := mfq.verify_archive_sources(v_sources, v_prediction_time, 1, v_sport, ARRAY['odds']);
        v_source := v_verified_sources->0;
        v_source_owner_key := v_source->>'owner_key';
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
            prediction_id,bookmaker,captured_at_utc,odds,source_name,source_url,
            source_id,source_owner_key,idempotency_key
        ) VALUES (
            v_prediction_id,left(p_payload->>'bookmaker',120),v_captured,v_odds,
            left(v_source->>'name',120),left(v_source->>'url',1000),
            v_source_id,v_source_owner_key,(p_payload->>'idempotency_key')::uuid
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
        v_sources := p_payload->'data_sources';
        IF v_prediction_id IS NULL OR v_actual IS NULL
           OR nullif(btrim(p_payload->>'settlement_rule'),'') IS NULL THEN
            RAISE EXCEPTION 'required settlement fields are missing' USING ERRCODE = '22023';
        END IF;
        SELECT kickoff_utc,probabilities,sport INTO v_kickoff,v_probabilities,v_sport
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
        v_verified_sources := mfq.verify_archive_sources(v_sources, v_settled, 3, v_sport, ARRAY['official_league','statistics','community']);
        v_source := v_verified_sources->0;
        INSERT INTO mfq.settlements (
            prediction_id,actual,settlement_rule,settled_at_utc,source_name,source_url,data_sources,notes
        ) VALUES (
            v_prediction_id,v_actual,left(p_payload->>'settlement_rule',500),v_settled,
            left(v_source->>'name',120),left(v_source->>'url',1000),v_verified_sources,
            coalesce(left(p_payload->>'notes',4000),'')
        ) ON CONFLICT (prediction_id) DO NOTHING;
        GET DIAGNOSTICS v_bad = ROW_COUNT;
        RETURN jsonb_build_object('ok',true,'duplicate',v_bad=0,'prediction_id',v_prediction_id);
    ELSE
        RAISE EXCEPTION 'unsupported archive action' USING ERRCODE = '22023';
    END IF;
END;
$function$
;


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


REVOKE ALL ON TABLE mfq.verified_entity_match_history FROM PUBLIC, anon, authenticated;

GRANT SELECT ON TABLE mfq.verified_entity_match_history TO service_role;

ALTER VIEW mfq.verified_entity_match_history_3source SET (security_invoker = true);

GRANT SELECT ON TABLE mfq.verified_entity_match_history_3source TO anon, service_role;

GRANT USAGE ON SCHEMA mfq TO anon, service_role;

REVOKE ALL ON FUNCTION mfq.verify_archive_sources(jsonb, timestamptz, integer, text, text[]) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION mfq.verify_archive_sources(jsonb, timestamptz, integer, text, text[]) TO service_role;

REVOKE ALL ON FUNCTION public.mfq_archive_rpc(text, jsonb) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.mfq_archive_rpc(text, jsonb) TO service_role;

REVOKE ALL ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) FROM PUBLIC, authenticated;

GRANT EXECUTE ON FUNCTION public.mfq_read_research_bundle(text, timestamptz, integer, integer, text[], text[]) TO anon, service_role;

CREATE INDEX IF NOT EXISTS idx_mfq_odds_snapshots_source_id ON mfq.odds_snapshots (source_id);

COMMENT ON VIEW mfq.verified_research_facts IS 'Three independent upstream owners, rights reviewed and cleared, owner provenance and registered source-host validation required.';

COMMENT ON VIEW mfq.verified_score_history IS 'Three-source verified football final-score history only; never prediction-eligible by itself.';