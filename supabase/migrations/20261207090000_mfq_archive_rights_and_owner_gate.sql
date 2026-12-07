-- Explicit rights and provenance gate for archived predictions.
ALTER TABLE mfq.research_sources
  ADD COLUMN IF NOT EXISTS rights_cleared boolean NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS rights_reviewed_at_utc timestamptz,
  ADD COLUMN IF NOT EXISTS rights_notes text;

UPDATE mfq.research_sources
SET rights_cleared = true,
    rights_reviewed_at_utc = now(),
    rights_notes = 'CC0-1.0 public-domain data; retain source attribution in internal provenance.'
WHERE source_name = 'OpenFootball Public Domain Results and Fixtures';

UPDATE mfq.research_sources
SET rights_cleared = true,
    rights_reviewed_at_utc = now(),
    rights_notes = 'ODbL 1.0. Commercial use is permitted with attribution; share-alike obligations apply when distributing a derivative database. Do not redistribute raw API data without complying with the licence.'
WHERE source_name = 'OpenLigaDB Community Match Results';

UPDATE mfq.research_sources
SET rights_cleared = true,
    rights_reviewed_at_utc = now(),
    rights_notes = 'Retrosheet terms permit commercial use with required attribution, release/version pin and file hash; historical coverage only.'
WHERE source_name = 'Retrosheet MLB Historical Archive';

UPDATE mfq.research_sources
SET rights_cleared = true,
    rights_reviewed_at_utc = now(),
    rights_notes = 'CC0-1.0 compiled 2019 course dataset; single-source only and row-level upstream provenance is not documented.'
WHERE source_name = 'UW-Madison STAT 240 NCAA Division I Women''s Volleyball 2019 Results Dataset';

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
    v_distinct_owners integer;
    v_distinct_source_ids integer;
    v_verified_sources jsonb;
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
        IF v_sport NOT IN ('NHL','NBA','KHL','FOOTBALL','TENNIS','AMERICAN_FOOTBALL','VOLLEYBALL','MLB') THEN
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
        IF jsonb_typeof(v_sources) <> 'array' OR jsonb_array_length(v_sources) < 2
           OR jsonb_array_length(v_sources) > 20 THEN
            RAISE EXCEPTION 'at least two verified sources are required' USING ERRCODE = '22023';
        END IF;
        IF EXISTS (
            SELECT 1 FROM jsonb_array_elements(v_sources) AS src(item)
            WHERE jsonb_typeof(src.item) <> 'object'
               OR coalesce(src.item->>'source_id','') !~* '^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}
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
            v_model_name,v_model_version,v_verified_sources,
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
$function$

               OR coalesce(src.item->>'url','') !~ '^https://[^/]+'
               OR coalesce(src.item->>'captured_at_utc','') = ''
        ) THEN
            RAISE EXCEPTION 'each source needs a valid source_id, HTTPS URL and captured_at_utc' USING ERRCODE = '22023';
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
            FROM jsonb_array_elements(v_sources) AS src(item)
        ),
        valid AS (
            SELECT
                s.source_id,
                s.source_name,
                own.owner_key,
                own.verification_basis,
                s.rights_notes,
                supplied.captured_at,
                supplied.source_url
            FROM supplied
            JOIN mfq.research_sources s
              ON s.source_id = supplied.source_id
             AND s.enabled IS TRUE
             AND s.rights_cleared IS TRUE
            JOIN mfq.source_owner_registry own
              ON own.upstream_owner_id = s.upstream_owner_id
            WHERE supplied.captured_at <= v_prediction_time
              AND nullif(btrim(own.owner_key), '') IS NOT NULL
              AND nullif(btrim(own.verification_basis), '') IS NOT NULL
              AND nullif(btrim(s.base_url), '') IS NOT NULL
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
                  )
        )
        SELECT
            count(*)::integer,
            count(DISTINCT owner_key)::integer,
            count(DISTINCT source_id)::integer,
            coalesce(
                jsonb_agg(
                    jsonb_build_object(
                        'source_id', source_id,
                        'name', source_name,
                        'owner_key', owner_key,
                        'captured_at_utc', captured_at,
                        'rights_verified', true,
                        'rights_notes', coalesce(rights_notes, ''),
                        'url', source_url
                    ) ORDER BY owner_key, source_name
                ),
                '[]'::jsonb
            )
        INTO v_source_count, v_distinct_owners, v_distinct_source_ids, v_verified_sources
        FROM valid;

        IF v_source_count <> jsonb_array_length(v_sources)
           OR v_distinct_source_ids <> v_source_count
           OR v_distinct_owners < 2 THEN
            RAISE EXCEPTION 'sources must be enabled, rights-cleared, provenance-mapped and contain at least two distinct upstream owners' USING ERRCODE = '22023';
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
$function$

