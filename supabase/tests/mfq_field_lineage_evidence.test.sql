BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;

SELECT extensions.plan(19);

SELECT extensions.is(
  mfq.jsonb_pointer_value('{"stats":{"shots_for":31}}'::jsonb, '/stats/shots_for'),
  '31'::jsonb,
  'field JSON Pointer resolves nested participant statistics'
);

SELECT extensions.is(
  mfq.jsonb_pointer_value('{"fact_value":{"score":{"home":2}}}'::jsonb, '/fact_value/score/home'),
  '2'::jsonb,
  'field JSON Pointer resolves nested event facts'
);

SELECT extensions.is(
  mfq.jsonb_pointer_value('{"stats":[{"x/y":7}]}'::jsonb, '/stats/0/x~1y'),
  '7'::jsonb,
  'field JSON Pointer resolves array indices and escaped slash keys'
);

SELECT extensions.is(
  mfq.jsonb_pointer_value('{"stats":{"tilde~key":8}}'::jsonb, '/stats/tilde~0key'),
  '8'::jsonb,
  'field JSON Pointer resolves escaped tilde keys'
);

SELECT extensions.throws_ok(
  $$SELECT mfq.jsonb_pointer_value('{"stats":{"x":1}}'::jsonb, '/stats/bad~2escape')$$,
  '22023',
  'field_path contains an invalid RFC 6901 escape',
  'malformed JSON Pointer escape is rejected'
);

SELECT extensions.throws_ok(
  $$SELECT mfq.jsonb_pointer_value('{"stats":{"x":1}}'::jsonb, '/stats/missing')$$,
  '22023',
  'field_path does not resolve in the source JSON document',
  'missing JSON Pointer path is rejected'
);

SELECT extensions.throws_ok(
  $$SELECT mfq.jsonb_pointer_value('{"stats":{"x":1}}'::jsonb, '/')$$,
  '22023',
  'field_path must be a non-root RFC 6901 JSON Pointer',
  'root JSON Pointer is rejected'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1
    FROM pg_constraint c
    WHERE c.conrelid = 'mfq.field_lineage_evidence'::regclass
      AND c.contype = 'c'
      AND pg_get_constraintdef(c.oid) ILIKE '%record_kind = ''event_fact''%'
      AND pg_get_constraintdef(c.oid) NOT ILIKE '%participant_history%'
  ),
  'event-fact evidence is isolated; participant history requires a separate field-lineage schema'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = 'mfq' AND c.relname = 'field_lineage_evidence'
      AND c.relkind = 'r' AND c.relrowsecurity
  ),
  'field lineage evidence table has RLS enabled'
);

SELECT extensions.is(
  has_table_privilege('anon', 'mfq.field_lineage_evidence', 'SELECT')
  OR has_table_privilege('anon', 'mfq.field_lineage_evidence', 'INSERT'),
  false,
  'anon has no access to field lineage evidence'
);

SELECT extensions.is(
  has_table_privilege('authenticated', 'mfq.field_lineage_evidence', 'SELECT')
  OR has_table_privilege('authenticated', 'mfq.field_lineage_evidence', 'INSERT'),
  false,
  'authenticated has no access to field lineage evidence'
);

SELECT extensions.ok(
  has_table_privilege('service_role', 'mfq.field_lineage_evidence', 'SELECT')
  AND has_table_privilege('service_role', 'mfq.field_lineage_evidence', 'INSERT'),
  'service_role has the required server-side read and insert access'
);

SELECT extensions.is(
  has_table_privilege('service_role', 'mfq.field_lineage_evidence', 'UPDATE')
  OR has_table_privilege('service_role', 'mfq.field_lineage_evidence', 'DELETE')
  OR has_table_privilege('service_role', 'mfq.field_lineage_evidence', 'TRUNCATE'),
  false,
  'service_role cannot mutate or truncate field lineage evidence'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_trigger
    WHERE tgrelid = 'mfq.field_lineage_evidence'::regclass
      AND tgname = 'trg_mfq_validate_field_lineage_evidence'
      AND NOT tgisinternal
  ),
  'insert trigger validates Primary, Control, rights, assignment and QC evidence'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_trigger
    WHERE tgrelid = 'mfq.field_lineage_evidence'::regclass
      AND tgname = 'trg_mfq_field_lineage_append_only'
      AND NOT tgisinternal
  ),
  'update and delete are blocked by append-only trigger'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    ILIKE '%new.ingested_at_utc := clock_timestamp()%',
  'field evidence ingestion timestamp is assigned by the database, not the caller'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    ILIKE '%v_primary_value is distinct from v_control_value%'
  AND pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    ILIKE '%v_primary_assignment.upstream_owner_id = v_control_assignment.upstream_owner_id%',
  'validator rejects mismatched values and non-independent upstream owners'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    ILIKE '%newer.primary_source_id = v_audit.primary_source_id%'
  AND pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    NOT ILIKE '%newer.control_source_id = v_audit.control_source_id%',
  'a newer QC audit supersedes the prior audit even when its Control source changes'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.validate_field_lineage_evidence()'::regprocedure)
    ILIKE '%encode(sha256(convert_to(v_primary_value::text%',
  'SHA-256 is computed inside PostgreSQL using the declared JSONB text canonicalization'
);

SELECT * FROM extensions.finish();

ROLLBACK;
