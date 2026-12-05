# Match-Factor — primary source + control source policy

Status: implementation contract for the isolated branch `mfq/primary-control-source-gate`.
This document does not change production code, apply Supabase migrations, or authorize data collection.

## Decision

Match-Factor uses one approved **primary source** for routine ingestion and one genuinely independent **control source** for quality assurance. The control source is not a second mandatory feed for every historical row. It is used for scheduled representative checks, targeted rechecks of material fields, and discrepancy resolution. Mirrors, resellers, and feeds with the same upstream owner do not qualify as independent controls.

This replaces the previous rule that every individual fact, match-history row, target-event fact, and archived prediction must be supported by two independent upstream owners.

## Mandatory last-20 participant-history window

For every prediction, build the form window separately for each participating team or player from that participant's **20 most recent completed matches before the target event's cutoff**. Never pool opponents, substitute score-only rows, or silently shorten the window. A smaller sample may be returned for diagnostics, but it is not prediction-ready; the implementation's readiness gate requires exactly 20 available records and the sport-specific model fields.

For every match in that window, retain one rights-approved primary-source record as the routine data input. Separately, apply the current QC policy to the primary feed: audit a reproducible representative sample through the independent control resource, and run targeted rechecks for critical fields, anomalies and material changes. The QC policy's configured `min_sample_size` determines the required control sample; it is not automatically all 20 matches and is not the model's 20-match history count.

Record the control audit's actual scope, sample-selection method, denominator, fields checked, match/discrepancy counts, unresolved discrepancies, policy version and expiry. Do not claim that every match or field was checked if it was not. A missing control observation is not a successful check. Quarantine material disagreements and block the affected source/sport/competition/field/time scope until resolved.

The 20-match window is distinct from the QC audit's configurable `min_sample_size`: one controls the model's historical form sample; the other controls whether a provider-quality audit has enough observations to pass. They must never be conflated.

Historical context (lineups, injuries, starting goalies/pitchers, player availability and odds) must be tied to the state actually available before that historical match. If a provider only exposes current state or final corrected data, mark the historical context unavailable; do not backfill it from present-day information or imply point-in-time certainty.

## Roles and evidence

### Primary source

A primary source may supply routine model inputs only when an authorized human rights review explicitly approves the actual collection method and all required uses: collection, storage, model training, prediction generation, public output, and commercial use. Approval must cover the exact fields, competitions, historical/live coverage, retention, and product context.

Every ingested row must retain its primary `source_id`, upstream owner, provider event/entity identifiers, canonical keys, observation time, collection time, and immutable raw-payload reference or hash where storage is permitted. A single primary observation is provenance-traceable; it must not be labelled "independently corroborated".

### Control source

The control source must have a different, genuinely independent upstream owner from the primary source. Its rights review must explicitly cover the planned collection and quality-validation use. Do not persist its raw payload unless storage is separately approved.

Control checks record metadata rather than silently merging values into the primary feed:
- primary source and control source IDs / upstream owner IDs;
- sport, competition, field group, canonical event/entity key and sample window;
- checked timestamp and policy version;
- number checked, number matched, discrepancy count/rate;
- outcome: `pass`, `warning`, `fail`, or `expired`;
- discrepancy references and resolution status.

A failed or expired control check blocks the affected primary source, sport/competition, field group, or time window according to the configured scope. It must not rewrite the original primary observation. Material disagreements are quarantined for review.

The QC audit's availability timestamp is assigned by the database when the append-only audit row is inserted. Caller-supplied check/creation timestamps are overwritten with the same server timestamp. This prevents backdated or future-dated audit metadata from making a control check appear available at an earlier prediction cutoff. A QC audit recorded after a historical kickoff cannot qualify that historical prediction.

## Prediction eligibility

A primary record is eligible only if:
1. its primary source is rights-approved for every use required by the prediction pipeline;
2. its provenance, canonical identity, timestamps, schema, and sport-specific field validation pass;
3. the relevant primary-source quality-control status is current and passing;
4. no unresolved material discrepancy affects the record or required field;
5. all event-specific pre-match requirements are satisfied before kickoff.

A control source is evidence for the quality of the primary feed; it is not automatically a model feature source. If a control observation is needed as a direct model input, that source must separately be approved as a primary/feature source for the corresponding uses.

Critical event facts (for example, confirmed NHL starting goalie, NBA starting lineup, tennis player status) retain their own event-specific confirmation rules. A general source-quality audit does not replace a required pre-event confirmation.

## Audit cadence

The cadence and sample size must be configurable by sport, competition, field criticality, and source volatility. At minimum:
- run an initial qualification sample before enabling a primary source;
- run recurring representative checks;
- run targeted checks after provider schema changes, unusual values, sharp feed changes, or material source discrepancies;
- expire control status when the configured review window elapses;
- increase checking or suspend the affected scope when discrepancies exceed its predeclared tolerance.

Do not invent a universal pass-rate threshold. Set and document thresholds per field group after a measured pilot. Keep the raw audit denominators so rates are reproducible.

## Required implementation changes

1. Introduce explicit primary/control roles in the source registry; reject a control source whose upstream owner matches the primary source owner.
2. Add an append-only quality-control audit ledger and a rights scope for control/quality validation. Human rights review remains mandatory; migrations must never create approvals.
3. Change verified views/RPCs to expose the primary observation and its current quality-control state. Remove per-row `independent_owner_count >= 2` as the universal eligibility predicate.
4. Update `verified_data.py`, `verified_history.py`, and `prediction_gate.py` to validate primary provenance plus current passing control status, rather than requiring two corroborating owners on every row.
5. Keep strict point-in-time rules, canonical identity checks, complete last-20 samples, sport-specific statistics, and event-specific pre-kickoff checks unchanged.
6. Update the archive contract so a prediction snapshot records the actual primary data sources and the relevant control-audit IDs/policy version. Do not require two sources in every prediction payload merely to satisfy the old rule.
7. Rewrite tests to prove: one approved primary plus current passing independent control can pass; same-owner/mirror controls fail; missing, stale, failed, or rights-unapproved control blocks; primary rights failure blocks; post-kickoff data blocks; raw/unverified fallback remains impossible.
8. Preserve the old records and migrations for auditability. Implement through new forward-only migrations; do not edit already-applied migration history or apply changes to live Supabase during code work.

## Rollout gates

- No source is enabled until an authorized reviewer records the required rights decisions.
- No primary/control pair is accepted until upstream-owner independence is evidenced.
- No source is promoted based on a passing unit test alone; a real sample audit and documented quality report are required.
- Run all repository tests and CI on the isolated branch.
- Keep PR draft and live betting disabled until source rights, real data coverage, calibration, walk-forward backtesting, and paper-trading gates pass.


## QC pass criteria recorded in the audit ledger

Each audit policy version must declare two scope-specific values:
- `min_sample_size`: the minimum number of records required for that sport, competition, field group, and source scope;
- `max_discrepancy_rate`: the maximum permitted discrepancy fraction for that same scope.

A QC audit may be marked `pass` only when the observed sample meets the configured minimum, its discrepancy rate is at or below the configured maximum, and unresolved material discrepancies equal zero. The database and Python prediction gate both enforce these conditions. Threshold values are not hard-coded globally; they must be justified by the measured pilot and retained with the immutable audit record.


## Scoped source-role assignments

The source registry's descriptive `source_role` flag is not, by itself, sufficient to establish which provider is active for a given data stream. A separate `mfq.source_role_assignments` ledger binds the role to sport, competition scope, field group and validity interval. Overlapping assignments are rejected, including wildcard-versus-specific competition overlap. This enforces at most one active Primary and one active Control for each scoped stream, while allowing different sports, competitions and field groups to use different providers.

Assignment records are immutable. A one-way append-only closure event ends an assignment so a replacement can begin without rewriting history. Assignment creation rechecks the current rights decision and upstream owner. New participant-history and event-fact feature rows are accepted only from the currently assigned Primary with the same current rights-review record. QC audit creation requires both assigned sources to cover the full audit scope. No migration inserts an assignment, changes a source role, or grants rights.


## Final terminology (user-approved)

Match-Factor uses **one data source plus one control check** for each scoped stream. The Primary is the sole source of feature records. The Control is an independent quality-control check only: it audits accuracy, completeness, provenance and material discrepancies, and is never ingested as a second feature feed or counted as a second model-data source. A failed, expired or materially discrepant control audit blocks the affected scope until a passing replacement audit is recorded.


## Quarantine and latest-audit rule

A QC failure, warning or unresolved material discrepancy opens an append-only quarantine event for the affected Primary/Control scope. A later passing QC audit with zero unresolved material discrepancies appends a resolution event; the original event is never edited or deleted. Verified views and as-of RPCs select the latest applicable audit first and only then test status, expiry, rights and active assignments. They must never fall back to an older passing audit when a newer warning, failure, expired audit or invalid Control supersedes it. Archive validation applies the same latest-audit rule at the prediction cutoff.
