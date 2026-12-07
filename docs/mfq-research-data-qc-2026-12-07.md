# Match-Factor research data quality audit — 2026-12-07

## Executive result

The production database and protected archive RPC are reachable. The mandatory evidence contract is now **exactly one primary source plus exactly one independent control source** for every fact in all eight directions. That means exactly two source records from two distinct upstream owners; a third source is neither required nor counted. Candidate-source lists are pools of options, not instructions to collect every listed source.

The system remains fail-closed. **No direction currently has a verified, prediction-eligible last-20 team/player sample.** This is expected because the verified event facts do not yet have matching team-perspective entity-history pairs, and there is no enabled, rights-cleared odds-source pair.

## Production inventory

| Object | Stored rows | Current interpretation |
|---|---:|---|
| `mfq.research_observations` | 7,223 | Raw observations; not all are rights-cleared |
| `mfq.entity_match_history` | 32,778 | Raw entity history; not all is rights-cleared |
| `mfq.verified_research_facts` | 294 | Exact 1+1 event-level facts; all FOOTBALL |
| `mfq.verified_entity_match_history_1plus1` | 0 | No exact team/player-perspective 1+1 entity pairs yet |
| `mfq.verified_score_history` | 0 | No verified football team-perspective score rows |
| `mfq.predictions` | 0 | No archived predictions |
| `mfq.odds_snapshots` | 0 | No archived odds snapshots |
| `mfq.settlements` | 0 | No archived settlements |

The 294 event-level facts are valid under the current 1+1 policy. They are not sufficient to construct team last-20 features: the rights-cleared entity-history table has 7,206 FOOTBALL rows from only one upstream owner. The independent football control source currently contributes event-level observations, not matching entity-level rows.

## Rights-filtered source coverage

The source registry contains 108 source records. Four are enabled and rights-cleared, representing three distinct upstream owners:

- OpenFootball England Premier League 2025-26 Results — owner A.
- OpenFootball Public Domain Results and Fixtures — the same owner A; this is a second source record, not an independent owner.
- OpenLigaDB Community Match Results — owner B.
- Retrosheet MLB Historical Archive — owner C.

The other 104 records remain disabled pending rights, credentials, owner mapping or provenance review. Raw rows from disabled sources remain stored for audit but are excluded from verified views and protected research reads.

### Rights-cleared raw coverage

| Direction | Observations | Distinct source IDs | Independent owners | Entity-history rows | Latest rights-cleared entity date |
|---|---:|---:|---:|---:|---|
| Major football | 1,091 | 3 | 2 | 7,206 | 2026-09-20 |
| MLB | 1 | 1 | 1 | 0 | — |
| NHL | 0 | 0 | 0 | 0 | — |
| NBA | 0 | 0 | 0 | 0 | — |
| KHL | 0 | 0 | 0 | 0 | — |
| Tennis | 0 | 0 | 0 | 0 | — |
| American football (NFL + NCAA) | 0 | 0 | 0 | 0 | — |
| Volleyball | 0 | 0 | 0 | 0 | — |

The raw entity-history table contains rows for several other directions, but those rows come from disabled or non-rights-cleared sources and do not enter the protected verified views.

**Enabled odds sources:** 0 records and 0 independent owners. Therefore no odds-movement pair can currently pass the production registry gate.

## Active verification and archive rules

- Every verified fact requires exactly two source records, two distinct source IDs, two distinct upstream-owner IDs and two distinct owner-registry keys.
- Both sources must be enabled, rights-cleared for the intended use, rights-reviewed, owner-mapped, host-matched and collected no later than the point-in-time cutoff.
- Canonical event/entity keys and all required factual fields must agree exactly. Provider-specific match IDs are retained for audit but do not have to match across independent providers; the canonical event key is the shared event identity.
- Optional entity fields must either be present and equal in both records or absent in both. One-null/one-populated pairs are rejected.
- Tennis surface must be present in both records.
- Football team-perspective score history is built only from matching team-entity records. It does not infer a team's score orientation from event-level home/away scores; the reported W/D/L must also agree with the team-perspective score.
- Odds snapshots and settlements require the same exact 1+1 source pair. Odds snapshots persist both source records, and the bookmaker quote source must be one member of the pair.
- The six-factor evidence validator requires six separate exact 1+1 pairs, one per factor, and applies factor-specific source-type restrictions. The source registry resolves source IDs to actual owner IDs; caller-supplied owner IDs are compared with the registry result.
- Prediction archival remains disabled until calibration is independently audited and approved.

### Applied production migrations

- `20261207100047_mfq_global_exact_1plus1_source_policy` — initial global exact 1+1 reconciliation.
- `20261207110308_mfq_global_exact_1plus1_enforcement` — rebuilt verified views, protected reader and archive gate for exact 1+1; removed the obsolete three-source view.
- `20261207110916_mfq_tighten_exact_pair_field_agreement` — rejects one-null/one-populated optional values and enforces team score/result consistency.
- `20261207112139_mfq_validate_factor_source_types` — validates each six-factor evidence pair against its factor-specific source types.
- `20261207112308_mfq_allow_independent_community_controls` — permits registered, rights-cleared community sources as factual controls; odds movement remains restricted to odds sources.
- `20261207113502_mfq_correct_policy_provenance_note` — removes stale contradictory provenance text and records the user-confirmed exact 1+1 policy.
- `20261207114043_mfq_expose_verified_source_ids` — exposes exactly two corroborating source IDs in verified views.
- `20261207114511_mfq_expose_owner_keys_in_score_history` — exposes owner-registry keys through the team-score projection so the protected reader independently checks source IDs, owner IDs and owner-registry keys.
- `20261207115019_mfq_allow_source_specific_match_ids` — uses canonical event/entity keys for cross-source matching and retains provider-specific match IDs without requiring them to be equal.

The earlier `20261207101556` migration temporarily restored the rejected three-owner rule. It remains in migration history as an applied historical migration and is superseded by the forward migrations above. Applied migrations are not edited in place.

## Service and RPC checks

- Supabase archive health check: OK; append-only protection is true.
- Edge Function `mfq-archive`: ACTIVE, version 12.
- Exact 1+1 source validation accepts the registered OpenFootball + OpenLigaDB football pair.
- A rollback-only SQL regression inserted two synthetic team-perspective rows with different provider match IDs but identical canonical event/entity keys; both verified entity and score views returned the exact 1+1 pair with source IDs, owner keys and both provider match IDs. The transaction was rolled back and no fixture rows remain.
- Two OpenFootball feeds from the same upstream owner are rejected.
- A one-source payload and a three-record payload are rejected.
- A statistics/community pair is rejected for the odds-movement category.
- Protected research RPC reads the explicit `verified_entity_match_history_1plus1` view. The obsolete `verified_entity_match_history_3source` view is absent.
- All eight directions return no prediction-eligible last-20 sample.
- The service scoring and hybrid portfolio layers accept all eight directions. Rights-gated normalized CSV ingestion now accepts all eight directions; each import remains raw/unverified until its independent control pair is registered and agrees. Conditional probability models currently exist for five directions only: NHL, KHL, football, NBA and tennis. NFL, volleyball and MLB probability generation remains disabled until sport-specific models and out-of-sample calibration exist.
- Render service `mfq-quantum-lab` (`srv-dc83i168bjmc73dbimf0`) was checked in the connected workspace: service is not suspended, its latest deployment is `live`, plan is Free, region Frankfurt, and `autoDeploy=yes` from branch `mfq-quantum-lab-service`. The live deployment is commit `b69a28020f956952ac451698d121f7010edd5185` (2026-12-07 11:20 UTC). This is still the pre-1+1-sync production commit; Draft PR #87 is not deployed. No Render environment variables, settings or deployments were changed. The separate repository Blueprint on `main` was not changed.

## Read-only revalidation: football fact-to-team-history bridge

A second read-only SQL pass found that the football team-history gap is an integration/projection gap, not a lack of a valid second source:

- `mfq.verified_research_facts` contains 294 `FOOTBALL/final_score_after_90` facts. Every row has exactly two source records, two source IDs, two distinct upstream owners and two owner-registry keys: OpenFootball + OpenLigaDB. No third source is used.
- All 294 canonical event keys overlap with the rights-cleared OpenFootball team-perspective history. This produces 588 team-perspective rows across 18 Bundesliga teams.
- The team-perspective rows carry `lineup_context.home_away`. Using that field (not the sorted team order in the canonical event key), the independent 1+1 final score was checked against the team's score string and W/D/L result: **588/588 score matches and 588/588 result matches**.
- A read-only last-20 simulation, with the point-in-time cutoff at 2026-12-07, returns exactly 20 rows per team for all 18 teams. Each of the 360 projected rows retains two source IDs, two owner IDs and two owner keys. Per-team source history has 29–34 matches in the 2025/26 Bundesliga season.
- The most recent match date in this slice is 2026-05-16. This is historical backtest material, **not current 2026/27 season form**.
- The OpenLigaDB staging table remains empty and immutable. No rows were inserted, no staging payload or provider match ID was fabricated, and no production view or table was changed by this read-only test.

### Required forward repair

Create a forward-only migration that extends `mfq.verified_score_history` with a derived projection from the already verified 1+1 event facts joined to the matching OpenFootball team-perspective rows. Preserve both source IDs, owner IDs, owner keys, source names, source URLs and the latest observation timestamp. Retain the OpenFootball team-perspective match ID where it exists; do not invent an OpenLigaDB provider match ID. Keep the existing exact-pair entity-history projection for other directions and future data. The projection must continue to enforce the same two-source/two-owner/two-owner-key gate and the point-in-time cutoff.

This bridge is not active in production yet: `verified_entity_match_history_1plus1` and `verified_score_history` remain at zero until the forward migration is generated, tested and reviewed. No prediction or current-season feature is enabled by this read-only proof.

## Remaining blockers

1. Ingest matching team-perspective entity-history records from one primary source and one independent control source for football.
2. Establish two enabled, rights-cleared independent source owners for each of the other seven directions.
3. Register and enable two independent odds sources; none are currently enabled.
4. Build current-season history and reach 20 completed matches per team/player with point-in-time source provenance.
5. Implement and calibrate probability distributions for NFL, volleyball and MLB before enabling those directions in probability-backed recommendations.
6. Complete market-specific backtests, calibration audit and independent release review.
7. Review and merge the two Draft pull requests before treating the code changes as part of the production release.
8. Verify Render service health, deployments, environment variables and logs after the correct workspace is confirmed.

Until the source and calibration blockers are resolved, the system must return no bet rather than lower the evidence threshold, trust a single source, or manufacture missing history.
