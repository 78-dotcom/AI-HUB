-- Factor-level evidence validation: exactly one primary plus one independent
-- control source per each of the six scored facts, with factor-specific source types.

BEGIN;

DO $migration$
DECLARE
  v_definition text;
  v_case text := $case$        CASE p_payload->>'evidence_kind'
            WHEN 'statistics_form' THEN v_allowed_source_types := ARRAY['official_league','statistics','analytics'];
            WHEN 'lineups_injuries' THEN v_allowed_source_types := ARRAY['official_league','statistics','news'];
            WHEN 'tactics_opponent' THEN v_allowed_source_types := ARRAY['analytics','statistics','community'];
            WHEN 'motivation_psychology' THEN v_allowed_source_types := ARRAY['official_league','news','community'];
            WHEN 'fatigue_schedule' THEN v_allowed_source_types := ARRAY['official_league','statistics'];
            WHEN 'odds_movement' THEN v_allowed_source_types := ARRAY['odds'];
            ELSE RAISE EXCEPTION 'unsupported six-factor evidence kind' USING ERRCODE = '22023';
        END CASE;$case$;
  v_null_guard text := $guard$        IF v_source IS NULL THEN
            RAISE EXCEPTION 'bookmaker source must be a member of the verified 1+1 pair' USING ERRCODE = '22023';
        END IF;$guard$;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);

  -- Normalize partial earlier attempts before applying the intended change.
  v_definition := replace(
    v_definition,
    '    v_allowed_source_types text[];' || chr(10) || '    v_allowed_source_types text[];',
    '    v_allowed_source_types text[];'
  );
  v_definition := replace(v_definition, v_case || chr(10) || v_case, v_case);
  v_definition := replace(v_definition, v_null_guard || chr(10) || v_null_guard, v_null_guard);

  IF position('v_allowed_source_types text[]' in v_definition) = 0 THEN
    v_definition := replace(
      v_definition,
      '    v_sources jsonb;',
      '    v_sources jsonb;' || chr(10) || '    v_allowed_source_types text[];'
    );
  END IF;

  IF position('WHEN ''statistics_form'' THEN' in v_definition) = 0 THEN
    v_definition := replace(
      v_definition,
      '        IF v_sport NOT IN',
      v_case || chr(10) || '        IF v_sport NOT IN'
    );
  END IF;

  v_definition := replace(
    v_definition,
    'ARRAY[''official_league'',''statistics'',''analytics'',''news'',''community'']',
    'v_allowed_source_types'
  );

  IF position('v_allowed_source_types text[]' in v_definition) = 0
     OR position('WHEN ''statistics_form'' THEN' in v_definition) = 0
     OR position('WHEN ''odds_movement'' THEN v_allowed_source_types := ARRAY[''odds'']' in v_definition) = 0
     OR position('unsupported six-factor evidence kind' in v_definition) = 0
     OR position('v_allowed_source_types' in v_definition) = 0 THEN
    RAISE EXCEPTION 'Could not safely add factor-specific registered-source validation';
  END IF;

  IF length(v_definition) - length(replace(v_definition, 'v_allowed_source_types text[];', '')) > length('v_allowed_source_types text[];') THEN
    RAISE EXCEPTION 'Duplicate factor-source type declaration remains';
  END IF;
  IF length(v_definition) - length(replace(v_definition, 'WHEN ''statistics_form'' THEN', '')) > length('WHEN ''statistics_form'' THEN') THEN
    RAISE EXCEPTION 'Duplicate factor-source type CASE block remains';
  END IF;

  EXECUTE v_definition;
END
$migration$;

COMMIT;
