# Match-Factor research data QC — 2026-12-07 (corrected)

## Historical verification rule

The historical-data acceptance rule is **one verified primary source plus one independent control source** for the same canonical event/fact.

- The primary source supplies the record.
- The independent control source checks the same event, date, participants and relevant result/fact.
- Exact agreement on the fields required for that record permits the record to enter the verified historical view.
- Any disagreement, ambiguous event match, missing provenance, or unresolved source dependency keeps the record out of the verified view and sends it to quarantine/manual review.
- A third source is **not required**.

Source independence is based on upstream ownership and field-level lineage, not on the number of URLs, brands, wrappers or mirrors. Two products from one upstream owner count as one source.

## Current Supabase state

The protected research RPC is live on Render service `mfq-quantum-lab`. Returned bundles remain explicitly `prediction_eligible=false`.

| Direction | Research observations | Entity history rows |
|---|---:|---:|
| NHL | 241 | 11,236 |
| NBA | 92 | 9,679 |
| KHL | 37 | 835 |
| Football | 1,387 | 7,248 |
| Tennis | 35 | 10 |
| American football (NFL + NCAA) | 81 | 2,190 |
| Volleyball | 5,200 | 52 |
| MLB | 35 | 1,528 |

These are accessible research records, not all verified prediction inputs.

## Verified views — live counts

Read directly from Supabase on 2026-12-07:

| View | Rows | Independent owner count |
|---|---:|---:|
| `mfq.verified_research_facts` | 294 | 2 for every row |
| `mfq.verified_score_history` | 588 | 2 for every row |
| `mfq.verified_entity_match_history` | 0 | n/a |

The definitions of `verified_research_facts` and `verified_entity_match_history` already use a minimum of two distinct mapped upstream owners and require exact agreement across their grouped fields. The earlier three-owner statement in this report was incorrect and is superseded by this document.

`verified_score_history` currently contains only the football final-score projection derived from the verified facts view; its output explicitly marks xG, shots, player metrics and lineups as unavailable/unverified. It must not be interpreted as a complete team match-history feed.

## Raw history quality labels

Current `mfq.entity_match_history` labels by sport (live query):

| Sport | Total rows | cross_checked | single_source | confirmed |
|---|---:|---:|---:|---:|
| FOOTBALL | 7,248 | 52 | 7,196 | 0 |
| KHL | 835 | 26 | 809 | 0 |
| MLB | 1,528 | 122 | 1,406 | 0 |
| NBA | 9,679 | 94 | 9,585 | 0 |
| NCAA_FOOTBALL | 689 | 28 | 661 | 0 |
| NFL | 1,501 | 2 | 1,499 | 0 |
| NHL | 11,236 | 82 | 11,154 | 0 |
| TENNIS | 10 | 10 | 0 | 0 |
| VOLLEYBALL | 52 | 52 | 0 | 0 |

A `cross_checked` label alone is not sufficient proof of the required 1+1 pair. The canonical event/entity keys, source-owner mappings, independent upstream lineage and exact field agreement must be checked. Conversely, the two-owner verified views are the relevant database gate, not a three-owner threshold.

## Source lineage controls

- NHL.com Stats and NHL EDGE are one NHL owner group.
- NBA.com Stats, official recaps and the official injury report are one NBA owner group.
- KHL.ru and the KHL Webcaster API are one KHL owner group.
- MLB.com Stats and Baseball Savant / Statcast are one MLB owner group.
- FIVB VIS and Volleyball World official schedule are one FIVB owner group.
- OpenFootball and OpenLigaDB are separate projects/owners; OpenLigaDB is a community-maintained secondary source and requires exact-match checking.
- Flashscore/Livesport and Sofascore have variable upstream feeds and are manual cross-check candidates only unless field-level lineage and reuse rights are established.
- ESPN-origin exports/wrappers remain one upstream owner group.

Owner registration does not itself grant automated collection or redistribution rights. Keep restricted or unclear feeds disabled for automated ingestion until the relevant terms are reviewed. Manual verification and automated bulk ingestion are separate decisions.

## Remaining engineering gaps

1. The raw history currently has 25,155 rows, but only 588 score-history rows and 294 research facts are exposed through the verified views; verified entity-match history is empty.
2. The current read-only research adapter deliberately returns raw research rows as `research_only_unverified` and `prediction_eligible=false`. It does not yet bridge verified 1+1 rows into the model feature pipeline.
3. The last-20 feature implementation is not yet integrated into the quantum lab prediction path. A 20-row window must be built only from verified records and must enforce strict pre-event cutoff.
4. Coverage remains materially incomplete for tennis and volleyball, and some player/team entity windows do not yet contain 20 verified completed matches.
5. Prediction, odds snapshot and settlement tables are not populated; no performance claim or calibrated probability should be made from the current database state.

## Eligibility decision

Keep the global fail-closed prediction gate in place until the specific event's required inputs are available from the verified 1+1 path, source lineage is accepted, the exact 20-match point-in-time window is complete (or its real shorter length is explicitly disclosed), and the feature/model integration tests pass.

This report supersedes the earlier 2026-12-07 QC wording that incorrectly required three independent owners.
