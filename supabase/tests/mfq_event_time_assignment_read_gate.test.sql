BEGIN;

CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;

SELECT extensions.plan(27);

-- Bypass assignment-validation triggers and foreign keys only for deterministic
-- helper-predicate fixtures. The production trigger behavior is covered by the
-- migration contract tests; this file exercises the real SQL predicate.
SET LOCAL session_replication_role = replica;

INSERT INTO mfq.source_role_assignments (
  assignment_id, sport, competition_scope, field_group, assignment_role,
  source_id, upstream_owner_id, rights_review_id,
  valid_from_utc, valid_to_utc, created_at_utc
) VALUES
(
  '10000000-0000-0000-0000-000000000001', 'NHL', 'NHL',
  'participant_history', 'primary',
  '20000000-0000-0000-0000-000000000001',
  '30000000-0000-0000-0000-000000000001', 1,
  '2026-01-01 00:00:00+00', NULL, '2026-01-01 00:00:00+00'
),
(
  '10000000-0000-0000-0000-000000000002', 'NBA', '*',
  'participant_history', 'primary',
  '20000000-0000-0000-0000-000000000002',
  '30000000-0000-0000-0000-000000000002', 2,
  '2026-01-01 00:00:00+00', NULL, '2026-02-10 00:00:00+00'
),
(
  '10000000-0000-0000-0000-000000000003', 'KHL', 'KHL',
  'participant_history', 'primary',
  '20000000-0000-0000-0000-000000000003',
  '30000000-0000-0000-0000-000000000003', 3,
  '2026-01-01 00:00:00+00', '2026-02-01 00:00:00+00',
  '2025-12-01 00:00:00+00'
),
(
  '10000000-0000-0000-0000-000000000004', 'TENNIS', '*',
  'participant_history', 'control',
  '20000000-0000-0000-0000-000000000004',
  '30000000-0000-0000-0000-000000000004', 4,
  '2026-01-01 00:00:00+00', NULL, '2025-12-01 00:00:00+00'
),
(
  '10000000-0000-0000-0000-000000000005', 'KHL', 'KHL',
  'participant_history', 'primary',
  '20000000-0000-0000-0000-000000000005',
  '30000000-0000-0000-0000-000000000005', 5,
  '2026-01-01 00:00:00+00', NULL, '2025-12-01 00:00:00+00'
);

INSERT INTO mfq.source_role_assignment_closures (
  closure_id, assignment_id, closed_at_utc, reason, created_at_utc
) VALUES (
  '40000000-0000-0000-0000-000000000001',
  '10000000-0000-0000-0000-000000000003',
  '2026-01-31 00:00:00+00',
  'test closure boundary',
  '2026-01-31 00:00:00+00'
), (
  '40000000-0000-0000-0000-000000000002',
  '10000000-0000-0000-0000-000000000005',
  '2026-01-31 00:00:00+00',
  'closure-only boundary',
  '2026-01-31 00:00:00+00'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'NHL','NHL','participant_history',
    '20000000-0000-0000-0000-000000000001',
    '30000000-0000-0000-0000-000000000001',
    'primary','2026-01-15 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  true,
  'historical assignment is usable for a present-day as-of cutoff'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'NHL','NHL','participant_history',
    '20000000-0000-0000-0000-000000000001',
    '30000000-0000-0000-0000-000000000001',
    'primary','2026-01-01 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  true,
  'assignment is valid at its inclusive start boundary'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'NBA','NBA','participant_history',
    '20000000-0000-0000-0000-000000000002',
    '30000000-0000-0000-0000-000000000002',
    'primary','2026-01-15 00:00:00+00','2026-01-31 00:00:00+00'
  ),
  false,
  'assignment created after a historical cutoff cannot leak backward'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'NBA','NBA','participant_history',
    '20000000-0000-0000-0000-000000000002',
    '30000000-0000-0000-0000-000000000002',
    'primary','2026-01-15 00:00:00+00','2026-02-20 00:00:00+00'
  ),
  true,
  'backfilled historical interval becomes usable only after assignment creation'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'KHL','KHL','participant_history',
    '20000000-0000-0000-0000-000000000003',
    '30000000-0000-0000-0000-000000000003',
    'primary','2026-01-30 23:59:59+00','2026-03-01 00:00:00+00'
  ),
  true,
  'assignment is valid immediately before its exclusive end'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'KHL','KHL','participant_history',
    '20000000-0000-0000-0000-000000000003',
    '30000000-0000-0000-0000-000000000003',
    'primary','2026-02-01 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  false,
  'assignment is invalid at its exclusive end and after closure'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'TENNIS','WTA','participant_history',
    '20000000-0000-0000-0000-000000000004',
    '30000000-0000-0000-0000-000000000004',
    'control','2026-01-15 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  true,
  'independent Control role assignment is recognized for wildcard competition scope'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'TENNIS','WTA','participant_history',
    '20000000-0000-0000-0000-000000000004',
    '30000000-0000-0000-0000-000000000004',
    'primary','2026-01-15 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  false,
  'Control assignment cannot satisfy a Primary-role read check'
);

SELECT extensions.is(
  mfq.source_assignment_valid_at(
    'KHL','KHL','participant_history',
    '20000000-0000-0000-0000-000000000005',
    '30000000-0000-0000-0000-000000000005',
    'primary','2026-02-01 00:00:00+00','2026-03-01 00:00:00+00'
  ),
  false,
  'a closure event independently ends assignment eligibility at its timestamp'
);

SELECT extensions.ok(
  pg_get_viewdef('mfq.verified_entity_match_history'::regclass, true) ILIKE '%source_assignment_covers_utc_day%',
  'verified participant-history view applies the event-time assignment gate'
);

SELECT extensions.ok(
  pg_get_viewdef('mfq.verified_research_facts'::regclass, true) ILIKE '%observation_assignment_valid_at%',
  'verified event-facts view applies the event-time assignment gate'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_history(text,date,timestamptz)'::regprocedure) ILIKE '%source_assignment_covers_utc_day%',
  'participant-history RPC applies the event-time assignment gate'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])'::regprocedure) ILIKE '%observation_assignment_valid_at%',
  'event-facts RPC applies the event-time assignment gate'
);

SELECT extensions.ok(
  pg_get_viewdef('mfq.verified_research_facts'::regclass, true) ILIKE '%control_o.source_id = v.control_source_id%',
  'verified event-facts view requires a separate observation from the assigned Control source'
);

SELECT extensions.ok(
  pg_get_viewdef('mfq.verified_research_facts'::regclass, true) ILIKE '%control_o.observed_at_utc = v.latest_observed_at_utc%',
  'Control observation must match the Primary observation timestamp'
);

SELECT extensions.ok(
  pg_get_viewdef('mfq.verified_research_facts'::regclass, true) ILIKE '%control_o.fact_value = v.fact_value%',
  'Control observation must independently corroborate the same fact value'
);

SELECT extensions.ok(
  pg_get_functiondef('public.mfq_verified_score_history(text,date,timestamptz,text[])'::regprocedure) ILIKE '%source_assignment_covers_utc_day%',
  'score-history RPC applies the event-time assignment gate'
);

SELECT extensions.is(
  to_regclass('mfq.verified_score_history') IS NULL,
  true,
  'legacy direct score-history view name is no longer exposed'
);

SELECT extensions.is(
  has_table_privilege('service_role','mfq.verified_score_history_pre_assignment_gate','SELECT'),
  false,
  'renamed legacy score-history view is not directly readable by service_role'
);

SELECT extensions.is(
  has_table_privilege('service_role','mfq.verified_entity_match_history_pre_assignment_gate','SELECT'),
  false,
  'renamed pre-gate participant-history view is not directly readable by service_role'
);

SELECT extensions.is(
  has_table_privilege('service_role','mfq.verified_research_facts_pre_assignment_gate','SELECT'),
  false,
  'renamed pre-gate event-facts view is not directly readable by service_role'
);

SELECT extensions.ok(
  EXISTS (
    SELECT 1 FROM pg_trigger
    WHERE tgrelid = 'mfq.predictions'::regclass
      AND tgname = 'trg_mfq_archive_assigned_primary_qc'
      AND NOT tgisinternal
  ),
  'archive insert trigger enforces Primary and independent Control assignments'
);

-- Verify the only server read role can still use the gated wrappers after
-- direct access to their pre-gate backing views has been revoked.
SET LOCAL ROLE service_role;

SELECT extensions.ok(
  (SELECT count(*) FROM mfq.verified_entity_match_history) >= 0,
  'service_role can read the gated participant-history view'
);

SELECT extensions.ok(
  (SELECT count(*) FROM mfq.verified_research_facts) >= 0,
  'service_role can read the gated event-facts view'
);

RESET ROLE;

SELECT extensions.ok(
  pg_get_functiondef('mfq.assert_archive_primary_qc_assignments()'::regprocedure)
    ILIKE '%a.created_at_utc <= new.prediction_time_utc%',
  'archive Primary assignment must exist by prediction time'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.assert_archive_primary_qc_assignments()'::regprocedure)
    ILIKE '%a.assignment_role = ''control''%'
    AND pg_get_functiondef('mfq.assert_archive_primary_qc_assignments()'::regprocedure)
    ILIKE '%a.created_at_utc <= new.prediction_time_utc%',
  'archive Control assignment must exist by prediction time'
);

SELECT extensions.ok(
  pg_get_functiondef('mfq.assert_archive_primary_qc_assignments()'::regprocedure)
    ILIKE '%v_audit_row.checked_at_utc > new.prediction_time_utc%'
    AND pg_get_functiondef('mfq.assert_archive_primary_qc_assignments()'::regprocedure)
    ILIKE '%v_audit_row.expires_at_utc <= new.prediction_time_utc%',
  'archive QC audit must be checked and unexpired at prediction time'
);

SELECT * FROM extensions.finish();

ROLLBACK;
