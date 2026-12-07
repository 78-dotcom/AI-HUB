-- Remove the obsolete three-source view name after all protected readers
-- have been switched to mfq.verified_entity_match_history_1plus1.
DO $migration$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_proc p
    WHERE p.prokind = 'f'
      AND pg_get_functiondef(p.oid) ILIKE '%verified_entity_match_history_3source%'
  ) THEN
    RAISE EXCEPTION 'A database function still references the deprecated three-source view';
  END IF;
  IF EXISTS (
    SELECT 1
    FROM pg_depend d
    JOIN pg_rewrite r ON r.oid = d.objid
    WHERE d.refobjid = 'mfq.verified_entity_match_history_3source'::regclass
      AND r.ev_class <> 'mfq.verified_entity_match_history_3source'::regclass
  ) THEN
    RAISE EXCEPTION 'A dependent database view still references the deprecated three-source view';
  END IF;
END
$migration$;

DROP VIEW IF EXISTS mfq.verified_entity_match_history_3source;
