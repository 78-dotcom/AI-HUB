# Three-independent-source verification standard

## Mandatory threshold

Every individual fact used by a Match-Factor feature, model input, prediction,
backtest or published pick must be corroborated by **at least three genuinely
independent upstream source owners**.

Three URLs, APIs, source IDs, brands or mirrors do not automatically mean three
independent sources. Sources that repackage, mirror, license or derive from the
same underlying provider count as one owner group. Ownership and upstream
provenance must be reviewed and recorded before a source can count.

## Fact-level requirements

Each source observation must retain:
- canonical event identity and canonical fact identity;
- exact value and fact type;
- source name and direct source URL;
- reviewed upstream owner group;
- timezone-aware UTC collection timestamp;
- original payload/snapshot provenance where available.

All three or more independent owners must agree on the same canonical fact,
event identity and relevant metadata. Any disagreement, ambiguous identity,
missing provenance, stale source snapshot or unresolved conflict blocks
verification. There is no majority-vote override.

## Audit outcomes

- `verified_3plus`: at least three distinct reviewed upstream owner groups
  agree on the exact fact and all required identity fields.
- `unverified`: fewer than three independent owner groups corroborate it.
- `conflict`: source values or identity metadata disagree.

The audit utility must not permit a configured minimum below three. Missing or
unreviewed sources fail closed.

## Database and application enforcement

The Supabase views `mfq.verified_research_facts`,
`mfq.verified_entity_match_history`, and `mfq.verified_score_history` require
at least three distinct enabled `upstream_owner_id` values. The server-only
`public.mfq_verified_history` RPC reads the three-owner score view; its
execution remains restricted to `service_role`. The Python adapter and
participant-history builder independently reject rows with fewer than three
distinct owners and fewer than three distinct source names.

Verified views remain private to the server role. No raw-table, SQLite,
unverified, or legacy fallback is permitted. Every participant needs a separate
last-20 sample; a partial sample remains incomplete and cannot be silently
filled from unverified data. Event time and collection time must both be
strictly before the target event date.

## OpenLigaDB / OpenFootball pilot

OpenLigaDB and OpenFootball are currently two reviewed owner groups. Their
294 exact-score overlaps are useful candidate corroborations, but **two sources
do not satisfy the required threshold of three**. The 294 facts and the 588
derived team-event rows are therefore excluded from all verified views after
migration `20261204234014_mfq_require_three_independent_source_owners`.

A third genuinely independent source must independently support the same
match identity and full-time score before any of these facts can qualify.
A league or club result page may be evaluated as a candidate, but it counts
only after its ownership, provenance, reuse of upstream feeds, rights and
exact match-level evidence are reviewed. Do not assume a third website is
independent based on its domain or branding.

## Current verified baseline

After applying the three-owner gate:
- verified research facts: **0**;
- verified participant-history rows: **0**;
- verified score-history rows: **0**.

This is the correct fail-closed result for the currently available evidence.
The pilot data is retained as candidate evidence; it is not deleted or
misrepresented as verified. No live betting, model input or historical
backtest may use it until three independent owners corroborate each fact.

## Rights and provenance

Data access does not imply a licence for automated collection, storage,
training, betting-related analysis, redistribution or commercial use. Each
source requires a separate rights review for the actual intended use.
A source with unclear terms, missing row-level provenance, or a prohibited use
must remain disabled regardless of how many other sources agree.

## Tool

Run:
`python research/match-factor-quantum/source_audit.py --csv observations.csv --registry source_ownership.json --output audit.json`

CSV columns:
`event_key,fact_key,fact_value,source_name,source_url,retrieved_at_utc`

The JSON registry maps exact source names to reviewed owner-group IDs. Aliases
under one publisher must map to the same owner-group ID. Exit code 0 means every
audited fact passed the three-owner gate. Exit code 2 means at least one fact
is unverified or conflicting. Unknown source names and malformed provenance
are rejected.
