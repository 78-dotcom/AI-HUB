# Match-Factor source and control verification standard

## Binding rule

Match-Factor uses **one data source plus one independent control check** for each sport / competition / field-group / validity scope.

- **Primary** is the sole source of feature records used by the model for that scope.
- **Control** is an independent quality-control check. It audits a defined sample or scope for accuracy, completeness, identity, provenance, timestamps and material discrepancies.
- Control observations are audit evidence only. They are never ingested as a second feature feed, never merged into model features, and never counted as a second data provider.
- No third source is required or to be sought.

## Independence

Primary and Control must have genuinely different upstream owners and distinct data/correction lineage. Different URLs, domains, APIs, brands or mirrors do not establish independence. Record the upstream owner, original publisher, field/event provenance and correction path for both roles.

A provider that republishes or derives from the Primary's same upstream feed cannot serve as its independent Control for the overlapping fields.

## Rights

Primary requires explicit, evidence-backed rights for collection, storage, model training, prediction generation, public output and commercial use.

Control requires explicit rights for collection and quality validation. Control does not need model-training, prediction-generation, public-output or commercial-use rights for its own data, because its data is not a feature feed.

No rights are inferred from public availability, a free API tier, an owner mapping or an enabled flag. Unreviewed sources remain ineligible.

## QC process

Each QC audit records the Primary and Control IDs and owners, sport, competition scope, field group, audit period, sample size, matched records, discrepancy count, unresolved material discrepancies, field-specific thresholds, policy version, check timestamp and expiry.

- A passing audit must meet the field-specific sample and discrepancy thresholds.
- A failed, warning, expired or materially unresolved audit does not qualify the affected scope.
- Material disagreement sends the affected record or stratum to quarantine until resolved and re-audited.
- No majority vote, silent source substitution or automatic promotion is permitted.

The Control is a QC role, not a second feature provider. The audit sample may be scoped and does not imply that every feature row must be duplicated in the Control feed.

## Point-in-time and model admission

Every Primary feature record must have a trustworthy as-of timestamp before the target event. The applicable passing QC audit must already exist and remain valid at the prediction cutoff. Later audits or corrections cannot leak backward into historical backtests.

A participant still needs its own 20 most recent completed eligible matches and all sport-specific required metrics. The 20-match rule is independent of the source-role rule. If history, rights, assignment or QC evidence is incomplete, the model gate fails closed.

## Database enforcement

The intended database contract is enforced by the ordered pending migrations in PR #52:

- scoped append-only Primary and Control assignments;
- current rights checks at assignment and ingestion;
- feature ingestion restricted to the assigned Primary;
- QC audits tied to the assigned independent Control;
- verified views and as-of RPCs restricted to rows with active scoped assignments and passing QC;
- archive writes require Primary feature-source references and QC audit references, without recording Control as a feature source.

The live database is not changed until the full migration sequence is separately approved and deployed.
