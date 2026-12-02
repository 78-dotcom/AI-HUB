-- Defense-in-depth: trigger functions resolve objects only from pg_catalog
-- (implicit) and schema-qualified MFQ references.
alter function mfq.validate_prediction_insert() set search_path = '';
alter function mfq.validate_odds_insert() set search_path = '';
alter function mfq.validate_settlement_insert() set search_path = '';
alter function mfq.reject_mutation() set search_path = '';

-- These are trigger-only functions; callers must not invoke them directly.
revoke all on function mfq.validate_prediction_insert() from public, anon, authenticated;
revoke all on function mfq.validate_odds_insert() from public, anon, authenticated;
revoke all on function mfq.validate_settlement_insert() from public, anon, authenticated;
revoke all on function mfq.reject_mutation() from public, anon, authenticated;
