BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT extensions.plan(11);

SELECT extensions.has_function(
  'public', 'mfq_verified_field_lineage',
  ARRAY['text','text','uuid','timestamp with time zone','text[]'],
  'server-only field-lineage RPC exists'
);
SELECT extensions.ok(
  pg_get_function_result('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%lineage_id uuid%'
  AND pg_get_function_result('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%value_sha256 text%',
  'RPC returns the exact field-level provenance contract'
);
SELECT extensions.ok(
  (SELECT prosecdef = false FROM pg_proc WHERE oid = 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure),
  'RPC is SECURITY INVOKER'
);
SELECT extensions.ok(
  has_function_privilege('service_role', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'service_role can execute the field-lineage RPC'
);
SELECT extensions.ok(
  NOT has_function_privilege('anon', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'anon cannot execute the field-lineage RPC'
);
SELECT extensions.ok(
  NOT has_function_privilege('authenticated', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'authenticated cannot execute the field-lineage RPC'
);
SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%p_record_kind IS DISTINCT FROM ''event_fact''%',
  'participant-history reads are blocked until mixed-owner field lineage exists'
);
SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%e.created_at_utc <= p_as_of_utc%',
  'field evidence must have been inserted by the requested as-of cutoff'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%newer.primary_source_id = q.primary_source_id%',
  'read path enforces latest QC audit at the requested cutoff'
);
SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%newer.review_id > pr.review_id%',
  'read path enforces latest Primary rights review'
);
SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%opened.event_type = ''opened''%',
  'read path blocks unresolved quarantine windows'
);

SELECT * FROM extensions.finish();
ROLLBACK;
