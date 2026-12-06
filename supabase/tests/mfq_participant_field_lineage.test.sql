BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT extensions.plan(27);

SELECT extensions.ok(
  EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.source_rights_reviews'::regclass
    AND tgname='trg_mfq_stamp_source_rights_review_creation' AND NOT tgisinternal),
  'rights review creation time is database-stamped for point-in-time decisions'
);

SELECT extensions.ok(
  EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.source_qc_quarantine_events'::regclass
    AND tgname='trg_mfq_stamp_source_qc_quarantine_creation' AND NOT tgisinternal),
  'QC quarantine event creation time is database-stamped against backdating'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname='mfq' AND c.relname='participant_history_ingest_batches'
      AND c.relkind='r' AND c.relrowsecurity
  ),
  'participant ingestion manifests exist with RLS enabled'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname='mfq' AND c.relname='participant_history_field_evidence'
      AND c.relkind='r' AND c.relrowsecurity
  ),
  'participant per-field evidence exists with RLS enabled'
);

SELECT extensions.is(
  has_table_privilege('anon','mfq.participant_history_ingest_batches','SELECT')
  OR has_table_privilege('anon','mfq.participant_history_ingest_batches','INSERT')
  OR has_table_privilege('authenticated','mfq.participant_history_ingest_batches','SELECT')
  OR has_table_privilege('authenticated','mfq.participant_history_ingest_batches','INSERT'),
  false,
  'client roles cannot read or write participant batch manifests'
);

SELECT extensions.is(
  has_table_privilege('anon','mfq.participant_history_field_evidence','SELECT')
  OR has_table_privilege('anon','mfq.participant_history_field_evidence','INSERT')
  OR has_table_privilege('authenticated','mfq.participant_history_field_evidence','SELECT')
  OR has_table_privilege('authenticated','mfq.participant_history_field_evidence','INSERT'),
  false,
  'client roles cannot read or write participant field evidence'
);

SELECT extensions.ok(
  has_table_privilege('service_role','mfq.participant_history_ingest_batches','SELECT')
  AND has_table_privilege('service_role','mfq.participant_history_ingest_batches','INSERT')
  AND has_table_privilege('service_role','mfq.participant_history_field_evidence','SELECT')
  AND has_table_privilege('service_role','mfq.participant_history_field_evidence','INSERT'),
  'service_role has only the required server-side read and insert access'
);

SELECT extensions.is(
  has_table_privilege('service_role','mfq.participant_history_ingest_batches','UPDATE')
  OR has_table_privilege('service_role','mfq.participant_history_ingest_batches','DELETE')
  OR has_table_privilege('service_role','mfq.participant_history_ingest_batches','TRUNCATE')
  OR has_table_privilege('service_role','mfq.participant_history_field_evidence','UPDATE')
  OR has_table_privilege('service_role','mfq.participant_history_field_evidence','DELETE')
  OR has_table_privilege('service_role','mfq.participant_history_field_evidence','TRUNCATE'),
  false,
  'service_role cannot mutate or truncate participant manifests or evidence'
);

SELECT extensions.ok(
  EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.participant_history_ingest_batches'::regclass
    AND tgname='trg_mfq_validate_participant_history_ingest_batch' AND NOT tgisinternal)
  AND EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.participant_history_ingest_batches'::regclass
    AND tgname='trg_mfq_participant_history_batches_append_only' AND NOT tgisinternal),
  'participant batches have provenance validation and append-only triggers'
);

SELECT extensions.ok(
  EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.participant_history_field_evidence'::regclass
    AND tgname='trg_mfq_validate_participant_history_field_evidence' AND NOT tgisinternal)
  AND EXISTS (SELECT 1 FROM pg_trigger WHERE tgrelid='mfq.participant_history_field_evidence'::regclass
    AND tgname='trg_mfq_participant_history_field_evidence_append_only' AND NOT tgisinternal),
  'participant field evidence has pair validation and append-only triggers'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%new.primary_field_value is distinct from new.control_field_value%'
  AND pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%new.control_field_value := null%',
  'Primary and Control values are compared and raw Control value is discarded before storage'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%newer.primary_source_id = v_audit.primary_source_id%'
  AND pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%newer.checked_at_utc <= new.as_of_utc%',
  'participant evidence requires the latest QC audit at the requested cutoff'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_ingest_batch()'::regprocedure)
    ILIKE '%new.retrieved_at_utc := clock_timestamp()%'
  AND pg_get_functiondef('mfq.validate_participant_history_ingest_batch()'::regprocedure)
    ILIKE '%new.created_at_utc := new.retrieved_at_utc%',
  'batch retrieval and creation times are database-assigned'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%encode(sha256(convert_to(new.primary_field_value::text%'
  AND pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%encode(sha256(convert_to(new.control_field_value::text%',
  'both Primary and transient Control values are hashed by PostgreSQL'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%v_primary_assignment.upstream_owner_id = v_control_assignment.upstream_owner_id%',
  'Primary and Control must have independent upstream owners'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%v_primary_batch.retrieved_at_utc > new.as_of_utc%'
  AND pg_get_functiondef('mfq.validate_participant_history_field_evidence()'::regprocedure)
    ILIKE '%v_control_batch.retrieved_at_utc > new.as_of_utc%',
  'both source batches must have existed by the as-of cutoff'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_participant_history_ingest_batch()'::regprocedure)
    ILIKE '%v_history.canonical_event_key is distinct from new.canonical_event_key%'
  AND pg_get_functiondef('mfq.validate_participant_history_ingest_batch()'::regprocedure)
    ILIKE '%v_history.canonical_entity_key is distinct from new.canonical_entity_key%',
  'each source manifest must map to the exact canonical event and participant identity'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='mfq.participant_history_field_evidence'::regclass
      AND conname='participant_field_exact_scope'
  ),
  'assignment and QC scope is bound to the exact feature path, not a broad participant-history group'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='mfq.entity_match_history'::regclass
      AND conname='entity_match_history_sport_match_id_entity_type_entity_name_key'
  ),
  'canonical parent history uniqueness remains intact; no duplicate Control parent row is needed'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conrelid='mfq.participant_history_field_evidence'::regclass
      AND conname='participant_field_control_not_retained'
  ),
  'schema prevents retaining raw Control field values'
);

SELECT extensions.has_function(
  'mfq','participant_field_evidence_valid_at',
  ARRAY['uuid','timestamp with time zone'],
  'as-of participant evidence predicate exists'
);

SELECT extensions.has_function(
  'public','mfq_verified_participant_field_lineage',
  ARRAY['text','uuid','timestamp with time zone','text[]'],
  'server-only participant field-lineage RPC exists'
);

SELECT extensions.ok(
  (SELECT prosecdef=false FROM pg_proc
   WHERE oid='public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure),
  'participant field-lineage RPC is SECURITY INVOKER'
);

SELECT extensions.ok(
  has_function_privilege('service_role',
    'public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])','EXECUTE')
  AND NOT has_function_privilege('anon',
    'public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])','EXECUTE')
  AND NOT has_function_privilege('authenticated',
    'public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])','EXECUTE'),
  'only service_role can execute participant field-lineage RPC'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%p_as_of_utc > clock_timestamp()%',
  'participant RPC rejects future as-of cutoffs'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%v_count <> 1%'
  AND pg_get_functiondef('public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%exactly one is required%',
  'RPC fails closed unless each requested field has exactly one valid evidence pair'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure)
    ILIKE '%e.primary_field_value%'
  AND pg_get_functiondef('public.mfq_verified_participant_field_lineage(text,uuid,timestamptz,text[])'::regprocedure)
    NOT ILIKE '%e.control_field_value%',
  'RPC returns Primary feature values and never returns raw Control values'
);

SELECT * FROM extensions.finish();
ROLLBACK;
