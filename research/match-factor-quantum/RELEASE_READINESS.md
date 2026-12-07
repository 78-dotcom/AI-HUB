# Match-Factor — release readiness register

Audit snapshot: 2026-12-07. This register reflects the current exact 1+1 evidence contract and the latest reviewed Production snapshot described in PR #76.

## Current release decision

**NOT READY FOR PRODUCTION BETTING OR PUBLIC PICKS.**

The project has a protected research path and exact 1+1 verification gates, but historical coverage is incomplete, the football team-history bridge is not yet applied, model calibration and market-specific backtests are incomplete, and no rights-cleared odds-source pair is enabled. Every research bundle remains `prediction_eligible=false`. The system must return NO BET rather than weaken evidence requirements.

## Mandatory evidence contract

1. Every verified fact requires exactly **one primary source + one independent control source**.
2. The pair must contain exactly two source records, two distinct upstream-owner IDs and two distinct registered owner keys.
3. The two records must agree on canonical event/entity identity and required factual fields. Rights, registered-host and point-in-time checks remain mandatory.
4. A third source is neither required nor counted. Candidate-source lists are pools, not collection requirements.
5. Single-source records may remain raw/unverified, but are excluded from verified history, training, backtests, settlement and prediction evidence.
6. Mirrors, aliases, republishers and multiple feeds from one upstream owner count as one owner.
7. Odds snapshots retain both source records; the bookmaker quote must belong to that pair. Prediction archival remains disabled pending independent calibration approval.

## Readiness by area

| Area | Current state | Remaining blocker |
|---|---|---|
| NHL | No verified event-fact or history rows. Official NHL automated collection remains rights-gated. | One rights-cleared primary/control pair, permitted collection/storage and current last-20 coverage. |
| NBA | No verified event-fact or history rows. NBA.com remains disabled pending written permission for commercial/betting use. | Rights-cleared primary/control pair and current last-20 coverage. NBA.com must not be silently enabled. |
| KHL | No verified event-fact or history rows. Webcaster adapter is fail-closed. | Documented automated/commercial rights and an independent rights-cleared pair. |
| Major football | 294 verified final-score event facts from OpenFootball + OpenLigaDB (exact 1+1). Production team-history projection is still empty pending the forward bridge migration. | Review/apply the event-fact-to-team-history bridge; then build current 2026/27 last-20 windows and expand verified fields. |
| Tennis | No verified event-fact or player-history rows. Non-commercial datasets are excluded; AcesAPI remains disabled pending credentials and source-level lineage. | Rights-cleared independent pair, player-level point-in-time history and surface/serve/return/availability data. |
| NFL/NCAA | No verified pair. CFBD is registered as rights-cleared but disabled pending server-side credentials/adapter; nflverse lineage must not be conflated with NFL official data. | Enable only after credential/adapter checks and register an independent control owner. |
| Volleyball | No verified pair. Candidate archives require row-level owner/rights checks; FIVB VIS remains permission-gated. | Rights-cleared pair and current-season match/player history. |
| MLB | Retrosheet is one enabled rights-cleared owner; no verified pair or entity-history rows. | Independent control source and current-season history. |
| Odds | No enabled rights-cleared odds-source pair; no odds snapshots archived. | Exactly two independent rights-cleared source records, timestamped prices and market/selection mapping. |
| Historical data | 32,778 raw entity-history rows and 7,223 raw observations are recorded in the audit snapshot; many rows belong to disabled sources. | Provenance/rights-cleared exact 1+1 coverage, canonical keys and complete point-in-time history. |
| Features | Last-20 feature builders enforce exact 1+1, cutoff and missingness. The protected research endpoint is not yet a production-ready prediction feed. | Deploy/verify the reviewed football bridge; connect complete last-20 history for all eight directions and sport-specific verified context. |
| Models | Poisson, NBA normal-score and tennis point-level prototypes exist. | Versioned calibration, uncertainty, opponent adjustment and walk-forward validation per sport/market. |
| Backtesting | Evaluation and leakage guards exist; no approved model/market backtest dataset is ready. | Genuine archived pre-match forecasts and odds, adequate out-of-sample samples and closing-line benchmarks. |
| Portfolio risk | Flat 1% stake policy and risk prototypes exist. | Verified correlation/exposure estimates, drawdown controls, settlement and stress tests. |
| Operations | Render research service and protected database components exist. | Verify the current deployed commit against the intended branch; recurring ingestion, monitoring, alerts, backups and recovery tests. |
| Release | PR #76 remains Draft. | Complete bridge migration review, rights/coverage gates, current-head CI, independent release review and paper-trading sign-off. |

## What is verified in Production

- Source registry: 108 records; 4 enabled and rights-cleared records representing 3 distinct upstream owners (OpenFootball, OpenLigaDB and Retrosheet). Two OpenFootball records are one owner.
- `mfq.verified_research_facts`: 294 rows, all FOOTBALL, each satisfying exact 1+1 (OpenFootball + OpenLigaDB).
- NHL, NBA, KHL, TENNIS, AMERICAN_FOOTBALL, VOLLEYBALL and MLB: zero verified event-fact rows.
- `mfq.verified_entity_match_history_1plus1`: 0 rows.
- `mfq.verified_score_history`: 0 rows.
- Existing football team-perspective history contains 7,206 rows from one upstream owner and cannot independently satisfy 1+1.
- A read-only validation found 294 exact-pair event facts overlap with 294 OpenFootball canonical event keys. The existing team-perspective rows provide 588 rows across 18 Bundesliga teams; all 588/588 score strings and 588/588 W/D/L outcomes matched the independent event facts when oriented by `lineup_context.home_away`.
- A read-only last-20 simulation produced 20 exact 1+1 matches for each of those 18 teams. This is 2025/26 history (latest match 2026-05-16), not current 2026/27 form. No production rows, views or staging records were changed by that simulation.
- The football score-history view remains empty until a forward migration joins event facts to team-perspective rows and preserves both source records and complete provenance. Do not synthesize provider match IDs; use the canonical event key for the join.
- No verified score history for the other seven directions.
- No predictions, odds snapshots or settlements have been archived.

## Database, archive and CI controls

- Applied migrations include the global exact-1+1 enforcement and subsequent pair-agreement, source-type, provenance and source-specific match-ID hardening migrations recorded in PR #76.
- The obsolete `verified_entity_match_history_3source` view has been dropped. The protected research RPC reads `verified_entity_match_history_1plus1`.
- Protected readers independently validate exactly two source IDs, two upstream-owner IDs and two owner-registry keys.
- Archive validation for factual evidence and settlement requires exactly two source records from two distinct upstream owners. Odds snapshots retain both records and require the bookmaker quote to belong to that pair.
- Supabase Edge Function `mfq-archive` is active at version 12. Prediction archival remains disabled.
- The earlier migration `20261207101556` temporarily reinstated the obsolete three-owner policy; it is superseded by the later applied exact-1+1 forward migrations. Never replay older migrations out of order or edit applied migration history in place.
- Read-only adapter CI run `47773522917` passed all listed steps, including adapter, last-20, exact 1+1, FIVB/KHL adapter and compilation tests. Quantum simulator run `47769979297` also passed. These are branch test results, not proof that all Production integration and data coverage are complete.
- PR #76 is still Draft and must not be described as merged or fully deployed.

## Remaining go-live acceptance criteria

- Review and apply the forward football fact-to-team-history bridge migration; verify the view returns exactly two source records and two distinct owners per team-match.
- Expand rights-cleared exact 1+1 coverage across all eight directions. No third-source threshold may be introduced.
- Complete current-season last-20 windows for every team/player; never fill missing history with estimates or older stale windows.
- Verify sport-specific inputs: opponent strength, injuries, confirmed lineups/goalies, tennis surface/serve/return, shots/chances, special teams and schedule context where relevant.
- Register exactly two independent rights-cleared odds sources for each supported odds observation and preserve both records.
- Calibrate probability models with versioned artifacts and uncertainty estimates; complete chronological walk-forward, market-specific backtests and prospective paper trading.
- Complete portfolio exposure, correlation, drawdown and stress tests.
- Expose timestamps, provenance, missing-field warnings, probability, fair odds, price, EV, uncertainty and PASS status to operators.
- Complete monitoring, alerts, backups, retention and recovery tests; obtain independent review and explicit paper-trading approval before any live execution.

No live betting picks or profitability claims are authorized until these gates pass.
