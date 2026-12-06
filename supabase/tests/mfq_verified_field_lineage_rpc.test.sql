BEGIN;
SELECT plan(10);

SELECT has_function(
  'public', 'mfq_verified_field_lineage',
  ARRAY['text','text','uuid','timestamp with time zone','text[]'],
  'server-only field-lineage RPC exists'
);
SELECT function_returns(
  'public', 'mfq_verified_field_lineage',
  ARRAY['text','text','uuid','timestamp with time zone','text[]'],
  'TABLE(lineage_id uuid, record_kind text, record_id uuid, field_path text, field_group text, primary_assignment_id uuid, control_assignment_id uuid, primary_source_id uuid, primary_upstream_owner_id uuid, primary_rights_approved boolean, control_source_id uuid, control_upstream_owner_id uuid, control_rights_approved boolean, qc_audit_id uuid, qc_status text, qc_checked_at_utc timestamp with time zone, qc_expires_at_utc timestamp with time zone, qc_policy_version text, qc_threshold_policy jsonb, qc_sample_size integer, qc_match_count integer, qc_discrepancy_count integer, qc_unresolved_material_discrepancies integer, observed_at_utc timestamp with time zone, ingested_at_utc timestamp with time zone, as_of_utc timestamp with time zone, field_value jsonb, value_sha256 text, canonicalization_version text)',
  'RPC returns the exact field-level provenance contract'
);
SELECT ok(
  (SELECT prosecdef = false FROM pg_proc WHERE oid = 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure),
  'RPC is SECURITY INVOKER'
);
SELECT ok(
  has_function_privilege('service_role', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'service_role can execute the field-lineage RPC'
);
SELECT ok(
  NOT has_function_privilege('anon', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'anon cannot execute the field-lineage RPC'
);
SELECT ok(
  NOT has_function_privilege('authenticated', 'public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])', 'EXECUTE'),
  'authenticated cannot execute the field-lineage RPC'
);
SELECT ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%p_record_kind IS DISTINCT FROM ''event_fact''%',
  'participant-history reads are blocked until mixed-owner field lineage exists'
);
SELECT ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%newer.primary_source_id = q.primary_source_id%',
  'read path enforces latest QC audit at the requested cutoff'
);
SELECT ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%newer.review_id > pr.review_id%',
  'read path enforces latest Primary rights review'
);
SELECT ok(
  pg_get_functiondef('public.mfq_verified_field_lineage(text,text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%opened.event_type = ''opened''%',
  'read path blocks unresolved quarantine windows'
);

SELECT * FROM finish();
ROLLBACK;
