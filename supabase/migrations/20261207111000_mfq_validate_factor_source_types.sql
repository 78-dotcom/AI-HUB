-- Factor-level evidence validation: exactly one primary plus one independent
-- control source per each of the six scored facts, with factor-specific source types.

BEGIN;

DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);
  v_definition := replace(v_definition,
    'v_sources jsonb;',
    'v_sources jsonb;
    v_allowed_source_types text[];');
  v_definition := replace(v_definition,
    'v_sources := p_payload->''data_sources'';
        IF v_sport NOT IN',
    'v_sources := p_payload->''data_sources'';
        CASE p_payload->>''evidence_kind''
            WHEN ''statistics_form'' THEN v_allowed_source_types := ARRAY[''official_league'',''statistics'',''analytics''];
            WHEN ''lineups_injuries'' THEN v_allowed_source_types := ARRAY[''official_league'',''statistics'',''news''];
            WHEN ''tactics_opponent'' THEN v_allowed_source_types := ARRAY[''analytics'',''statistics'',''community''];
            WHEN ''motivation_psychology'' THEN v_allowed_source_types := ARRAY[''official_league'',''news'',''community''];
            WHEN ''fatigue_schedule'' THEN v_allowed_source_types := ARRAY[''official_league'',''statistics''];
            WHEN ''odds_movement'' THEN v_allowed_source_types := ARRAY[''odds''];
            ELSE RAISE EXCEPTION ''unsupported six-factor evidence kind'' USING ERRCODE = ''22023'';
        END CASE;
        IF v_sport NOT IN');
  v_definition := replace(v_definition,
    'ARRAY[''official_league'',''statistics'',''analytics'',''news'',''community'']',
    'v_allowed_source_types');
  IF position('v_allowed_source_types text[]' in v_definition) = 0
     OR position('WHEN ''odds_movement'' THEN v_allowed_source_types := ARRAY[''odds'']' in v_definition) = 0
     OR position('unsupported six-factor evidence kind' in v_definition) = 0
     OR position('v_sport, v_allowed_source_types' in v_definition) = 0 THEN
    RAISE EXCEPTION 'Could not safely add factor-specific registered-source validation';
  END IF;
  EXECUTE v_definition;
END
$migration$;

COMMIT;
