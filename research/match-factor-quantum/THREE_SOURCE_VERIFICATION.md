# Three-independent-source verification standard

## Mandatory threshold

Every individual fact used by a Match-Factor feature, model input, prediction,
backtest or published pick must be corroborated by **at least three genuinely
independent upstream owner groups**.

Three URLs, APIs, source IDs or brands do not automatically mean three
independent sources. Mirrors, aggregators, licensed feeds and APIs that
repackage or derive from the same underlying provider count as one owner group.
Ownership and upstream provenance must be reviewed before a source can count.

## Fact-level requirements

Each observation must retain canonical event identity, canonical fact identity,
exact value and fact type, source name and direct URL, reviewed owner group,
timezone-aware UTC collection timestamp and original snapshot provenance where
available.

All three owners must agree on the same canonical fact, event identity and
relevant metadata. Any disagreement, ambiguous identity, missing provenance,
stale snapshot or unresolved conflict blocks verification. There is no
majority-vote override.

## Audit outcomes

- `verified_3plus`: at least three distinct reviewed upstream owner groups agree.
- `unverified`: fewer than three independent owner groups corroborate the fact.
- `conflict`: source values or identity metadata disagree.

The audit utility must not permit a configured minimum below three. Missing or
unreviewed sources fail closed.

## Database and application enforcement

The Supabase views `mfq.verified_research_facts`,
`mfq.verified_entity_match_history`, and `mfq.verified_score_history` require
at least three distinct enabled `upstream_owner_id` values. The server-only
`public.mfq_verified_history` RPC reads the three-owner score view; execution
remains restricted to `service_role`. The Python adapter and participant
history builder independently reject rows with fewer than three distinct
owners and fewer than three distinct source names.

Verified views remain private to the server role. No raw-table, SQLite,
unverified, or legacy fallback is permitted. Every participant needs a separate
last-20 sample; a partial sample remains incomplete and cannot be silently
filled from unverified data. Event time and collection time must both be
strictly before the target event date. A full sample can still be stale; stale
history is not prediction-ready.

## Current Bundesliga evidence

- OpenLigaDB and OpenFootball provide 294 exact 2025/26 Bundesliga score overlaps. Those observations have **two owners only** and remain excluded from verified views unless a third independent owner corroborates the exact fact.
- A Wikipedia 2025/26 Borussia Mönchengladbach season table (revision 1360431319, CC BY-SA 4.0, match rows cite Kicker) was compared row by row. Of 34 listed matches, 29 overlap OpenFootball canonical events and all 29 scores agree with OpenFootball and OpenLigaDB; zero conflicts. Five page rows have no OpenFootball canonical event and were not promoted.
- The 29 three-owner facts produce 58 score-only team-event rows. The remaining 265 two-owner facts remain unverified. These 29 facts are from 2025/26, latest match 2026-05-16, and the third-owner observations were timestamped 2026-12-04 23:50:32 UTC; they are stale for current form and cannot be used for backtests with target dates at or before that cutoff.
- The 2026/27 OpenLigaDB pilot found 100 completed fixtures. OpenFootball had 33 full-time scores, all 33 matching; 66 completed results lack a second score source and one completed fixture identity is unmatched. No current-season rows were promoted.

## Rights and provenance

Data access does not imply a licence for automated collection, storage,
training, betting-related analysis, redistribution or commercial use. Each
source requires a separate rights review for the actual intended use.
A source with unclear terms, missing row-level provenance, or a prohibited use
must remain disabled regardless of how many other sources agree.

Wikipedia content is licensed CC BY-SA 4.0. Preserve attribution and share-alike
obligations for any derived database; do not copy article prose, logos or images.
Only score/date/team facts from cited match rows were used in the pilot.

## Tool

Run:
`python research/match-factor-quantum/source_audit.py --csv observations.csv --registry source_ownership.json --output audit.json`

CSV columns:
`event_key,fact_key,fact_value,source_name,source_url,retrieved_at_utc`

The JSON registry maps exact source names to reviewed owner-group IDs. Aliases
under one publisher must map to the same owner-group ID. Exit code 0 means every
audited fact passed the three-owner gate. Exit code 2 means at least one fact is
unverified or conflicting. Unknown source names and malformed provenance are
rejected.
