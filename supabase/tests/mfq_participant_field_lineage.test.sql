BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT extensions.plan(41);

-- Mixed-owner fixture: one canonical parent row, two separate feature paths,
-- and four actual publishers. Only the first field receives a valid evidence pair.
CREATE TEMP TABLE participant_lineage_test_rights (
  source_id uuid PRIMARY KEY,
  review_id bigint NOT NULL
) ON COMMIT DROP;

INSERT INTO mfq.source_owner_registry (
  upstream_owner_id, owner_key, owner_name, verification_basis, notes
) VALUES
  ('61000000-0000-0000-0000-000000000001','mfq_test_owner_p1','MFQ Test Primary One','Isolated pgTAP fixture','Rollback-only'),
  ('61000000-0000-0000-0000-000000000002','mfq_test_owner_c1','MFQ Test Control One','Isolated pgTAP fixture','Rollback-only'),
  ('61000000-0000-0000-0000-000000000003','mfq_test_owner_p2','MFQ Test Primary Two','Isolated pgTAP fixture','Rollback-only'),
  ('61000000-0000-0000-0000-000000000004','mfq_test_owner_c2','MFQ Test Control Two','Isolated pgTAP fixture','Rollback-only');

INSERT INTO mfq.research_sources (
  source_id, source_name, source_type, base_url, reliability_tier,
  preferred_use, upstream_owner_id, source_role, enabled
) VALUES
  ('62000000-0000-0000-0000-000000000001','MFQ Test Primary One','statistics','https://p1.example','A_primary','test-only','61000000-0000-0000-0000-000000000001','primary',true),
  ('62000000-0000-0000-0000-000000000002','MFQ Test Control One','statistics','https://c1.example','B_secondary','test-only','61000000-0000-0000-0000-000000000002','control',true),
  ('62000000-0000-0000-0000-000000000003','MFQ Test Primary Two','statistics','https://p2.example','A_primary','test-only','61000000-0000-0000-0000-000000000003','primary',true),
  ('62000000-0000-0000-0000-000000000004','MFQ Test Control Two','statistics','https://c2.example','B_secondary','test-only','61000000-0000-0000-0000-000000000004','control',true);

WITH inserted AS (
  INSERT INTO mfq.source_rights_reviews (
    source_id, review_status, permitted_use_scopes, reviewed_at_utc,
    reviewed_by, basis_url, review_notes
  ) VALUES
    ('62000000-0000-0000-0000-000000000001','approved',ARRAY['collection','storage','model_training','prediction_generation','public_output','commercial_use']::text[],clock_timestamp(),'pgTAP','https://p1.example/terms','Rollback-only test rights'),
    ('62000000-0000-0000-0000-000000000002','approved',ARRAY['collection','quality_validation']::text[],clock_timestamp(),'pgTAP','https://c1.example/terms','Rollback-only test rights'),
    ('62000000-0000-0000-0000-000000000003','approved',ARRAY['collection','storage','model_training','prediction_generation','public_output','commercial_use']::text[],clock_timestamp(),'pgTAP','https://p2.example/terms','Rollback-only test rights'),
    ('62000000-0000-0000-0000-000000000004','approved',ARRAY['collection','quality_validation']::text[],clock_timestamp(),'pgTAP','https://c2.example/terms','Rollback-only test rights')
  RETURNING source_id, review_id
)
INSERT INTO participant_lineage_test_rights(source_id, review_id)
SELECT source_id, review_id FROM inserted;

INSERT INTO mfq.source_role_assignments (
  assignment_id, sport, competition_scope, field_group, assignment_role,
  source_id, upstream_owner_id, rights_review_id, valid_from_utc
)
SELECT x.assignment_id, 'NBA', 'NBA', x.field_group, x.assignment_role,
       x.source_id, x.owner_id, r.review_id, '2026-11-01T00:00:00Z'::timestamptz
FROM (VALUES
  ('63000000-0000-0000-0000-000000000001'::uuid,'participant_history','primary','62000000-0000-0000-0000-000000000001'::uuid,'61000000-0000-0000-0000-000000000001'::uuid),
  ('63000000-0000-0000-0000-000000000002'::uuid,'/stats/shots_for','primary','62000000-0000-0000-0000-000000000001'::uuid,'61000000-0000-0000-0000-000000000001'::uuid),
  ('63000000-0000-0000-0000-000000000003'::uuid,'/stats/shots_for','control','62000000-0000-0000-0000-000000000002'::uuid,'61000000-0000-0000-0000-000000000002'::uuid),
  ('63000000-0000-0000-0000-000000000004'::uuid,'/stats/goalie_save_pct','primary','62000000-0000-0000-0000-000000000003'::uuid,'61000000-0000-0000-0000-000000000003'::uuid),
  ('63000000-0000-0000-0000-000000000005'::uuid,'/stats/goalie_save_pct','control','62000000-0000-0000-0000-000000000004'::uuid,'61000000-0000-0000-0000-000000000004'::uuid)
) AS x(assignment_id,field_group,assignment_role,source_id,owner_id)
JOIN participant_lineage_test_rights r ON r.source_id=x.source_id;

INSERT INTO mfq.source_quality_audits (
  audit_id, primary_source_id, control_source_id,
  primary_upstream_owner_id, control_upstream_owner_id,
  primary_rights_review_id, control_rights_review_id,
  sport, competition_scope, field_group,
  scope_start_utc, scope_end_utc, checked_at_utc, expires_at_utc,
  policy_version, sample_size, match_count, discrepancy_count,
  unresolved_material_discrepancies, threshold_policy, status
)
SELECT x.audit_id, x.primary_source_id, x.control_source_id,
       x.primary_owner, x.control_owner, pr.review_id, cr.review_id,
       'NBA','NBA',x.field_group,
       '2026-11-30T00:00:00Z'::timestamptz,'2026-12-03T00:00:00Z'::timestamptz,
       clock_timestamp(),clock_timestamp()+interval '7 days',
       'participant-field-fixture-v1',20,20,0,0,
       '{"min_sample_size":10,"max_discrepancy_rate":0.05}'::jsonb,'pass'
FROM (VALUES
  ('64000000-0000-0000-0000-000000000001'::uuid,'/stats/shots_for','62000000-0000-0000-0000-000000000001'::uuid,'62000000-0000-0000-0000-000000000002'::uuid,'61000000-0000-0000-0000-000000000001'::uuid,'61000000-0000-0000-0000-000000000002'::uuid),
  ('64000000-0000-0000-0000-000000000002'::uuid,'/stats/goalie_save_pct','62000000-0000-0000-0000-000000000003'::uuid,'62000000-0000-0000-0000-000000000004'::uuid,'61000000-0000-0000-0000-000000000003'::uuid,'61000000-0000-0000-0000-000000000004'::uuid)
) AS x(audit_id,field_group,primary_source_id,control_source_id,primary_owner,control_owner)
JOIN participant_lineage_test_rights pr ON pr.source_id=x.primary_source_id
JOIN participant_lineage_test_rights cr ON cr.source_id=x.control_source_id;

INSERT INTO mfq.entity_match_history (
  history_id, sport, competition, season, match_id, match_date,
  entity_type, entity_name, opponent_name, result, score, stats,
  lineup_context, source_id, source_url
) VALUES (
  '65000000-0000-0000-0000-000000000001','NBA','NBA','2026','mfq-test-game-1',
  '2026-12-01','team','Alpha','Beta','W','110-100',
  '{"team_name":"Alpha","opponent_name":"Beta"}'::jsonb,'{}'::jsonb,
  '62000000-0000-0000-0000-000000000001','https://p1.example/match/1'
);

INSERT INTO mfq.participant_history_ingest_batches (
  batch_id, history_id, batch_role, sport, competition,
  canonical_event_key, canonical_entity_key, source_participant_id,
  field_group, source_id, upstream_owner_id, assignment_id, rights_review_id,
  source_url, source_event_id, source_published_at_utc, source_updated_at_utc,
  raw_payload_sha256, importer_repository, importer_commit_sha,
  workflow_run_id, workflow_run_url, retrieval_adapter, adapter_version, batch_status
)
SELECT x.batch_id, h.history_id, x.batch_role, h.sport, h.competition,
       h.canonical_event_key, h.canonical_entity_key, 'alpha-source-id',
       x.field_group, x.source_id, x.owner_id, x.assignment_id, r.review_id,
       x.source_url, 'source-game-1', '2026-12-01T10:00:00Z','2026-12-01T10:05:00Z',
       x.payload_hash, '78-dotcom/AI-HUB','aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
       'pgtap-run','https://github.com/78-dotcom/AI-HUB/actions',
       'fixture-adapter','1','accepted'
FROM (VALUES
  ('66000000-0000-0000-0000-000000000001'::uuid,'primary','/stats/shots_for','62000000-0000-0000-0000-000000000001'::uuid,'61000000-0000-0000-0000-000000000001'::uuid,'63000000-0000-0000-0000-000000000002'::uuid,'https://p1.example/match/1',repeat('a',64)),
  ('66000000-0000-0000-0000-000000000002'::uuid,'control','/stats/shots_for','62000000-0000-0000-0000-000000000002'::uuid,'61000000-0000-0000-0000-000000000002'::uuid,'63000000-0000-0000-0000-000000000003'::uuid,'https://c1.example/match/1',repeat('b',64)),
  ('66000000-0000-0000-0000-000000000003'::uuid,'primary','/stats/goalie_save_pct','62000000-0000-0000-0000-000000000003'::uuid,'61000000-0000-0000-0000-000000000003'::uuid,'63000000-0000-0000-0000-000000000004'::uuid,'https://p2.example/match/1',repeat('c',64)),
  ('66000000-0000-0000-0000-000000000004'::uuid,'control','/stats/goalie_save_pct','62000000-0000-0000-0000-000000000004'::uuid,'61000000-0000-0000-0000-000000000004'::uuid,'63000000-0000-0000-0000-000000000005'::uuid,'https://c2.example/match/1',repeat('d',64))
) AS x(batch_id,batch_role,field_group,source_id,owner_id,assignment_id,source_url,payload_hash)
JOIN mfq.entity_match_history h ON h.history_id='65000000-0000-0000-0000-000000000001'
JOIN participant_lineage_test_rights r ON r.source_id=x.source_id;

INSERT INTO mfq.participant_history_field_evidence (
  evidence_id, history_id, field_path, field_group,
  primary_batch_id, control_batch_id, primary_payload_pointer,
  control_payload_pointer, qc_audit_id, primary_field_value,
  control_field_value, observed_at_utc, as_of_utc
) VALUES (
  '67000000-0000-0000-0000-000000000001',
  '65000000-0000-0000-0000-000000000001',
  '/stats/shots_for','/stats/shots_for',
  '66000000-0000-0000-0000-000000000001',
  '66000000-0000-0000-0000-000000000002',
  '/statistics/shots_for','/boxscore/shots_for',
  '64000000-0000-0000-0000-000000000001',
  '31'::jsonb,'31'::jsonb,clock_timestamp(),clock_timestamp()
);

SELECT extensions.is(
  (SELECT count(*) FROM mfq.entity_match_history
   WHERE history_id='65000000-0000-0000-0000-000000000001'),
  1::bigint,
  'mixed-owner fixture retains exactly one canonical parent history row'
);

SELECT extensions.is(
  (SELECT count(*) FROM mfq.participant_history_field_evidence
   WHERE history_id='65000000-0000-0000-0000-000000000001'),
  1::bigint,
  'only the independently corroborated feature has stored field evidence'
);

SELECT extensions.ok(
  (SELECT control_field_value IS NULL
          AND value_sha256 = control_value_sha256
   FROM mfq.participant_history_field_evidence
   WHERE evidence_id='67000000-0000-0000-0000-000000000001'),
  'stored evidence retains Primary value and matching Control digest, not raw Control value'
);

SELECT extensions.throws_ok(
  $$INSERT INTO mfq.participant_history_field_evidence (
      evidence_id, history_id, field_path, field_group,
      primary_batch_id, control_batch_id, primary_payload_pointer,
      control_payload_pointer, qc_audit_id, primary_field_value,
      control_field_value, observed_at_utc, as_of_utc
    ) VALUES (
      '67000000-0000-0000-0000-000000000002',
      '65000000-0000-0000-0000-000000000001',
      '/stats/goalie_save_pct','/stats/goalie_save_pct',
      '66000000-0000-0000-0000-000000000003',
      '66000000-0000-0000-0000-000000000004',
      '/statistics/goalie_save_pct','/boxscore/goalie_save_pct',
      '64000000-0000-0000-0000-000000000002',
      '0.925'::jsonb,'0.924'::jsonb,clock_timestamp(),clock_timestamp()
    )$$,
  '23514',
  'Primary and Control values disagree for participant field /stats/goalie_save_pct',
  'a mismatching adjacent feature is rejected even when it has separate source manifests'
);

SET LOCAL ROLE service_role;

SELECT extensions.is(
  (SELECT count(*) FROM public.mfq_verified_participant_field_lineage(
    'NBA',
    '65000000-0000-0000-0000-000000000001',
    clock_timestamp(),
    ARRAY['/stats/shots_for']
  )),
  1::bigint,
  'verified RPC returns the one independently corroborated participant feature'
);

SELECT extensions.throws_ok(
  $$SELECT * FROM public.mfq_verified_participant_field_lineage(
    'NBA',
    '65000000-0000-0000-0000-000000000001',
    clock_timestamp(),
    ARRAY['/stats/shots_for','/stats/goalie_save_pct']
  )$$,
  '42501',
  'required participant field /stats/goalie_save_pct has 0 valid evidence pairs; exactly one is required',
  'requesting a neighboring feature without its own valid pair fails closed'
);

SELECT extensions.is(
  (SELECT count(*) FROM public.mfq_verified_participant_history_fields(
    'NBA',
    ARRAY['mfq:v1:entity:["NBA", "team", "alpha"]'],
    '2026-12-02'::date,
    clock_timestamp(),
    ARRAY['/stats/shots_for'],
    20
  )),
  1::bigint,
  'bulk participant reader returns the history row when every requested field has valid evidence'
);

SELECT extensions.is(
  (SELECT count(*) FROM public.mfq_verified_participant_history_fields(
    'NBA',
    ARRAY['mfq:v1:entity:["NBA", "team", "alpha"]'],
    '2026-12-02'::date,
    clock_timestamp(),
    ARRAY['/stats/shots_for','/stats/goalie_save_pct'],
    20
  )),
  0::bigint,
  'bulk participant reader excludes the entire row when one adjacent required field lacks its own evidence'
);

SELECT extensions.ok(
  (SELECT
     field_values -> '/stats/shots_for' = '31'::jsonb
     AND jsonb_array_length(field_lineage) = 1
     AND field_lineage -> 0 ->> 'primary_source_id' = '62000000-0000-0000-0000-000000000001'
     AND NOT (field_lineage -> 0 ? 'control_field_value')
   FROM public.mfq_verified_participant_history_fields(
     'NBA',
     ARRAY['mfq:v1:entity:["NBA", "team", "alpha"]'],
     '2026-12-02'::date,
     clock_timestamp(),
     ARRAY['/stats/shots_for'],
     20
   )),
  'bulk RPC returns the Primary field value and its lineage metadata without raw Control values'
);

RESET ROLE;

SELECT extensions.ok(
  EXISTS (SELECT 1 FROM pg_trigger
    WHERE tgrelid='mfq.source_role_assignments'::regclass
      AND tgname='trg_mfq_stamp_source_role_assignment_creation'
      AND NOT tgisinternal)
  AND pg_get_functiondef('mfq.stamp_source_role_assignment_creation()'::regprocedure)
    ILIKE '%new.created_at_utc := clock_timestamp()%'
  AND pg_get_functiondef('mfq.validate_source_quality_audit()'::regprocedure)
    ILIKE '%new.created_at_utc := v_recorded_at%'
  AND pg_get_functiondef('mfq.validate_source_quality_audit()'::regprocedure)
    ILIKE '%new.checked_at_utc := v_recorded_at%',
  'source-role assignment and QC audit creation/check times are server-stamped and cannot be backdated'
);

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

SELECT extensions.is(
  has_table_privilege('service_role','mfq.source_role_assignments','UPDATE')
  OR has_table_privilege('service_role','mfq.source_role_assignments','DELETE')
  OR has_table_privilege('service_role','mfq.source_role_assignments','TRUNCATE')
  OR has_table_privilege('service_role','mfq.source_role_assignment_closures','UPDATE')
  OR has_table_privilege('service_role','mfq.source_role_assignment_closures','DELETE')
  OR has_table_privilege('service_role','mfq.source_role_assignment_closures','TRUNCATE')
  OR has_table_privilege('service_role','mfq.source_rights_reviews','UPDATE')
  OR has_table_privilege('service_role','mfq.source_rights_reviews','DELETE')
  OR has_table_privilege('service_role','mfq.source_rights_reviews','TRUNCATE')
  OR has_table_privilege('service_role','mfq.source_quality_audits','UPDATE')
  OR has_table_privilege('service_role','mfq.source_quality_audits','DELETE')
  OR has_table_privilege('service_role','mfq.source_quality_audits','TRUNCATE')
  OR has_table_privilege('service_role','mfq.source_qc_quarantine_events','UPDATE')
  OR has_table_privilege('service_role','mfq.source_qc_quarantine_events','DELETE')
  OR has_table_privilege('service_role','mfq.source_qc_quarantine_events','TRUNCATE'),
  false,
  'service_role cannot mutate or truncate source, rights, assignment, QC or quarantine ledgers'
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

SELECT extensions.has_function(
  'public','mfq_verified_participant_history_fields',
  ARRAY['text','text[]','date','timestamp with time zone','text[]','integer'],
  'bulk as-of participant field-history RPC exists'
);

SELECT extensions.ok(
  (SELECT prosecdef=false FROM pg_proc
   WHERE oid='public.mfq_verified_participant_history_fields(text,text[],date,timestamptz,text[],integer)'::regprocedure),
  'bulk participant field-history RPC is SECURITY INVOKER'
);

SELECT extensions.ok(
  has_function_privilege('service_role',
    'public.mfq_verified_participant_history_fields(text,text[],date,timestamptz,text[],integer)','EXECUTE')
  AND NOT has_function_privilege('anon',
    'public.mfq_verified_participant_history_fields(text,text[],date,timestamptz,text[],integer)','EXECUTE')
  AND NOT has_function_privilege('authenticated',
    'public.mfq_verified_participant_history_fields(text,text[],date,timestamptz,text[],integer)','EXECUTE'),
  'only service_role can execute bulk participant field-history RPC'
);

SELECT * FROM extensions.finish();
ROLLBACK;
