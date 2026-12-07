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
| `mfq.verified_research_facts` | 294 | exactly 2 for every row |
| `mfq.verified_score_history` | 0 after the corrective rebuild | n/a — no independently matched team-perspective entity pairs yet |
| `mfq.verified_entity_match_history` | 0 | n/a |
| `mfq.verified_entity_match_history_1plus1` | 0 until a second entity-history owner is ingested | n/a |

Verified facts require exactly two distinct mapped upstream owners: one primary plus one independent control, with exact agreement across grouped fields. A third source is neither required nor counted. The earlier three-owner statement in this report was incorrect and is superseded by this document.

The former 588-row `verified_score_history` projection was not sufficiently verified at team-entity level: event-level OpenFootball/OpenLigaDB score agreement does not prove which score belongs to the home or away team in each entity row. The corrective view now requires exactly two independent entity-history records to agree on the same team's score and result. Until a second owner supplies those entity-level rows, `verified_score_history` must remain empty. The old 588 rows are not a valid team-form baseline.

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

A `cross_checked` label alone is not sufficient proof of the required 1+1 pair. The canonical event/entity keys, source-owner mappings, independent upstream lineage and exact field agreement must be checked. The database gate is exactly two independent upstream owners, not a three-owner threshold and not an open-ended minimum.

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

## Last-20 coverage audit — raw rows are not verified windows

The raw history table contains **32,778 rows**. A diagnostic count of entities with at least 20 raw scored events (not eligible for predictions) is:

| Direction | Raw entities with 20+ scored events | Verified 20+ coverage |
|---|---:|---|
| NHL | 64 teams | 0 |
| NBA | 30 teams | 0 |
| KHL | 22 teams | 0 |
| Football | 110 teams | 18 Bundesliga teams in 2025/2026 only; not current-season form |
| Tennis | 0 players | 0 |
| American football | 32 NFL teams; 26 NCAA teams | 0 current 20-game windows and 0 eligible NFL 1+1 event groups after restricted sources were disabled |
| Volleyball | 0 teams | 0 |
| MLB | 30 teams | 0; canonical event keys are missing |

The 4,846 volleyball match-result observations and 332 team-season aggregates originate from a single 2019 UW-Madison dataset with no mapped per-match upstream owner. They are not independent 1+1 evidence and are not current coverage. MLB's 1,528 raw rows lack canonical event keys, preventing event-level corroboration.

## Remaining engineering gaps

1. The raw history contains 32,778 rows. The event-level `verified_research_facts` view has 294 exact 1+1 groups, all in FOOTBALL. NHL, NBA, KHL, TENNIS, AMERICAN_FOOTBALL (NFL + NCAA), VOLLEYBALL and MLB currently have zero verified event-fact groups. The team-perspective `verified_score_history` and `verified_entity_match_history_1plus1` views remain empty because a second independent entity-history source is not yet ingested. The former 588-row score projection was removed as unsafe.
2. PR #76 adds a read-only /api/research/last20 path that consumes `verified_score_history` separately from raw entity history. Under the corrected view it will return no team-form rows until the exact 1+1 entity-level pair exists; raw rows remain excluded. Every row remains prediction_eligible=false. The change is on the PR branch, not deployed.
3. Current-season 2026/2027 football results are not present in the verified score view. The 2025/2026 baseline must not be presented as the latest current-season form.
4. Seven directions have no 20+ verified history at all. Football has a 20+ verified sample only for 18 teams in the stale 2025/2026 Bundesliga dataset; none of the eight directions has a complete current-season 2026/2027 verified last-20 window.
5. mfq.predictions, mfq.odds_snapshots and mfq.settlements are empty; mfq.bet_journal has one WATCHLIST row. No calibrated probabilities, ROI or performance claims can be made.

## Rights and ingestion safeguards

On 2026-12-07, the production source registry was corrected to disable restricted feeds marked enabled: Sportsleader Data Releases, the Sportsleader hosted MCP endpoint, MoneyPuck, NHL.com Stats, NHL EDGE, KHL Webcaster, KHL.ru, MLB Official Stats, MLB Statcast/Baseball Savant, NCAA.com Football Scoreboard and NFL Official Schedule & Stats. NBA.com statistics/recaps/injury sources, BallDontLie and FIVB VIS were already disabled. The PR branch now requires separate explicit rights-clearance flags before automated Sportsleader/ESPN, NHL.com, NBA.com, KHL Webcaster or FIVB VIS calls. These safeguards do not grant rights; written permission remains required.

## Eligibility decision

Keep the global fail-closed prediction gate in place until the specific event's required inputs are available from the verified 1+1 path, source lineage is accepted, the exact 20-match point-in-time window is complete (or its real shorter length is explicitly disclosed), and the feature/model integration tests pass.

This report supersedes the earlier 2026-12-07 QC wording that incorrectly required three independent owners.
