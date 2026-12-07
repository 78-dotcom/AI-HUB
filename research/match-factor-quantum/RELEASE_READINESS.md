# Match-Factor — release readiness register

This register is deliberately conservative. A feature is not marked ready merely
because code exists. "Ready" requires lawful data access, reproducible tests,
validated out-of-sample performance, operational integration and monitoring.

## Current release decision

**NOT READY FOR PRODUCTION OR LIVE BETTING.** The branch is a research prototype.
It is not merged, deployed, connected to a live odds provider, or validated as
profitable. It is suitable for continued engineering and paper-trading tests
only after source permissions are resolved.

## Readiness by area

| Area | Current state | Release blocker |
|---|---|---|
| NHL data | CSV normalizer exists; automated NHL API collection is disabled | Written permission for automated collection, storage and intended betting use; licensed player/goalie feeds |
| NBA data | Separate score-distribution prototype; no licensed live/history adapter | Provider contract permitting betting-related use, storage and public/commercial use. NBA.com statistics are prohibited for gambling use |
| KHL data | Normalized CSV import only | Documented, licensed historical/live provider |
| Football data | football-data.org adapter exists behind explicit approval gate | Confirm plan and written permission for this application and public/commercial betting use; visible attribution |
| Tennis data | Serve-point Monte Carlo prototype and CSV import | Licensed data; NC-only datasets are not cleared for commercial/public use |
| Odds | Fair-odds and overround utilities | Timestamped bookmaker prices, including Pinnacle if contractually permitted; market-specific settlement and closing-line capture |
| Historical data | SQLite snapshots and normalized import | Rights-cleared multi-season data with source provenance and sufficient coverage |
| Features | Leakage-safe last-20 prototype; Production DB has 588 two-source Bundesliga 2025/26 rows, but zero meet the current three-independent-source gate; PR #76 adds a three-source reader, not deployed | Current-season, rights-cleared 20-game windows across all eight directions; opponent strength, player stats, injuries, confirmed lineups/goalies, surface/serve/return and schedule context |
| Models | Poisson, NBA normal-score and tennis point-level prototypes | Calibration, opponent-adjustment, uncertainty estimates, model comparison and walk-forward validation per sport/market |
| Backtesting | Metrics and leakage checks implemented | Genuine archived pre-match forecasts and odds; enough out-of-sample observations; confidence intervals and benchmark comparisons |
| Quantum | QUBO portfolio selection; exact and classical annealing baselines; optional D-Wave annealing and IBM gate-model QAOA adapters; repeated benchmark harness; derived cardinality penalty and correlation validation | Real QPU runs on both architectures, repeated benchmark, feasibility, cost/latency/quality comparison. No quantum advantage is established |
| Portfolio risk | EV gate and flat 1% per-pick cap; QUBO pairwise risk prototype | Bankroll allocation, market settlement, correlation estimation from data, exposure caps, drawdown and stress tests |
| Product integration | Research module in separate branch | API/UI integration, user-facing provenance and readiness status, audit log and operator controls |
| Operations | Unit tests and GitHub Actions | Production secrets, data retention, scheduled ingestion, alerting, backups, failure recovery and security review |
| Release | Draft PR #76 | Review, merge approval, deployment checks, paper-trading sign-off and rollback plan |

## Non-negotiable safeguards

1. Never collect or persist a provider's data before the relevant rights are
   verified for the exact application and use.
2. Never use NBA.com statistics for gambling-related analysis.
3. Do not enable NHL automated ingestion until written permission is obtained.
4. Do not enable football-data.org collection for public/commercial use until
   the provider approves the intended application and plan.
5. Reject CSV imports without source, license/terms URL and affirmative rights
   declarations for betting, storage and public/commercial use. Declarations
   are audit metadata, not proof of legal entitlement.
6. Never create historical odds or forecasts that were not actually archived.
7. Do not publish a pick if essential lineup, injury, goalie, price or market
   inputs are missing; mark the candidate incomplete instead.
8. Keep live betting disabled until the paper-trading and out-of-sample gates
   are met. Never describe a model output as guaranteed.
9. Keep quantum and classical results separate. Report the exact benchmark,
   QPU, shots/reads, provider timing, costs, feasibility and repeated runs.
10. A QPU result is not automatically better than the classical baseline.

## Minimum go-live acceptance criteria

- Rights clearance documented for every sport, provider, data field and use.
- Complete and timestamped data ingestion with source provenance and quality
  checks; no silent substitutions or guessed values.
- All eight directions have rights-cleared, independently validated models and direction-specific
  validation sets.
- Genuine chronological walk-forward backtests and prospective paper trading
  across a sufficiently large, predeclared sample; compare against market
  closing prices and simple baselines.
- Calibration and ROI uncertainty reported; negative or inconclusive results
  are acceptable and must not be hidden.
- Portfolio-level exposure and drawdown controls tested under correlated-loss
  and missing-data scenarios.
- Quantum benchmarking on identical problem instances against exact and strong
  classical baselines; adopt quantum hardware only if repeatable practical
  benefit justifies its cost.
- User-facing interface shows data timestamp, source, missing fields,
  probability, fair odds, price, EV, uncertainty and PASS status.
- CI green, independent review complete, secrets managed, monitoring and
  rollback tested.
- Paper-trading approval explicitly recorded before any live execution.

## What is actually verified now

Audit snapshot: 2026-12-07 08:20 UTC, PR #76 head
`92c6a00a422029e998c3fa95a0e3924a31599d76`.

- GitHub Actions `MFQ Archive Edge Function Check`: passed (run 47780874640).
- `MFQ quantum simulator tests`: cancelled (run 47780874519).
- The read-only research-adapter workflow has no run recorded for this head.
  Its workflow file exists only on this feature branch, not on default `main`;
  therefore the newly added upstream-owner-alias regression test and adapter
  suite are not CI-verified on the audited head. Earlier successful runs are
  historical evidence only and must not be presented as current-head CI.
- The Production `mfq.verified_score_history` view contains 588 two-source
  corroborated team-perspective rows across 294 unique events and 18 Bundesliga
  teams (29–34 matches per team), dated 2025-08-22 through 2026-05-16. The pair
  is OpenFootball + OpenLigaDB. Every row has only two upstream owners; zero
  rows meet the current three-independent-source rule and none are eligible
  for verified training/backtests. A direct comparison also found 236 of 588
  rows (118 events) with result/score reversed relative to the raw team-oriented
  history. Do not use the Production view. Pending migration 082500 removes
  home/away inference from canonical-key order and checks team-perspective
  score agreement; it will still return zero rows until a third source exists.
- Production `public.mfq_read_research_bundle` does not yet return
  `verified_score_history`. PR #76 migrations 20261207082300,
  20261207082400 and 20261207082500 are pending; the deployed Render service
  does not expose `/api/research/last20`.
- Render error logs show the Sports Data MCP client fails with HTTP 400. Root
  cause found in the deployed `mfq-quantum-lab-service` branch:
  `sports_leader_mcp.py` puts `_meta` inside JSON-RPC `params`, while the
  Sports Data server's 2026-07-28 stateless protocol expects the metadata
  envelope at the request level. The protocol versions match; the envelope
  placement does not. No fix has been deployed.
- The same Render smoke run reports the NHL protected research RPC timing out
  with PostgreSQL statement timeout; the other seven directions return
  responses, all with `prediction_eligible=false`. The NHL query path and
  indexes still need inspection.
- The deployed `mfq-quantum-lab-service` branch is also behind PR #76's
  research-reader changes. Its protected `/api/research/bundle` client labels
  every row research-only but does not independently enforce rights-cleared
  status or upstream-owner provenance. The endpoint requires the archive key,
  so this is not an anonymous public exposure; it is still a data-compliance
  and model-ingestion blocker. PR #76 adds the rights/three-owner client gate
  and `/api/research/last20`, but neither is deployed.
- The three-source Python gate and regression tests are committed on the Draft
  PR branch, but the latest three-source changes have not been CI-tested or
  deployed. The old Production `verified_entity_match_history` view is
  two-source legacy only; the new `verified_entity_match_history_3source`
  view is pending.

No rights-cleared complete eight-direction dataset, live Pinnacle feed, or
valid walk-forward betting result is currently available. Neither the D-Wave
nor IBM QAOA adapter has been run on hardware; both require separately
configured provider accounts, credentials, available hardware and budget
approval.

CI snapshot on the last pre-three-source code head
`d4e5e627c29392143d8b4ee47e345a91cb38d81b`:
- `MFQ Archive Edge Function Check`: Deno type-check passed (run 47781333191);
  this is not a database integration test.
- `MFQ quantum simulator tests`: passed (run 47781333208).
- The read-only research-adapter workflow has no run recorded. The three-source
  Python changes, SQL view changes and archive-gate changes committed after
  this snapshot remain untested by CI.
- The pending migrations are ordered after the Production head
  (20261207082206): 082300, 082400, 082500, 082550 and 082600.
- Migration 082600 implements the read-only `validate_sources` action. It
  reports `evidence_validation_passed=true` and always
  `prediction_eligible=false`. The unsafe intermediate migration that briefly
  returned `prediction_eligible=true` was removed from the Draft branch.


## Additional audit blockers — 2026-12-07

- Supabase Edge Function `mfq-archive` is active at version 5 and already
  contains the `validate_sources` action.
  Its deployed code still requires only two sources for prediction, settlement
  and validation; the Draft branch has been changed to three. Production
  `mfq.verify_archive_sources` currently permits minimums 1 or 2, while pending
  migration 20261207082550 changes this to 1 for bookmaker quotes or 3 for
  verified facts. Production
  `public.mfq_archive_rpc` does not yet implement that action; migration
  `20261207082600` is pending. No post-deployment calls to the new action were
  observed in the available function logs. Until the migration is applied,
  invoking `validate_sources` will fail at the database RPC boundary.
- The Production `mfq.predictions` table has no calibration-provenance columns.
  The archive `prediction` action checks timestamp, probability normalization
  and source rights/independence, but does not enforce a calibration artifact,
  sample size, validation window or calibration metrics. The hybrid API checks
  declared calibration metadata but explicitly does not independently audit
  the artifact. Therefore the storage boundary can accept an uncalibrated
  probability if called directly with the archive credential. Keep prediction
  archiving disabled until a database-level calibration gate is added.

- Production `model_policies` now explicitly records
  `prediction_archival_enabled=false`,
  `independent_calibration_audit_required=true` and
  `calibration_provenance_required=true`. These policy flags do not themselves
  block the existing RPC. Pending migration `20261207082600` now makes the
  `prediction` action fail closed until independent calibration approval.
  Do not invoke the Production prediction action before that migration is
  applied and verified.
- The read-only validation action must remain distinct from prediction
  eligibility: it may report that source evidence passed, but must always
  return `prediction_eligible=false`.
- Production `mfq.model_policies` was synchronized at 2026-12-07 08:42 UTC:
  verified facts and settlements now require three distinct upstream owners;
  dependent sources are context only. The Production archive SQL and deployed
  Edge Function still enforce two owners until migrations 20261207082550 and
  20261207082600, plus the updated Edge Function, are deployed.
