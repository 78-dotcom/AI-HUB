# Two-independent-source verification standard

## Mandatory threshold

Every individual fact used by a Match-Factor feature, model input, prediction,
backtest or published pick must be corroborated by **at least two genuinely
independent upstream source owners**.

Two URLs, APIs, source IDs or brands do not automatically mean two independent
sources. Mirrors, aggregators, licensed feeds and APIs that repackage or derive
from the same underlying provider count as one owner group. Ownership and
upstream provenance must be reviewed before a source can count.

## Fact-level requirements

Each observation must retain canonical event identity, canonical fact identity,
exact value and fact type, source name and direct URL, reviewed owner group,
timezone-aware UTC collection timestamp and original snapshot provenance where
available.

Both independent owners must agree on the same canonical fact, event identity
and relevant metadata. Any disagreement, ambiguous identity, missing
provenance, stale snapshot or unresolved conflict blocks verification. There
is no majority-vote override.

## Audit outcomes

- `verified_2plus`: at least two distinct reviewed upstream owner groups agree.
- `unverified`: fewer than two independent owner groups corroborate the fact.
- `conflict`: source values or identity metadata disagree.

The audit utility must not permit a configured minimum below two. Missing or
unreviewed sources fail closed.

## Database and application enforcement

The Supabase views `mfq.verified_research_facts`,
`mfq.verified_entity_match_history`, and `mfq.verified_score_history` require
at least two distinct enabled `upstream_owner_id` values. The server-only
`public.mfq_verified_history` RPC reads the two-owner score view; execution
remains restricted to `service_role`. The Python adapter and participant
history builder independently reject rows with fewer than two distinct
owners and fewer than two distinct source names.

Verified views remain private to the server role. No raw-table, SQLite,
unverified, or legacy fallback is permitted. Every participant needs a separate
last-20 sample; a partial sample remains incomplete and cannot be silently
filled from unverified data. Event time and collection time must both be
strictly before the target event date.

## OpenLigaDB / OpenFootball pilot

OpenLigaDB and OpenFootball are currently two reviewed owner groups. Their
294 exact-score overlaps have two independent owners and can qualify as
candidate verified final-score facts where the canonical event identity and
full-time score agree and both sources remain enabled. The derived 588
team-event rows are score-only; they do not verify xG, shots, lineups, player
statistics or odds.

The 12 OpenLigaDB results without an OpenFootball score remain unverified.
Do not infer a result from a league table or fill missing scores from a third
party without its own ownership and provenance review.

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
audited fact passed the two-owner gate. Exit code 2 means at least one fact is
unverified or conflicting. Unknown source names and malformed provenance are
rejected.
