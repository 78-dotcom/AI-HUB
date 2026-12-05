# Match-Factor Primary + QC Control implementation audit

Date: 2026-12-05
Working branch: `mfq/primary-control-source-gate`
Draft PR: #52

## Binding contract

**One data source plus one independent control check per sport / competition / field-group / validity scope.**

- Primary is the sole source of feature records for its assigned scope.
- Control performs independent scoped quality validation only. Its data is audit evidence, never a second feature feed.
- No third source and no universal two-owner-per-row rule.
- Primary requires full prediction-use rights. Control requires collection and quality-validation rights; it does not need model-training or prediction-generation rights for its QC-only data.
- Same-owner, mirror, reseller or shared-upstream sources cannot form an independent Primary-Control pair.
- Material discrepancy, expired audit, missing rights, missing assignment or incomplete as-of evidence blocks the affected scope.
- The separate 20-completed-match-per-participant and sport-specific metric requirements remain unchanged.

## Implementation now present on PR #52

### Database migrations

- `20261205243000_mfq_primary_control_source_qc_gate.sql`: append-only QC audit ledger, distinct Control rights scope, Primary/QC eligibility, as-of RPCs and archive payload contract.
- `20261205244000_mfq_scoped_source_role_assignments.sql`: append-only assignments scoped by sport, competition, field group and validity interval; prevents overlapping Primary/Control assignments and same-owner pairs; blocks raw feature ingestion unless the assigned Primary is used; requires QC audits to be covered by both assignments.
- `20261205244500_mfq_enforce_scoped_assignments_on_archive.sql`: shared point-in-time assignment predicate and archive trigger that validates the Primary assignment and independent Control assignment for the complete QC audit scope.
- `20261205244700_mfq_qc_quarantine_and_latest_audit_gate.sql`: append-only open/resolve quarantine events for QC failures and a final archive trigger rejecting QC evidence superseded before the prediction cutoff.
- `20261205244600_mfq_gate_verified_views_on_assignments.sql`: verified views and all three as-of RPCs select the latest applicable QC audit first, then fail closed on non-pass status, expiry, invalid Control rights/assignment or unresolved discrepancies; no fallback to an older pass.

### Python and archive contracts

- `source_quality.py` validates Primary/Control IDs, distinct upstream owners, role-specific rights approval, QC status, threshold policy, denominator, discrepancy count and as-of validity.
- `verified_data.py`, `verified_history.py`, `prediction_gate.py` and `verified_backtest.py` use Primary provenance plus a current passing QC audit. No raw-data or SQLite fallback is allowed.
- The archive records Primary feature-source references and nested QC audit references. Control is not recorded as a feature source.
- `source_audit.py` is now a scoped role-assignment auditor. It checks exactly one Primary plus one independent Control per scope, role-specific rights, non-overlapping validity and owner independence. It no longer requires two feature providers or compares every feature row against a second feed.

### Documentation

- `PRIMARY_CONTROL_SOURCE_POLICY.md` is the authoritative policy.
- `TWO_SOURCE_VERIFICATION.md` now contains the one-Primary-plus-QC rule despite its legacy filename.
- `THREE_SOURCE_VERIFICATION.md` explicitly marks the former three-source rule obsolete.
- `DATA_SOURCES.md` and `SOURCE_RIGHTS.md` describe Control as audit-only and not a second feature source.

## Verification

- All 23 pending migrations after live ledger version `20261205155933` were assembled in version order, executed in one explicit transaction, and rolled back successfully after the latest-audit/quarantine changes. The temporary SQL bundle was deleted after the preflight.
- A separate rollback-only DDL/function/trigger preflight for the two newest assignment-gate migrations also succeeded.
- Read-only live Supabase check after rollback: 43 applied migrations, latest `20261205155933`; assignment and QC objects remain absent. No live schema or data was changed.
- CI is being rerun after the latest Python audit-tool and regression-test changes. Earlier runs passed focused Match-Factor tests; two subsequent failures were test assertion mismatches only and were corrected. The latest full CI result is still pending.
- PR #52 remains Draft/open/unmerged. PR #51 remains Draft/open/unmerged. No migration has been applied to live Supabase and no Edge Function has been deployed.

## Not yet approved for production

1. Final CI must pass on the current head.
2. Review exact provider rights and field-level upstream/correction lineage before assigning any Primary or Control.
3. Produce real QC samples and justify thresholds for each sport/competition/field group.
4. Only then populate verified histories, prove 20 eligible matches per participant, run calibrated walk-forward backtests and prospective paper trading.

No source has been promoted, no rights approval or QC audit has been inserted, and no provider has been contacted. Existing raw historical rows are not automatically promoted into the verified dataset.
