BEGIN;
CREATE EXTENSION IF NOT EXISTS pgtap WITH SCHEMA extensions;
SELECT extensions.plan(20);
SET LOCAL session_replication_role = replica;

INSERT INTO mfq.source_role_assignments (
  assignment_id, sport, competition_scope, field_group, assignment_role,
  source_id, upstream_owner_id, rights_review_id, valid_from_utc, valid_to_utc, created_at_utc
) VALUES
('11000000-0000-0000-0000-000000000001','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000001','31000000-0000-0000-0000-000000000001',1,
 '2026-01-01 00:00:00+00',NULL,'2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000002','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000002','31000000-0000-0000-0000-000000000002',2,
 '2026-01-15 12:00:00+00',NULL,'2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000003','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000003','31000000-0000-0000-0000-000000000003',3,
 '2026-01-01 00:00:00+00','2026-01-15 12:00:00+00','2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000004','NHL','NHL','event_facts','primary',
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',4,
 '2026-01-01 00:00:00+00','2026-01-15 12:00:00+00','2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000005','NHL','NHL','event_facts','primary',
 '21000000-0000-0000-0000-000000000005','31000000-0000-0000-0000-000000000005',5,
 '2026-01-01 00:00:00+00',NULL,'2026-01-20 00:00:00+00'),
('11000000-0000-0000-0000-000000000006','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000006','31000000-0000-0000-0000-000000000006',6,
 '2026-01-15 00:00:00+00','2026-01-15 12:00:00+00','2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000007','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000006','31000000-0000-0000-0000-000000000006',6,
 '2026-01-15 13:00:00+00',NULL,'2025-12-01 00:00:00+00'),
('11000000-0000-0000-0000-000000000008','NHL','NHL','participant_history','primary',
 '21000000-0000-0000-0000-000000000008','31000000-0000-0000-0000-000000000008',8,
 '2026-01-01 00:00:00+00',NULL,'2025-12-01 00:00:00+00');

INSERT INTO mfq.source_role_assignment_closures (
  closure_id, assignment_id, closed_at_utc, reason, created_at_utc
) VALUES (
 '41000000-0000-0000-0000-000000000001',
 '11000000-0000-0000-0000-000000000001',
 '2026-01-15 12:00:00+00','midday closure','2026-01-15 12:00:00+00'
),(
 '41000000-0000-0000-0000-000000000008',
 '11000000-0000-0000-0000-000000000008',
 '2026-01-15 12:00:00+00','closure recorded after cutoff','2026-02-02 00:00:00+00'
),(
 '41000000-0000-0000-0000-000000000004',
 '11000000-0000-0000-0000-000000000004',
 '2026-01-10 09:00:00+00','event closure recorded after cutoff','2026-02-02 00:00:00+00'
);

SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000001','31000000-0000-0000-0000-000000000001',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 false,'date-only history rejects an assignment closed during the UTC day'
);
SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000002','31000000-0000-0000-0000-000000000002',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 false,'date-only history rejects an assignment that starts after UTC midnight'
);
SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000003','31000000-0000-0000-0000-000000000003',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 false,'date-only history rejects an assignment ending before the UTC day ends'
);
SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000001','31000000-0000-0000-0000-000000000001',
 'primary','2026-01-15','2025-11-30 00:00:00+00'),
 false,'date-only history rejects assignments created after the as-of cutoff'
);
SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000001','31000000-0000-0000-0000-000000000001',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 false,'an in-day closure cannot pass by checking only the day start'
);

SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000006','31000000-0000-0000-0000-000000000006',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 false,'two separate assignments cannot be combined across a midday gap'
);

SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000008','31000000-0000-0000-0000-000000000008',
 'primary','2026-01-15','2026-02-01 00:00:00+00'),
 true,'a closure recorded after the as-of cutoff cannot rewrite earlier knowledge'
);
SELECT extensions.is(
 mfq.source_assignment_covers_utc_day('NHL','NHL','participant_history',
 '21000000-0000-0000-0000-000000000008','31000000-0000-0000-0000-000000000008',
 'primary','2026-01-15','2026-02-03 00:00:00+00'),
 false,'the same closure applies once it is recorded before the as-of cutoff'
);

INSERT INTO mfq.source_quality_audits (
 audit_id, primary_source_id, control_source_id,
 primary_upstream_owner_id, control_upstream_owner_id,
 primary_rights_review_id, control_rights_review_id,
 sport, competition_scope, field_group, scope_start_utc, scope_end_utc,
 checked_at_utc, expires_at_utc, policy_version, sample_size, match_count,
 discrepancy_count, unresolved_material_discrepancies, threshold_policy, status
) VALUES (
 '51000000-0000-0000-0000-000000000001',
 '21000000-0000-0000-0000-000000000004',
 '22000000-0000-0000-0000-000000000004',
 '31000000-0000-0000-0000-000000000004',
 '32000000-0000-0000-0000-000000000004',
 4,44,'NHL','NHL','event_facts',
 '2026-01-01 00:00:00+00','2026-01-15 12:00:00+00',
 '2025-12-31 00:00:00+00','2026-03-01 00:00:00+00',
 'test-v1',10,10,0,0,
 '{"min_sample_size":10,"max_discrepancy_rate":0}'::jsonb,'pass'
);

SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00','2026-01-10 10:00:00+00',
 '2026-01-11 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 true,'event observation passes when assignment and QC cover its effective timestamp'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00','2026-01-10 10:00:00+00',
 '2026-01-11 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 true,'a closure entered after the cutoff cannot rewrite an earlier event-fact read'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00','2026-01-10 10:00:00+00',
 '2026-02-03 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 false,'the same closure blocks the event-fact read after it is recorded'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00','2026-01-20 10:00:00+00',
 '2026-01-11 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 false,'future effective timestamp cannot pass using an observation-time-only assignment or QC scope'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00',NULL,
 '2026-01-11 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 true,'NULL valid_for_utc falls back explicitly to observed_at_utc'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','primary',
 '2026-01-10 10:00:00+00','2026-01-10 10:00:00+00',
 '2025-12-30 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 false,'QC audit cannot be used before its recorded check time'
);
SELECT extensions.is(
 mfq.observation_assignment_valid_at(
 '21000000-0000-0000-0000-000000000004','31000000-0000-0000-0000-000000000004',
 'NHL','NHL','event_facts','control',
 '2026-01-10 10:00:00+00','2026-01-10 10:00:00+00',
 '2026-01-11 00:00:00+00','51000000-0000-0000-0000-000000000001'),
 false,'the primary source cannot be presented as the independent Control source'
);

SELECT extensions.ok(
 pg_get_viewdef('mfq.verified_entity_match_history'::regclass,true) ILIKE '%source_assignment_covers_utc_day%',
 'verified participant history applies whole-UTC-day assignment coverage'
);
SELECT extensions.ok(
 pg_get_viewdef('mfq.verified_research_facts'::regclass,true) ILIKE '%valid_for_utc%',
 'verified event-facts view uses the effective timestamp'
);

SELECT extensions.ok(
 pg_get_functiondef('public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])'::regprocedure)
   ILIKE '%o.source_id = f.control_source_id%',
 'event-facts RPC reads the independent Control observation from the Control source'
);

SELECT extensions.ok(
 pg_get_functiondef('public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])'::regprocedure)
   ILIKE '%o.observed_at_utc = f.latest_observed_at_utc%',
 'event-facts RPC requires the Control observation at the Primary observation timestamp'
);

SELECT extensions.ok(
 pg_get_functiondef('public.mfq_verified_event_facts(text,text,timestamptz,timestamptz,text[])'::regprocedure)
   ILIKE '%o.fact_value = f.fact_value%',
 'event-facts RPC requires the Control observation to corroborate the same fact value'
);

SELECT * FROM extensions.finish();
ROLLBACK;
