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
| American football (NFL/NCAA) | No sport-specific model or source adapter verified | Licensed historical results, player/team stats and intended-use rights |
| Volleyball | No sport-specific model or source adapter verified | Licensed historical results, rotation/set/player stats and intended-use rights |
| MLB | No sport-specific model or source adapter verified | Licensed historical results, pitcher/batter and lineup data, intended-use rights |
| Odds | Fair-odds and overround utilities | Timestamped bookmaker prices, including Pinnacle if contractually permitted; market-specific settlement and closing-line capture |
| Historical data | SQLite snapshots and normalized import | Rights-cleared multi-season data with source provenance and sufficient coverage |
| Features | Leakage-safe team form/Elo/rest prototypes | Sport-specific last-20 analysis for each team, opponent strength, player stats, injuries, lineup confirmation, NHL goalies, tennis surface/serve/return, sport-specific match context and schedule context |
| Models | Poisson, NBA normal-score and tennis point-level prototypes | Calibration, opponent-adjustment, uncertainty estimates, model comparison and walk-forward validation per sport/market |
| Backtesting | Metrics and leakage checks implemented | Genuine archived pre-match forecasts and odds; enough out-of-sample observations; confidence intervals and benchmark comparisons |
| Quantum | QUBO portfolio selection; exact and classical annealing baselines; optional D-Wave annealing and IBM gate-model QAOA adapters; repeated benchmark harness; derived cardinality penalty and correlation validation | Real QPU runs on both architectures, repeated benchmark, feasibility, cost/latency/quality comparison. No quantum advantage is established |
| Portfolio risk | EV gate and flat 1% per-pick cap; QUBO pairwise risk prototype | Bankroll allocation, market settlement, correlation estimation from data, exposure caps, drawdown and stress tests |
| Product integration | Research module in separate branch | API/UI integration, user-facing provenance and readiness status, audit log and operator controls |
| Operations | Unit tests and GitHub Actions | Production secrets, data retention, scheduled ingestion, alerting, backups, failure recovery and security review |
| Release | Draft PR #12 | Review, merge approval, deployment checks, paper-trading sign-off and rollback plan |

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
- All eight directions have independently calibrated sport-specific models and
  validation sets. Each team's 20 most recent completed matches must be stored
  separately; pooled league samples do not satisfy this requirement.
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

The latest checked GitHub Actions run for the current quantum-engineering head
passed 93 tests and Python compilation. Neither the D-Wave nor IBM QAOA adapter
has been run on hardware; both require separately configured provider accounts,
credentials, available hardware and budget approval. No rights-cleared eight-sport dataset meeting the 20-matches-per-team target,
live Pinnacle feed, or profitable walk-forward result is currently verified
in this branch.
