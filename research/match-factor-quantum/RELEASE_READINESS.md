# Match-Factor — release readiness register

This register is deliberately conservative. A feature is not marked ready merely because code exists. "Ready" requires lawful data access, reproducible tests, validated out-of-sample performance, operational integration and monitoring.

## Current release decision

**NOT READY FOR LIVE BETTING OR PUBLIC PRODUCTION USE.** The MFQ research service is deployed on Render and its Supabase archive connection was confirmed at startup. However, the system remains research/paper-only: sport-data rights are incomplete, independent calibration-artifact verification is not implemented, prospective sample size is insufficient, and no profitable walk-forward result has been established.

## Readiness by area

| Area | Current state | Release blocker |
|---|---|---|
| NHL data | Read-only schedule/score adapters and CSV normalization exist; automated collection is disabled | Written permission for automated collection, storage and intended betting use; licensed player/goalie feeds |
| NBA data | Conditional normal-score Monte Carlo prototype; no licensed live/history adapter | Provider contract permitting betting-related use, storage and public/commercial use. NBA.com statistics are not approved for gambling-related analysis |
| KHL data | Normalized CSV import and Poisson simulation prototype | Documented, licensed historical/live provider |
| Football data | Conditional Poisson prototype and football-data.org adapter behind approval gate | Confirm plan and written permission for this application and public/commercial betting use; visible attribution |
| Tennis data | Serve-point Monte Carlo prototype and CSV import | Licensed data; source-specific rights review and player-level calibration |
| NFL, volleyball, MLB | Proposed expansion only; not implemented in the live API | Licensed data, sport-specific feature models, market settlement logic, calibration and tests |
| Odds | Fair-odds and overround utilities | Timestamped bookmaker prices, including Pinnacle if contractually permitted; market-specific settlement and closing-line capture |
| Historical data | Supabase archive client is integrated and the live service startup health check connected successfully; last observed predictions/odds/settlements counts were zero | Accumulate real, rights-cleared pre-match forecasts, odds snapshots and settlements; verify retention, backup and recovery |
| Features | Leakage-safe team form/Elo/rest prototypes; hybrid evidence schema | Sport-specific last-10 analysis, opponent strength, player stats, injuries, lineup confirmation, NHL goalies, surface/serve/return and schedule context |
| Models | Poisson, NBA normal-score and tennis point-level conditional prototypes | Independent calibration-artifact verification, opponent adjustment, uncertainty estimates, model comparison and chronological walk-forward validation per sport/market |
| Backtesting | Binary/multiclass evaluator; Brier, Log Loss, calibration and no-vig market baseline; paired model/version evaluation | Genuine archived pre-match forecasts/odds/results must accumulate; ROI/CLV, confidence intervals and sufficient out-of-sample sample size remain outstanding |
| Hybrid portfolio | Six-factor evidence gate, conservative-EV gate, exact QUBO selection, simulated annealing and local QAOA cross-check | Independent data/probability provenance; correlation estimation from observations; stress tests. Approximate solvers must not overrule exact selection |
| Quantum | State-vector simulation, local QAOA, exact classical and classical annealing baselines; optional D-Wave/IBM adapters in the research module | No physical QPU jobs or quantum advantage established; hardware requires explicit credentials, budget approval and identical-instance benchmarks |
| Portfolio risk | Risk-adjusted QUBO and flat 1% per-pick policy target | Bankroll allocation, market settlement, correlation estimation from data, exposure caps, drawdown and stress tests |
| Product integration | MFQ FastAPI research service deployed on Render; Supabase archive client integrated; expanded live smoke workflow now exercises the classical probability → Sports Intelligence → exact QUBO/local-QAOA path with synthetic fixtures | Authenticated UI integration, independent evidence/probability verification, user-facing provenance, audit log and operator controls |
| Operations | GitHub Actions tests; Render build/deploy successful; Supabase connection confirmed at startup | Current-deploy smoke/benchmark, scheduled ingestion, alerting, backups, failure recovery and security review |
| Release | Research/paper-only deployment | Data rights, verified probability provenance, walk-forward and prospective evidence, independent review and rollback plan |

## Non-negotiable safeguards

1. Never collect or persist a provider's data before the relevant rights are verified for the exact application and use.
2. Do not use sources whose terms prohibit the intended gambling-related use.
3. Do not enable NHL automated ingestion until written permission is obtained.
4. Do not enable football-data.org collection for public/commercial use until the provider approves the intended application and plan.
5. Reject CSV imports without source, license/terms URL and affirmative rights declarations for betting, storage and public/commercial use. Declarations are audit metadata, not proof of legal entitlement.
6. Never create historical odds or forecasts that were not actually archived.
7. Do not publish a pick if essential lineup, injury, goalie, price or market inputs are missing; mark the candidate incomplete instead.
8. Keep live betting disabled until paper-trading and out-of-sample gates are met. Never describe a model output as guaranteed.
9. Keep quantum and classical results separate. Report the exact benchmark, QPU, shots/reads, provider timing, costs, feasibility and repeated runs.
10. A QPU result is not automatically better than the classical baseline.
11. Treat `max_picks` as a ceiling. The empty portfolio is always an admissible outcome; never force a bet.
12. Require explicit, positive variance inputs. Missing risk data must never silently become zero risk.
13. The integrated Sports Intelligence endpoint requires six syntactically valid HTTPS evidence URLs from at least two distinct hostnames. This is a structural check only: URL reachability, source content and factual accuracy must still be independently verified.

## Minimum go-live acceptance criteria

- Rights clearance documented for every sport, provider, data field and use.
- Complete and timestamped data ingestion with source provenance and quality checks; no silent substitutions or guessed values.
- Each supported sport has independently calibrated models and sport-specific validation sets.
- Genuine chronological walk-forward backtests and prospective paper trading across a sufficiently large, predeclared sample; compare against market closing prices and simple baselines.
- Calibration and ROI uncertainty reported; negative or inconclusive results are acceptable and must not be hidden.
- Portfolio-level exposure and drawdown controls tested under correlated-loss and missing-data scenarios.
- Quantum benchmarking on identical problem instances against exact and strong classical baselines; adopt quantum hardware only if repeatable practical benefit justifies its cost.
- User-facing interface shows data timestamp, source, missing fields, probability, fair odds, price, EV, uncertainty and PASS status.
- CI green, independent review complete, secrets managed, monitoring and rollback tested.
- Paper-trading approval explicitly recorded before any live execution.

## What is actually verified now

- PR #46 was merged; its GitHub Actions test suites and compile checks passed.
- Render deployment `dep-dc9abf68bjmc738lt7vg` for commit `37f593a5c583e7cb73bbf01795423773495a10eb` reached `live`; build and deploy succeeded.
- Render application logs show startup completed, Uvicorn listening on `0.0.0.0:10000`, Supabase archive connection `True`, and a root `GET /` returned HTTP 200.
- The tagged live Render smoke run #18 passed `/health`, `/api/status`, `/api/quantum/self-test`, `/api/quantum/dual-backend` and `/api/quantum/simulate`; the Bell-state NumPy/Python distributions matched exactly. The live benchmark workflow remains opt-in and its latest run was skipped. The new `/api/hybrid/analyze` at-most-K logic is covered by automated unit tests but was not part of this live smoke run.
- The Render service is on the Free plan. No persistent local filesystem is relied on for the Supabase archive.
- Neither D-Wave nor IBM QAOA has been run on physical hardware. Local QAOA is a classical state-vector simulation.
- No licensed complete five-sport dataset, live Pinnacle feed, sufficiently large prospective prediction sample, or profitable walk-forward result is currently available.
