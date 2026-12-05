# Current Match-Factor verification standard: two independent owners

This is the authoritative policy for every individual fact used in a Match-Factor
feature, model input, prediction, backtest or published pick.

## Minimum threshold

A fact must be corroborated by **at least two genuinely independent upstream
owner groups**. A third source is not required and should not be sought solely
to satisfy an obsolete threshold.

Two URLs, APIs, source IDs or brands do not automatically mean two independent
sources. Mirrors, aggregators, licensed feeds and APIs that repackage or derive
from the same underlying provider count as one owner group. Ownership and
upstream provenance must be reviewed before a source can count.

## Fact-level requirements

Each observation retains canonical event and fact identity, exact value and
fact type, source name and direct URL, reviewed owner group, timezone-aware UTC
collection timestamp and original snapshot provenance where available.

Both owners must agree on the same canonical fact, event identity and relevant
metadata. Any disagreement, ambiguous identity, missing provenance, stale
snapshot or unresolved conflict blocks verification. There is no
majority-vote override.

## Audit outcomes

- `verified_2plus`: at least two distinct reviewed upstream owner groups agree.
- `unverified`: fewer than two independent owner groups corroborate the fact.
- `conflict`: source values or identity metadata disagree.

The audit utility enforces exactly two as the fixed minimum; it has no option
to raise the threshold to three or lower it to one. Missing or unreviewed
sources fail closed.

## Database and application enforcement

The Supabase views `mfq.verified_research_facts`,
`mfq.verified_entity_match_history`, and `mfq.verified_score_history` require
at least two distinct upstream owners **and** source-specific rights approval
for collection, storage, model training, prediction generation, public output
and commercial use. They join `mfq.prediction_eligible_sources`; an enabled
flag or owner mapping alone is never sufficient. See [SOURCE_RIGHTS.md](SOURCE_RIGHTS.md). The server-only RPCs
remain restricted to `service_role`. The Python adapter and participant
history builder independently reject rows with fewer than two distinct owners
or fewer than two distinct corroborating source names.

Verified views remain private to the server role. No raw-table, SQLite,
unverified, or legacy fallback is permitted. Every participant needs a separate
last-20 sample; a partial sample remains incomplete and cannot be silently
filled from unverified data. Event time and collection time must both be
strictly before the target event date. A full sample can still be stale; stale
history is not prediction-ready.

## Source quality and licensing

Two independent sources are sufficient for verification, but source rights,
upstream provenance, identity quality, freshness and agreement remain
mandatory. A source with unclear terms, missing row-level provenance or a
prohibited use must remain disabled regardless of how many other sources agree.
No third source is required merely to raise the count.

## Audit command

`python research/match-factor-quantum/source_audit.py --csv observations.csv --registry source_ownership.json --rights-registry source_rights.json --output audit.json`

CSV columns:
`event_key,fact_key,fact_value,source_name,source_url,retrieved_at_utc`

The owner JSON maps exact source names to reviewed owner-group IDs. A separate
rights JSON maps each source to an explicit approved/restricted/rejected review,
permitted scopes, timestamp, reviewer and HTTPS evidence URL. Missing rights
records or required scopes are excluded from corroboration. Aliases under one
publisher must map to the same owner-group ID. Exit code 0 means every audited
fact passed both the two-owner and rights gates. Exit code 2 means at least one fact is
unverified or conflicting. Unknown source names and malformed provenance are
rejected.
