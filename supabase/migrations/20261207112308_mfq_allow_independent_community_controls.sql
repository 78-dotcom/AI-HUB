-- A community database may be the independent control for factual/statistical
-- categories when it is registered, rights-cleared and independently owned.
-- Odds movement remains restricted to registered odds-source records.

BEGIN;

DO $migration$
DECLARE
  v_definition text;
BEGIN
  v_definition := pg_get_functiondef('public.mfq_archive_rpc(text,jsonb)'::regprocedure);
  v_definition := replace(v_definition,
    'ARRAY[''official_league'',''statistics'',''analytics'']',
    'ARRAY[''official_league'',''statistics'',''analytics'',''community'']');
  v_definition := replace(v_definition,
    'ARRAY[''official_league'',''statistics'',''news'']',
    'ARRAY[''official_league'',''statistics'',''news'',''community'']');
  v_definition := replace(v_definition,
    'ARRAY[''official_league'',''statistics'']',
    'ARRAY[''official_league'',''statistics'',''community'']');
  IF position('ARRAY[''official_league'',''statistics'',''analytics'',''community'']' in v_definition) = 0
     OR position('ARRAY[''official_league'',''statistics'',''news'',''community'']' in v_definition) = 0
     OR position('ARRAY[''odds'']' in v_definition) = 0 THEN
    RAISE EXCEPTION 'Factor-specific source type mapping was not updated safely';
  END IF;
  EXECUTE v_definition;
END
$migration$;

COMMIT;
