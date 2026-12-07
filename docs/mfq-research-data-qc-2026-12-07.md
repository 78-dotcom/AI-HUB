# Match-Factor research data quality audit — 2026-12-07

## Executive result

The production database is reachable and the protected read RPC passes startup smoke for all eight directions. **No sport currently has a verified, prediction-eligible last-20 sample.** This is the correct fail-closed result: the three-independent-owner rule and source-rights requirements are enforced, and the system does not downgrade to 1+1 when coverage is insufficient.

## Production inventory

| Object | Stored rows | Current interpretation |
|---|---:|---|
| `mfq.research_observations` | 7,223 | Raw observations; not verified facts |
| `mfq.entity_match_history` | 32,778 | Raw entity history; not verified history |
| `mfq.verified_research_facts` | 0 | Three-owner view |
| `mfq.verified_entity_match_history_3source` | 0 | Three-owner entity history |
| `mfq.verified_score_history` | 0 | Three-owner team-perspective score history |
| `mfq.predictions` | 0 | No archived predictions |
| `mfq.odds_snapshots` | 0 | No archived odds snapshots |
| `mfq.settlements` | 0 | No archived settlements |

The former 294 fact groups and 588 score rows had only two upstream owners (OpenFootball and OpenLigaDB). They are not verified under the active policy and are now excluded from all verified views. The previous 1+1 policy proposal is rejected; see `research/match-factor-quantum/REJECTED_1PLUS1_SOURCE_POLICY_PROPOSAL_2026-12-07.md`.

## Rights-filtered source coverage

The source registry contains 108 records:
- 4 enabled records, all rights-cleared.
- Those four rows represent only 3 distinct owners: OpenFootball, OpenLigaDB and Retrosheet.
- 104 records are disabled pending rights, credentials or provenance review.
- CFBD and AcesAPI terms have been reviewed for commercial derived analysis, but both remain disabled until a server-side key and adapter/lineage checks are complete.
- SportAPI.ai is registered as a disabled candidate with no owner mapping.

Raw rows from disabled sources are retained for audit but are filtered out of the protected research RPC and verification views.

### Current rights-cleared raw coverage

| Direction | Observations | Entity-history rows | Distinct active owners | Latest entity-history date |
|---|---:|---:|---:|---|
| Football | 1,091 | 7,206 | 1 | 2026-09-20 |
| MLB | 1 | 0 | 1 | — |
| NHL | 0 | 0 | 0 | — |
| NBA | 0 | 0 | 0 | — |
| KHL | 0 | 0 | 0 | — |
| Tennis | 0 | 0 | 0 | — |
| NFL/NCAA | 0 | 0 | 0 | — |
| Volleyball | 0 | 0 | 0 | — |

Football observations span three source IDs but only two distinct upstream owners. The 7,206 football entity-history rows come from one owner. Neither set can satisfy three-source corroboration. The MLB observation is insufficient for a match-history window.

## Active verification and archive rules

- Facts, verified score history, verified entity history and settlements require exactly three distinct upstream owner IDs.
- The source records must be enabled, rights-cleared for the intended use, rights-reviewed, owner-mapped, host-matched and collected before the point-in-time cutoff.
- Required event/entity/result fields must agree exactly across the three owners.
- Odds snapshots require one quote source; odds are market observations, not factual corroboration.
- Prediction archival is disabled until calibration is independently audited and approved.
- A row that lacks three owners remains raw/unverified and cannot be used to form last-20 features for betting predictions.

Migration `20261207093816` originally established the three-owner views, but later applied migrations `20261207100047` and `20261207100459` temporarily reverted to 1+1 and removed the three-source view. Forward reconciliation `20261207101556_mfq_archive_three_owner_policy_reconcile_20261207.sql` has now recreated the three-source views and restored the read/archive RPCs. The source-rights lockdown is `20261207094617_mfq_disable_unlicensed_sources_20261207.sql`; the disabled SportAPI candidate registration is `20261207095534_mfq_register_sportapi_candidate_disabled_20261207.sql`.

## Service and RPC checks

- Render `mfq-quantum-lab` is live.
- Protected RPC startup smoke passes for all eight directions.
- All eight responses report `prediction_eligible=false`.
- Football returns 1,091 eligible raw observations and 7,206 rights-cleared entity-history rows; verified score/entity counts remain zero.
- MLB returns one rights-cleared observation and no entity-history sample.
- The deployed `/api/research/last20` endpoint builds only from three-source verified rows and always returns `prediction_eligible=false` until the complete model/calibration gate exists.
- Legacy NHL read routes require separate enablement and written-rights flags. SportAPI.ai requires provider enablement and documented rights flags. All are false by default.
- Render root health probe `HEAD /` returns HTTP 200.

## Security and integrity

- Raw tables remain protected by RLS. The four research tables with an `anon` SELECT policy require `mfq_archive_request_authorized()`; an invalid key sees zero rows.
- Client write access is not granted.
- Supabase security advisor: no WARN/ERROR findings.
- Performance advisor: no missing foreign-key index after adding `idx_mfq_odds_snapshots_source_id`; remaining unused-index notices are informational.
- The legacy two-owner entity-history view is not exposed to `anon`.

## Remaining blockers

1. Obtain three genuinely independent, rights-cleared upstream owners for each sport.
2. Ingest current-season history and reach 20 completed matches per team/player, with point-in-time provenance.
3. Add verified opponent-strength, lineup/injury/goalie, player/team metrics and schedule context where the sport requires them.
4. Complete calibrated probabilities, market-specific backtests, and out-of-sample validation.
5. Activate the scheduled eight-direction workflow only after it is merged to the repository's default branch and its provider rights are approved.

Until those blockers are resolved, the system must return no bet rather than lower the evidence threshold or manufacture missing history.
