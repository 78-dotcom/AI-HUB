# Match-Factor — integrated database and dual-backend diagnostic (2026-12-07)

## Executive result

The read-only database audit and a fresh GitHub Actions run on the deployed `mfq-quantum-lab-service` commit completed successfully. The two state-vector implementations (NumPy and pure Python) pass cross-validation tests. The full database-to-sports-model pipeline is **not yet integrated**: the model API accepts operator-supplied parameters, while the Supabase adapter currently archives predictions, odds snapshots and settlements only. No official backtest can run because the prediction/odds/settlement archive is empty.

This report is diagnostic only. It does not promote any source, train a model, produce betting picks, or alter Production.

**Policy supersession note — 2026-12-07:** The global rule is exactly one
primary source plus one independent control source for all eight directions.
The earlier three-owner gate was incorrect and has been superseded. The
294 event-level score-fact groups had exactly two upstream owners and therefore fail the current three-owner rule; they meet the
source-count requirement, but they do not by themselves prove team-perspective
scores for both participating teams. The old score view's 236/588 mismatch
finding remains a data-quality warning: verified team-score history must be
built only from three independent entity-history records that agree on the
canonical entity, result and team-perspective score. Do not infer home/away
orientation from sorted canonical keys or event-level home/away score facts.
Until such entity-level pairs exist, the verified team-score view must remain
empty and the rows must stay out of training and backtests.

## 1. Read-only Supabase snapshot

Project: `qklegntwetagsgdctrlr`.

| Layer | Rows |
|---|---:|
| `mfq.research_observations` | 7,115 |
| `mfq.entity_match_history` | 32,778 |
| `mfq.predictions` | 0 |
| `mfq.odds_snapshots` | 0 |
| `mfq.settlements` | 0 |

The 32,778 entity-history rows comprise 16,223 team-perspective rows and 16,555 player-perspective rows. These are not 32,778 independent matches. The sport-scoped distinct `match_id` counts sum to 8,170; event-key coverage and entity types must remain separate.

### Entity history by fixed direction

| Direction | Team rows | Player rows | Sport-scoped distinct match IDs | Main quality note |
|---|---:|---:|---:|---|
| Major football | 7,248 | 0 | 3,624 | Team results/scores and canonical event keys present; 52 cross-checked, 7,196 single-source |
| KHL | 748 | 87 | 374 | Team results/scores and canonical keys present; 26 cross-checked, 722 single-source team rows |
| MLB | 1,528 | 0 | 798 | **All 1,528 team rows lack `canonical_event_key`**; match IDs and scores exist |
| NBA | 2,188 | 7,491 | 1,153 | 78 team rows and 16 player rows cross-checked; remaining rows single-source |
| American football — NCAA | 689 | 0 | 564 | 28 cross-checked, 661 single-source |
| American football — NFL | 1,501 | 0 | 751 | Only 2 cross-checked; 1,499 single-source |
| NHL | 2,269 | 8,967 | 881 | Team results/scores present; player rows are player-stat observations and do not carry match result/score fields |
| Tennis | 0 | 10 | 5 | Five matches only; all 10 player rows cross-checked |
| Volleyball | 52 | 0 | 25 | Twenty-five match IDs; all 52 team rows cross-checked, all captured on 2026-12-03 |

All team-perspective rows have non-empty result and score fields. The MLB canonical-event-key gap is the exception to otherwise present team event keys. Player-level NHL rows with no match result/score are not team-result failures; they are a different fact grain.

### Historical result observations are a separate layer

The `historical_match_result` fact type contains 5,466 rows:
- Major football: 620 (Chinese Super League 2025: 240; English Premier League 2025–26: 380).
- Women's NCAA indoor volleyball 2019: 4,846.
- A further 332 volleyball `historical_team_season_stats` rows are season aggregates, not match results.

Do not merge these counts into the entity-history row count or treat aggregates as match-level observations. The 15 volleyball set-score exceptions remain excluded from set-level features until corrected.

### Current-form snapshots

`team_last20_form` observations exist for seven sport codes: football 121, KHL 22, MLB 30, NBA 30, NCAA football 26, NFL 32, and NHL 32. No such team-form snapshots exist for tennis or volleyball.

These are a current snapshot layer, not a historical sequence of as-of snapshots. Their `valid_for_utc` values are NULL. They must not be used to reconstruct old pre-match features or backtests. For a future event, a snapshot can only be considered after verifying its `observed_at_utc` is strictly before event start and checking the source and feature semantics. Some records do not populate the same standardized last-10 completeness fields, so the feature adapter must validate completeness per sport rather than assume it.

## 2. Source and rights gate — all eight directions retained

The source catalogue contains 107 records and the Tavily discovery ledger contains 62 leads across all eight directions. A source marked enabled or discovered is not thereby approved for model use.

The zero-cost audit found no production-ready, commercially/betting-cleared independent Primary/Control pair for any of the eight directions. Important dispositions:
- NHL/NBA/MLB league-origin data remain blocked for commercial betting research absent an adequate rights basis. NBA.com-origin statistics must not enter the gambling model without express permission.
- KHL package/feed discovery is a technical lead, not proof of KHL upstream rights.
- Valuebetennis is a promising tennis Primary candidate under a publisher-declared CC BY 4.0 grant, but per-field upstream provenance/odds rights remain unresolved and no independent Control is qualified.
- `volleystat` (CC0) and `nflverse` (CC BY 4.0 for applicable releases, excluding separately licensed FTN material) are promising bounded acquisition candidates; exact assets and source lineage still need pinning.
- Sportsleader MCP remains excluded from ingestion/training/validation until express upstream rights are established; the connector's software licence does not license its ESPN-derived data.

Mirrors, SDKs and republishers must be grouped under the same upstream source family. No data downloads, account/key creation, paid API calls or source promotions were performed in this diagnostic.

## 3. What the current model service actually does

The Render service `mfq-quantum-lab` is deployed from branch `mfq-quantum-lab-service`, commit `60bf546b2e023f1e7f55a4f7f8e983f27f559936`.

Code inspection establishes:
- The probability API supports only NHL, NBA, KHL, major football and tennis.
- It requires caller-supplied pre-match rates/means/serve-point probabilities and timestamps; it does not fetch or infer those parameters from Supabase.
- The sports-intelligence coordinator accepts caller-supplied candidate probabilities, evidence URLs and market odds. It explicitly sets `live_data_ingestion = false`.
- The Supabase archive client supports only health, prediction, odds and settlement actions. It does not read `research_observations` or `entity_match_history`.
- NFL, NCAA football, volleyball and MLB are not yet supported by the probability/sports-intelligence model contract.
- Local QAOA and simulated annealing optimize supplied candidate estimates; neither changes the underlying sports probabilities. QPU/hardware execution is disabled.

Therefore, the current architecture has working database storage, sport-specific probability prototypes and portfolio optimizers, but no verified adapter joining the historical research tables to the model inputs. A database-to-model end-to-end run would currently require inventing or manually supplying parameters, which would not validate the data pipeline.

## 4. Dual-backend test run

A fresh rerun was triggered for the deployed service branch, commit `60bf546b2e023f1e7f55a4f7f8e983f27f559936`.

GitHub Actions run: `47340849794` — **success**.

- Repository suite: 128 tests passed.
- Quantum/research suite: 75 tests passed.
- Dual-backend suite: 14 tests passed, plus the API endpoint Bell-pair cross-validation test.
- State-vector suite: 15 tests passed.
- Full-distribution cross-validation passed at 16 and 18 qubits.
- The 20-qubit GHZ case passed the bounded sparse check comparing the two non-zero states; it does not claim a full 20-qubit distribution comparison.
- Backend comparison tolerance: absolute deltas no greater than `1e-9` for the tested probability distributions and state norms.

This confirms numerical consistency of the two classical implementations on the tested circuits. It does not establish a quantum speedup, a sports-prediction edge, calibration quality, or end-to-end ingestion. It is a CI test run on the deployed source commit, not a direct HTTP self-test against the live Render process.

## 5. Backtest eligibility

The official prediction archive has zero predictions, zero odds snapshots and zero settlements. Historical final scores cannot be used to reconstruct predictions or odds that were never captured before event start.

Consequently:
- No valid historical prediction ROI, hit rate, Brier score, log loss or CLV can be calculated from the current archive.
- Do not run or label a retrospective score-only replay as an official betting backtest.
- The 5,466 historical result observations and entity-history records can support data-quality checks and future feature research, subject to source rights and point-in-time safeguards.

## 6. Required next engineering steps

1. Build a read-only Supabase research-data adapter for `entity_match_history` and `research_observations`, preserving source IDs/URLs, confidence, event keys, capture timestamps and nullable validity timestamps.
2. Enforce strict as-of joins: only observations captured before the target event start; never backfill missing UTC timestamps.
3. Repair MLB canonical event keys and add duplicate/event-pair validation before feature use.
4. Define and test separate sport/competition feature contracts; explicitly add NFL, NCAA football, volleyball and MLB models before claiming eight-direction model coverage.
5. Calibrate each model from rights-cleared, pinned historical datasets; validate target competition, season and market separately.
6. Start append-only pre-match prediction and odds snapshots now. Only after sufficient prospective data accumulates can walk-forward calibration and betting backtests become valid.

## Change boundary

Read-only Supabase queries and a GitHub Actions test rerun only. No Supabase writes, schema/RLS/grant changes, Render configuration/deploys, Production changes, data downloads, source promotions, paid requests, QPU calls, or PR merge.
