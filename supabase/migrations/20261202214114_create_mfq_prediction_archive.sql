-- MFQ prospective prediction, odds and settlement archive.
BEGIN;

CREATE SCHEMA IF NOT EXISTS mfq;

CREATE TABLE IF NOT EXISTS mfq.predictions (
    prediction_id uuid PRIMARY KEY,
    event_id text NOT NULL,
    sport text NOT NULL CHECK (sport = upper(sport)),
    market text NOT NULL,
    kickoff_utc timestamptz NOT NULL,
    prediction_time_utc timestamptz NOT NULL,
    probabilities jsonb NOT NULL CHECK (jsonb_typeof(probabilities) = 'object'),
    model_name text NOT NULL,
    model_version text NOT NULL,
    data_sources jsonb NOT NULL CHECK (
        jsonb_typeof(data_sources) = 'array' AND jsonb_array_length(data_sources) > 0
    ),
    feature_snapshot_sha256 text,
    notes text NOT NULL DEFAULT '',
    created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT prediction_time_before_kickoff CHECK (prediction_time_utc < kickoff_utc),
    CONSTRAINT unique_event_market_model UNIQUE (event_id, market, model_name, model_version)
);
CREATE INDEX IF NOT EXISTS idx_mfq_predictions_event_market_time
    ON mfq.predictions (event_id, market, prediction_time_utc);

CREATE TABLE IF NOT EXISTS mfq.odds_snapshots (
    odds_snapshot_id uuid PRIMARY KEY,
    prediction_id uuid NOT NULL REFERENCES mfq.predictions(prediction_id),
    bookmaker text NOT NULL,
    captured_at_utc timestamptz NOT NULL,
    odds jsonb NOT NULL CHECK (jsonb_typeof(odds) = 'object'),
    source_name text NOT NULL,
    source_url text NOT NULL DEFAULT '',
    created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS idx_mfq_odds_prediction_time
    ON mfq.odds_snapshots (prediction_id, captured_at_utc);

CREATE TABLE IF NOT EXISTS mfq.settlements (
    prediction_id uuid PRIMARY KEY REFERENCES mfq.predictions(prediction_id),
    actual text NOT NULL,
    settlement_rule text NOT NULL,
    settled_at_utc timestamptz NOT NULL,
    created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
    source_name text NOT NULL,
    source_url text NOT NULL DEFAULT '',
    notes text NOT NULL DEFAULT ''
);

ALTER TABLE mfq.predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.odds_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.settlements ENABLE ROW LEVEL SECURITY;

CREATE OR REPLACE FUNCTION mfq.reject_mutation()
RETURNS trigger LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
    RAISE EXCEPTION 'Archive is append-only: UPDATE and DELETE are prohibited';
END;
$$;

CREATE OR REPLACE FUNCTION mfq.validate_prediction_insert()
RETURNS trigger LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
    p_sum numeric := 0;
    p_count integer := 0;
    item record;
    src jsonb;
    src_time timestamptz;
BEGIN
    NEW.created_at_utc := clock_timestamp();
    IF NEW.created_at_utc >= NEW.kickoff_utc THEN
        RAISE EXCEPTION 'Backfilled predictions are prohibited: write must occur before kickoff';
    END IF;
    IF NEW.prediction_time_utc > clock_timestamp() + interval '30 seconds' THEN
        RAISE EXCEPTION 'Prediction timestamp cannot be in the future';
    END IF;
    FOR item IN SELECT key, value FROM jsonb_each(NEW.probabilities) LOOP
        IF item.key = '' OR jsonb_typeof(item.value) <> 'number' THEN
            RAISE EXCEPTION 'Probability outcomes must have non-empty keys and numeric values';
        END IF;
        IF (item.value #>> '{}')::numeric < 0 OR (item.value #>> '{}')::numeric > 1 THEN
            RAISE EXCEPTION 'Probabilities must be in [0,1]';
        END IF;
        p_sum := p_sum + (item.value #>> '{}')::numeric;
        p_count := p_count + 1;
    END LOOP;
    IF p_count < 2 OR abs(p_sum - 1) > 0.000001 THEN
        RAISE EXCEPTION 'At least two probabilities must sum to 1 within 1e-6';
    END IF;
    FOR src IN SELECT value FROM jsonb_array_elements(NEW.data_sources) LOOP
        IF jsonb_typeof(src) <> 'object'
           OR coalesce(src->>'name','') = ''
           OR coalesce(src->>'captured_at_utc','') = ''
           OR coalesce(src->'rights_verified', 'null'::jsonb) <> 'true'::jsonb THEN
            RAISE EXCEPTION 'Each source requires name, captured_at_utc and rights_verified=true';
        END IF;
        BEGIN
            src_time := (src->>'captured_at_utc')::timestamptz;
        EXCEPTION WHEN OTHERS THEN
            RAISE EXCEPTION 'Invalid source captured_at_utc';
        END;
        IF src_time > NEW.prediction_time_utc THEN
            RAISE EXCEPTION 'Source snapshot cannot be captured after prediction time';
        END IF;
    END LOOP;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION mfq.validate_odds_insert()
RETURNS trigger LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
    pred mfq.predictions%rowtype;
    item record;
    outcome_count integer := 0;
BEGIN
    NEW.created_at_utc := clock_timestamp();
    SELECT * INTO pred FROM mfq.predictions WHERE prediction_id = NEW.prediction_id;
    IF NOT FOUND THEN RAISE EXCEPTION 'Unknown prediction_id'; END IF;
    IF NEW.created_at_utc >= pred.kickoff_utc OR NEW.captured_at_utc >= pred.kickoff_utc THEN
        RAISE EXCEPTION 'Backfilled or post-kickoff odds are prohibited';
    END IF;
    IF NEW.captured_at_utc > clock_timestamp() + interval '30 seconds' THEN
        RAISE EXCEPTION 'Odds capture timestamp cannot be in the future';
    END IF;
    FOR item IN SELECT key, value FROM jsonb_each(NEW.odds) LOOP
        IF item.value #>> '{}' IS NULL OR jsonb_typeof(item.value) <> 'number'
           OR (item.value #>> '{}')::numeric <= 1 THEN
            RAISE EXCEPTION 'Decimal odds must be numeric and greater than 1';
        END IF;
        IF NOT (pred.probabilities ? item.key) THEN
            RAISE EXCEPTION 'Odds outcomes must match prediction outcomes';
        END IF;
        outcome_count := outcome_count + 1;
    END LOOP;
    IF outcome_count < 2 OR outcome_count <> (SELECT count(*) FROM jsonb_object_keys(pred.probabilities)) THEN
        RAISE EXCEPTION 'Odds must contain the complete prediction outcome set';
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION mfq.validate_settlement_insert()
RETURNS trigger LANGUAGE plpgsql
SET search_path = ''
AS $$
DECLARE
    pred mfq.predictions%rowtype;
BEGIN
    NEW.created_at_utc := clock_timestamp();
    SELECT * INTO pred FROM mfq.predictions WHERE prediction_id = NEW.prediction_id;
    IF NOT FOUND THEN RAISE EXCEPTION 'Unknown prediction_id'; END IF;
    IF NEW.settled_at_utc < pred.kickoff_utc
       OR NEW.settled_at_utc > NEW.created_at_utc + interval '30 seconds' THEN
        RAISE EXCEPTION 'Settlement timestamp must be after kickoff and cannot be backdated from write time';
    END IF;
    IF NOT (pred.probabilities ? NEW.actual) THEN
        RAISE EXCEPTION 'Settlement outcome is not present in the prediction';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER predictions_validate_insert
    BEFORE INSERT ON mfq.predictions
    FOR EACH ROW EXECUTE FUNCTION mfq.validate_prediction_insert();
CREATE TRIGGER odds_validate_insert
    BEFORE INSERT ON mfq.odds_snapshots
    FOR EACH ROW EXECUTE FUNCTION mfq.validate_odds_insert();
CREATE TRIGGER odds_append_only
    BEFORE UPDATE OR DELETE ON mfq.odds_snapshots
    FOR EACH ROW EXECUTE FUNCTION mfq.reject_mutation();
CREATE TRIGGER settlements_validate_insert
    BEFORE INSERT ON mfq.settlements
    FOR EACH ROW EXECUTE FUNCTION mfq.validate_settlement_insert();

COMMIT;
