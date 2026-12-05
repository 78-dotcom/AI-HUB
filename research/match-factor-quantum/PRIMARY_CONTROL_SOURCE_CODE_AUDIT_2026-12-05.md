# Match-Factor primary/control source migration — code audit

Date: 2026-12-05
Base audited: `mfq/eight-sport-coverage-foundation` at `0c82c13344e62b2088f93d5328607faa2523177e`
Working branch: `mfq/primary-control-source-gate`

## Status

The source-policy decision has been documented in `PRIMARY_CONTROL_SOURCE_POLICY.md`. This report records the concrete code and database locations that must change. No production code, existing migration, or live Supabase object has been modified. No migration has been applied.

## Confirmed hard-coded two-owner gates

1. `research/match-factor-quantum/prediction_gate.py`
   - `_game_has_verified_provenance` requires `independent_owner_count >= 2` and two distinct corroborating source names for every one of the last 20 games.
   - Target-event fact validation requires two owner groups, two distinct source names, and two distinct source IDs.
   - Blocking reasons and `input_contract` explicitly describe two-owner facts.
   - Keep pre-kickoff timestamps, canonical event identity, 20-game sample, freshness and sport-specific required facts; replace only the universal per-row two-owner predicate with primary provenance + current passing control audit.

2. `research/match-factor-quantum/verified_data.py`
   - `REQUIRED_FIELDS` requires `independent_owner_count` and `corroborating_sources`.
   - `_validate_row` rejects any row with fewer than two owners or two source names.
   - Replace with primary `source_id`, `upstream_owner_id`, provenance timestamps and a current passing QC audit reference/state. Preserve strict event date and collection-time checks, canonical keys, required fields and fail-closed RPC access.

3. `research/match-factor-quantum/verified_history.py`
   - Must be updated in lockstep with the reader contract and SQL RPC/view output. Do not change only the Python validator or the DB contract.

4. `supabase/functions/mfq-archive/index.ts`
   - `verifyArchiveSources` currently requires 2–20 sources per prediction.
   - Change the archive payload to record the primary source(s) actually used plus QC audit IDs and policy version. Do not pretend the control source was a model feature source if it was only used for QA.

5. `supabase/migrations/20261205242000_mfq_archive_eight_sport_two_owner_guard.sql`
   - Archive trigger/RPC currently enforces two eligible upstream owner groups. Preserve rights eligibility and registered-source checks, but change the provenance contract to primary-source rights eligibility plus a current passing independent control audit.
   - This is an existing migration file in the branch history. Do not rewrite it as if it had not run; add a new forward-only migration.

6. `supabase/migrations/20261205235500_mfq_reassert_two_owner_verified_views.sql` and earlier migrations
   - Verified views/RPCs still encode two-owner thresholds. Preserve migration history; add a later forward-only migration that replaces the relevant views/functions and grants safely.

7. `research/match-factor-quantum/verified_backtest.py`
   - Settlement lookup and protocol text describe a two-owner final-result fact. The final-result source must be rights-approved and provenance-traceable; it can be checked against the control source under the new QC policy. Do not use the control feed as a model feature by accident.

## Confirmed test updates

- `research/match-factor-quantum/test_verified_data.py`: test fixtures and assertions hard-code two owners.
- `tests/test_mfq_prediction_gate.py`: fixtures, test names and one-owner blocking tests hard-code two owners.
- `tests/test_mfq_archive_contract.py`: asserts that archive requires two independent owner groups.
- Also search/update `tests/test_mfq_verified_history.py`, `tests/test_mfq_verified_event_facts.py`, `tests/test_mfq_verified_backtest.py`, and `tests/test_mfq_source_rights_gate.py` after inspecting their exact contracts.

## New target data contract

- Primary record: one rights-approved primary source, upstream owner ID, provider event/entity IDs, canonical event/entity keys, observed and collected timestamps, raw-payload hash/reference only where retention is permitted.
- Control audit: independent control source ID and upstream owner ID, scope (sport/competition/field group/time window), sample denominator, match/discrepancy counts and rates, check timestamp, policy version, status (`pass`, `warning`, `fail`, `expired`), discrepancy references/resolution.
- Same-owner, mirror, reseller or common-upstream control is rejected.
- Prediction eligibility requires rights approval for the actual uses, primary provenance, current passing QC state, no unresolved material discrepancy, strict point-in-time validity and sport-specific completeness.
- Critical event facts still need event-specific confirmation before kickoff; a general QC audit does not establish a starting goalie or lineup.

## Safe implementation sequence

1. Add append-only QC audit schema and source-role metadata via a new forward-only migration.
2. Add/replace secure RPCs and views to expose primary provenance and current QC state; keep client access denied and service-role access minimal.
3. Update Python adapters and prediction gate together.
4. Update archive edge function and archive SQL contract together.
5. Update tests for passing one-primary + independent current control, same-owner rejection, missing/stale/failed QC blocking, rights-unapproved primary blocking, post-kickoff blocking and no raw fallback.
6. Run targeted tests, full CI, SQL replay in a rollback-only transaction, and inspect live schema/ledger unchanged.
7. Keep all source approvals human-reviewed; no source is enabled and no live predictions are authorized by code changes alone.

## Important scope boundary

The new policy changes the frequency and role of corroboration; it does not waive rights review, source-owner independence for the control provider, data-quality qualification, point-in-time integrity, calibration, walk-forward backtesting or paper trading. Existing raw historical rows are not automatically promoted.


## Implementation progress — 2026-12-05

Implemented on `mfq/primary-control-source-gate` (draft PR #52):

- Added `source_quality.py`: fail-closed validation of primary/control IDs, distinct upstream owners, rights decisions, QC status, audit denominator, unresolved material discrepancies, and prediction-time validity.
- Updated `verified_data.py`, `verified_history.py`, `prediction_gate.py`, and `verified_backtest.py` so participant history, target facts, and score-only history use primary provenance plus independent QC. Participant and score-history RPC calls now require an explicit as-of timestamp.
- Added forward-only migration `20261205243000_mfq_primary_control_source_qc_gate.sql`: source roles default to `candidate`; a private append-only QC audit ledger; separate `quality_validation` rights scope; current rights checks; as-of RPCs; and archive validation that records primary feature sources plus QC audit references.
- Updated `mfq-archive` Edge Function to validate primary source records and unique QC audit references. Control sources are not represented as model features.
- Added/updated tests for primary provenance, QC audit expiry, unresolved discrepancies, as-of cutoffs, rights scopes, and archive payloads.

### Safety state

- No source role has been promoted from `candidate`.
- No rights review or QC audit has been inserted.
- No provider has been contacted and no subscription/API key has been created.
- No live Supabase migration has been applied; the live migration ledger remains unchanged.
- No Edge Function has been deployed.
- PR #52 is draft and unmerged.

### Verification state

The earlier CI run at the initial implementation checkpoint passed the focused Match-Factor, repository, and quantum simulator suites. A later run exposed two test-fixture errors after making the as-of participant-history argument mandatory; both fixture errors have been corrected in subsequent commits. The updated head still requires a fresh complete CI run and a rollback-only SQL replay before the implementation can be marked complete.


### Additional verification update

- Replayed the prerequisite rights migrations plus `20261205243000_mfq_primary_control_source_qc_gate.sql` inside one explicit transaction and rolled the transaction back.
- SQL replay completed without an error.
- Post-rollback verification: migration ledger still ends at `20261205071914` (41 applied migrations); `mfq.source_rights_reviews`, `mfq.source_quality_audits`, and `mfq.quality_control_eligible_sources` remain absent. No live schema change persisted.
- The latest full repository CI attempt before the last assertion correction had 9 failures, all from a case-sensitive sport-code assertion in the new archive contract test; that assertion has been corrected. The focused Match-Factor tests passed on that run. A fresh full CI result on the corrected head is still pending.


### Final checkpoint for this implementation pass

- Added per-sport/per-field threshold enforcement: every QC policy must declare `min_sample_size` and `max_discrepancy_rate`; a `pass` audit is rejected unless both thresholds are met and unresolved material discrepancies are zero. No universal numeric threshold is hard-coded.
- The migration now exposes the threshold policy through participant history, target-event facts, and score-only history RPCs; the Python gate independently rechecks it.
- Cleaned the migration to one definition of each object after reviewing the generated SQL text.
- Full GitHub Actions run `47502780208` completed successfully: focused Match-Factor tests, all repository tests, quantum simulator tests, and compile checks all passed.
- A fresh rollback-only SQL replay of the prerequisite rights migrations plus `20261205243000` completed successfully. Post-rollback checks again confirmed the live ledger remains at `20261205071914` with 41 migrations and no QC/rights tables or control view persisted.


### Full migration-chain compatibility checkpoint

- Replayed all 18 migrations pending after the live ledger, in version order, followed by `20261205243000_mfq_primary_control_source_qc_gate.sql`, inside one transaction and rolled it back.
- The full chain completed successfully. This caught and fixed a view-column compatibility issue: the new verified-facts view now preserves the existing `corroborating_source_ids` column (as an empty legacy compatibility field) before appending primary/QC provenance fields.
- Post-rollback verification: the live ledger remains at `20261205071914` with 41 applied migrations; the rights-review table, QC audit table, and control-eligibility view remain absent.
- Latest GitHub Actions run `47502996869` passed all steps: focused Match-Factor tests, repository tests, quantum simulator tests, and compile checks.


### Second-pass cross-layer audit — 2026-12-05

Audited the current PR head after the provider research updates and traced the primary/QC contract through the Python adapters, prediction gate, SQL RPCs, archive Edge Function and archive trigger.

Two concrete hardening gaps were found and corrected:

1. **Python participant-history adapter did not independently recheck the QC audit against the requested as-of timestamp.** The SQL RPC already filtered audits by `checked_at_utc <= p_as_of_utc` and `expires_at_utc > p_as_of_utc`, and the prediction gate also rechecked each selected game. The adapter's own validation nevertheless omitted that same cutoff. It now passes `as_of_utc` into `_validate_row` and the shared validator, so a bad/stale RPC response fails closed at the adapter boundary too.
2. **Archive trigger did not verify that the QC audit's declared time scope covered the archived primary-source snapshot.** It checked status, rights, owner independence, audit check time and expiry, but not `scope_start_utc`/`scope_end_utc`. It now requires the snapshot's `captured_at_utc` to fall inside the audit scope.
3. **QC count parsing accepted coercible non-integers in Python** (for example `100.5` truncated by `int()`, numeric strings, and booleans). The validator now requires actual integer values and tests reject those malformed inputs.

Regression coverage was added for archive scope coverage and strict QC count types.

Verification on implementation head `f7d2ba5d6596f82c5680675270abcf4c58c08c0b`:
- GitHub Actions run `47506973684`: focused Match-Factor tests — passed.
- Same run: full repository tests — passed.
- Same run: quantum simulator tests — passed.
- Same run: compile checks — passed.

**Still open before technical acceptance:** replay the complete pending migration chain plus the edited forward-only QC migration in a disposable/rollback-only database after the archive-scope SQL change, then verify the live Supabase migration ledger and schema remain unchanged. The earlier rollback replay predates this latest SQL predicate change and is not being represented as a fresh replay. Also perform a final diff-based review of every changed file and verify the complete RPC signatures/grants against their callers. No live migration, deployment, source approval, provider contact or merge has been performed.


## Verification reconciliation — latest PR #52 head (2026-12-05)

This section supersedes the earlier checkpoint above that said a fresh complete CI run and rollback replay were still pending.

- Current PR #52 head: `148fd8ce93aa973ae603153a7a85ceda74226473`.
- Both GitHub Actions runs attached to that head completed successfully. Each run executed and passed all of: focused Match-Factor tests, full repository tests, quantum simulator tests (including the dual-backend API), and compile checks.
- PR #52's current verification record states that all 18 migrations pending after the live ledger, followed by `20261205243000_mfq_primary_control_source_qc_gate.sql`, were replayed in order inside one transaction and rolled back successfully. This includes the archive QC-scope predicate added during the second-pass review.
- Read-only live Supabase verification in this continuation confirms 41 applied migrations, latest version `20261205071914`; the new `source_rights_reviews`, `source_quality_audits`, and `quality_control_eligible_sources` objects are absent. No pending migration was applied.
- PR #52 remains open, draft and unmerged. PR #51 remains its draft base; neither PR is approved for production deployment.

### Remaining gates (not implied complete by CI or SQL replay)

1. Complete a final caller/signature/grant audit across the three verified RPCs, Python adapters, prediction gate, backtest settlement lookup and archive Edge Function.
2. Obtain and review exact rights schedules and field-level upstream provenance before promoting any primary or control source. No provider has been contacted, and no account, key, trial or subscription has been created.
3. Produce real, rights-cleared QC samples for each sport/competition/field group; justify thresholds empirically and retain immutable audit evidence.
4. Only then establish the required 20-match histories, run calibrated walk-forward backtests and prospective paper trading.

**Current technical status:** implementation and automated verification are passing on the latest PR head; production acceptance remains blocked by the remaining cross-layer review and real source/rights/QC qualification. No source is approved, no QC audit is recorded, no Edge Function is deployed, and live betting remains disabled.


## Current-owner binding hardening — 2026-12-05

A further review found that QC audit insertion validated the primary/control owner IDs, but the verified read paths did not all re-check those IDs against the *current* source registry. If a source's upstream-owner mapping changed later, a previously passing audit could otherwise be treated as independent using stale owner IDs.

Corrected in the forward-only QC migration:

- Both verified views and both as-of RPCs now require the current primary source owner to match the audit's recorded primary owner.
- Those readers now require the current control source owner to match the audit's recorded control owner and remain different from the current primary owner.
- The score-only RPC also checks the current primary-owner binding before using the event-facts RPC.
- The archive trigger already performed these current-owner comparisons; its checks were retained.
- Added a regression test that asserts these owner-binding predicates remain present in all SQL read paths.

Also strengthened the participant-history builder so it independently revalidates the QC audit against the requested prediction-time cutoff, rather than relying solely on the preceding RPC adapter check. Added tests for audits checked after the cutoff and audits expired at the cutoff. Renamed a legacy event-facts test whose name still described the retired per-row two-owner contract.

### Verification after these changes

- Latest branch head before this documentation update: `fc7b17bd830da600569cccbb88348754e4d327fc`.
- Both attached GitHub Actions runs passed: focused Match-Factor tests, full repository tests, quantum simulator tests and compile checks.
- Replayed all 18 migrations pending after the live ledger plus the new QC migration (19 files total) in one explicit transaction; the replay completed successfully and was rolled back.
- Post-rollback live checks: 41 applied migrations, latest `20261205071914`; `source_rights_reviews`, `source_quality_audits` and `quality_control_eligible_sources` remain absent.
- No live migration, source approval, QC audit insertion, Edge Function deployment or merge occurred.

**Status:** the added owner-binding and participant as-of checks are implemented and automated tests pass. Production remains blocked on rights-cleared providers, real QC samples, verified 20-match coverage, calibration, walk-forward backtests and prospective paper trading.


## QC audit timestamp integrity — 2026-12-05

A final point-in-time review identified that a caller could otherwise backdate `checked_at_utc` when inserting a QC audit. That would let an audit recorded after a historical kickoff appear eligible for that earlier prediction cutoff.

The QC audit insert trigger now stamps both `checked_at_utc` and `created_at_utc` from the same database `clock_timestamp()`. Caller-supplied values cannot backdate or future-date audit availability. Existing as-of SQL and Python checks then ensure the audit was available by the prediction cutoff and had not expired.

Verification after this change:
- GitHub Actions run `47519029658` passed focused Match-Factor tests, full repository tests, quantum simulator tests and compile checks.
- The 19-file pending migration chain (18 migrations after the live ledger plus the new QC migration) replayed successfully in one explicit transaction and was rolled back.
- Live Supabase remains at 41 applied migrations, latest `20261205071914`; QC/rights objects remain absent after rollback.
- A second attached CI run was still in progress at the time of this record; no production action depends on it.

No live migration or deployment occurred.
