# Match-Factor — release readiness register

Audit snapshot: 2026-12-07, after the three-source and source-rights repairs.

## Current release decision

**NOT READY FOR PRODUCTION BETTING OR PUBLIC PICKS.**

The Render research service is live and its protected read path is healthy, but no sport currently has a complete, verified last-20 sample. Probability calibration, market-specific backtests, and the end-to-end prediction gate are incomplete. The system must return NO BET rather than lower evidence requirements.

## Readiness by area

| Area | Current state | Release blocker |
|---|---|---|
| NHL | Legacy NHL read routes are now rights-gated; current rights-cleared history: 0 | Written permission for automated collection, storage and intended commercial/betting analysis; three independent source owners |
| NBA | NBA.com paths require separate enablement and rights flags; current rights-cleared history: 0 | NBA.com terms prohibit gambling-related use without written permission; licensed alternative sources and three independent owners |
| KHL | Webcaster adapter is fail-closed; current rights-cleared history: 0 | Documented automated/commercial rights and three independent source owners |
| Football | OpenFootball and OpenLigaDB are active and commercially usable under their respective terms, but represent only two distinct owners; current rights-cleared entity history has 7,206 rows from one owner | A third independent rights-cleared owner; three-source match/entity agreement; current-season last-20 samples |
| Tennis | AcesAPI terms permit commercial derived analysis on its free tier, but it is disabled pending a server-side key and lineage review; NC-only datasets are excluded | Three independent owners, point-in-time player history, surface/serve/return data and player availability |
| NFL/NCAA | CFBD terms permit commercial derived analysis, but the source is disabled until a server-side key and adapter are configured; nflverse is not counted independently from NFL official data | Three independent source owners and current-season last-20 coverage |
| Volleyball | A 2019 CC0 dataset lacks row-level owner mapping and is disabled; FIVB VIS is rights-gated | Current-season historical feed and three independent owners; written permission for restricted official content |
| MLB | Retrosheet is one active owner; only one rights-cleared observation and no entity-history rows | Two additional independent rights-cleared owners and current-season game history |
| Odds | One quote source is allowed for an odds snapshot; no odds snapshots are archived | Timestamped bookmaker prices, market/selection mapping, closing-line capture and source rights |
| Historical data | 32,778 raw entity-history rows and 7,223 raw observations are stored; most are from disabled sources | Three-owner verified records, canonical keys, point-in-time completeness and current-season coverage |
| Features | Protected `/api/research/last20` endpoint is deployed; it uses only three-source verified rows and always returns `prediction_eligible=false` | Complete 20-game windows plus verified opponent strength, lineup/injury/goalie, advanced player/team, schedule and sport-specific context |
| Models | Poisson, NBA normal-score and tennis point-level prototypes exist; they are not a calibrated end-to-end pipeline | Calibration artifacts, uncertainty estimates, opponent adjustment and walk-forward validation per sport/market |
| Backtesting | Metrics and leakage checks exist | Genuine archived pre-match forecasts and odds; sufficiently large out-of-sample samples and closing-line benchmarks |
| Quantum | QUBO portfolio selection and classical/quantum simulators exist | No quantum advantage established; hardware runs, repeated benchmarks and cost/latency/quality comparison remain outstanding |
| Portfolio risk | Flat 1% stake policy and risk prototypes exist | Verified correlation estimates, exposure caps, drawdown controls, market settlement and stress tests |
| Product integration | Protected research API and Render service are live | Public-facing provenance/readiness UI, approved prediction workflow, operator controls and audit log |
| Operations | Render service live; eight-direction RPC smoke passes; source rights fail closed | Recurring source discovery/slate workflow, ingestion scheduling, alerting, backups, retention and incident recovery |
| Release | PR #76 remains Draft; service fixes are merged and deployed separately | Final review, merge of the migration/audit PR, current-head CI, paper-trading sign-off and rollback plan |

## Active policy — mandatory

1. **Three independent upstream owners** are required for verified facts, match history, score history and settlements. Exactly three distinct owner IDs must agree on canonical event/entity identity and required result fields.
2. Mirrors, aliases, republishers and providers using the same upstream database count as one owner.
3. All factual sources must be enabled, rights-cleared for the intended automated/commercial use, rights-reviewed, owner-mapped, host-matched and point-in-time valid.
4. Odds snapshots are different: one bookmaker quote source is sufficient for a market-price observation. It does not corroborate factual match history.
5. Prediction archival remains disabled until independent calibration approval and model/market backtests are complete.
6. A row without three eligible owners remains raw/unverified and cannot be used for betting predictions. Never fall back to 1+1.

The earlier 1+1 proposal was rejected and is retained only as an audit note in `REJECTED_1PLUS1_SOURCE_POLICY_PROPOSAL_2026-12-07.md`.

## What is actually verified now

### Production database

- Source registry: 108 records; 4 enabled; all 4 have documented rights clearance; 104 disabled pending rights, credentials or lineage review.
- The four enabled rows represent only three distinct owners: OpenFootball, OpenLigaDB and Retrosheet. Two OpenFootball records count as one owner.
- Rights-cleared raw football observations: 1,091 across three source IDs but only two owners.
- Rights-cleared raw football entity history: 7,206 rows from one source ID/owner, dated 2024-08-15 through 2026-09-20.
- Rights-cleared MLB observations: 1; no MLB entity-history sample.
- NHL, NBA, KHL, tennis, NFL/NCAA and volleyball have zero current rights-cleared entity-history rows.
- Verified facts: 0.
- Verified entity-history rows: 0.
- Verified score-history rows: 0.
- Archived predictions, odds snapshots and settlements: 0.
- The former 294 fact groups and 588 score rows had only two owners and are now excluded. They are not eligible training/backtest features.

### Database and archive gates

- Migration `20261207093816` originally reasserted three-owner verification, but later applied migrations `20261207100047` and `20261207100459` temporarily restored the rejected 1+1 policy and dropped the three-source view.
- Forward migration `20261207101556` has now recreated the three-source views, read RPC and archive RPC; factual validation/settlement require at least three owners, while odds require exactly one quote source.
- Applied migration `20261207094617` disables all sources without documented rights clearance.
- Applied migration `20261207095534` registers SportAPI.ai as a disabled candidate with no owner mapping.
- Production `mfq.verify_archive_sources` accepts one source only for odds and three for factual verification/settlement; two-owner requests are rejected.
- `public.mfq_archive_rpc` uses three owners for validation and settlement, one for odds, and rejects prediction archival.
- Supabase Edge Function `mfq-archive` is active at version 10.
- Protected research RPC reads the three-source view. The legacy two-owner entity-history view is not exposed to `anon`.
- Four raw tables permit `anon` SELECT only through the RLS policy that calls `mfq_archive_request_authorized()`; an invalid key sees zero rows. No client write access is granted.
- Supabase security advisor has no WARN/ERROR findings. The missing odds foreign-key index was added; remaining unused-index notices are informational.

### Render and CI

- Render `mfq-quantum-lab` is live on the service branch.
- Protected RPC startup smoke passes for all eight directions; every sport reports `prediction_eligible=false`.
- Football returns 1,091 rights-cleared observations and 7,206 rights-cleared entity-history rows; verified counts remain zero. MLB returns one observation and no history.
- Root health probe `HEAD /` returns HTTP 200.
- Legacy `/api/read/nhl/*` routes return 403 before upstream access unless both NHL enablement and written-rights flags are true.
- NHL/NBA official API paths require separate enablement and rights flags. SportAPI.ai requires both provider flags and remains disabled.
- MFQ research CI passed: 103 tests plus 78 tests (run 47795644025).
- Read-only adapter CI passed (run 47795643935).
- Supabase Edge Function typecheck passed (run 47793493933).
- Render-bound service regression suite passed: 128/128 repository tests and 143/143 research/service tests; the additional rights-gate suite also passed.

### Discovery and automation

- Tavily discovery has stored 62 candidate URLs from 30 domains; latest discovery timestamp is 2026-12-06 19:05 UTC.
- These are discovery candidates, not verified sports facts.
- There is no active recurring eight-direction collection schedule. The scheduled workflow file is not active until merged to the repository's default branch. Do not describe the system as performing an automated daily sweep.

### Migration-history caveat

Production history includes `20261207093147` and `20261207093310` two-source migrations whose original SQL was not retained in the repository. Explicit no-op markers preserve those version numbers; the applied forward migration `20261207093816` restores the current three-source policy. The unapplied draft migrations that would have restored 1+1 or dropped the three-source view were removed from the active migration directory.

## Remaining go-live acceptance criteria

- Three independent, rights-cleared upstream owners per sport and enough current-season history for 20 completed matches per team/player.
- Verified sport-specific inputs: opponent strength, injuries, confirmed lineups/goalies, surface/serve/return, shots/chances, special teams and schedule context where relevant.
- Complete timestamped odds snapshots for supported markets and reliable settlement records.
- Calibrated probability models with versioned artifacts, uncertainty estimates and independent review.
- Chronological walk-forward backtests and prospective paper trading with predeclared sample sizes; compare to closing prices and simple baselines.
- Portfolio exposure, correlation, drawdown and stress tests.
- User-facing data timestamp, source provenance, missing-field warnings, probability, fair odds, price, EV, uncertainty and PASS status.
- Recurring ingestion/discovery schedule, monitoring, alerts, backups, retention policy and recovery tests.
- CI green on the final merge head, independent review, rollback plan and explicit paper-trading approval before any live execution.

No live betting picks or profitability claims are authorized until these gates pass.
