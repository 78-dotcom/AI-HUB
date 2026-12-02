# Match-Factor — release readiness register

This register is deliberately conservative. A feature is not marked ready merely
because code exists. "Ready" requires lawful data access, reproducible tests,
validated out-of-sample performance, operational integration and monitoring.

## Current release decision

**NOT READY FOR PRODUCTION OR LIVE BETTING.** The research code is merged into
`mfq-quantum-lab-service`, but the prediction archive is not integrated into a
persistent production database, the five-sport data rights are not cleared, and
no out-of-sample profitability has been established. The system remains
research/paper-only.

## Readiness by area

| Area | Current state | Release blocker |
|---|---|---|
| NHL data | CSV normalizer exists; automated NHL API collection is disabled | Written permission for automated collection, storage and intended betting use; licensed player/goalie feeds |
| NBA data | Separate score-distribution prototype; no licensed live/history adapter | Provider contract permitting betting-related use, storage and public/commercial use. NBA.com statistics are prohibited for gambling use |
| KHL data | Normalized CSV import only | Documented, licensed historical/live provider |
| Football data | football-data.org adapter exists behind explicit approval gate | Confirm plan and written permission for this application and public/commercial betting use; visible attribution |
| Tennis data | Serve-point Monte Carlo prototype and CSV import | Licensed data; NC-only datasets are not cleared for commercial/public use |
| Odds | Fair-odds and overround utilities | Timestamped bookmaker prices, including Pinnacle if contractually permitted; market-specific settlement and closing-line capture |
| Historical data | SQLite event snapshots/imports plus append-only prospective prediction/odds/settlement archive CLI (PRs #42 and #43 merged) | Rights-cleared multi-season data; no genuine prospective prediction archive has yet accumulated records; archive is not connected to persistent production storage |
| Features | Leakage-safe team form/Elo/rest prototypes | Sport-specific last-10 analysis, opponent strength, player stats, injuries, lineup confirmation, NHL goalies, surface/serve/return and schedule context |
| Models | Poisson, NBA normal-score and tennis point-level prototypes | Calibration, opponent-adjustment, uncertainty estimates, model comparison and walk-forward validation per sport/market |
| Backtesting | Market-agnostic binary/multiclass evaluator; Log Loss, Brier, calibration and no-vig market baseline; supports paired model/version evaluation | Genuine archived pre-match forecasts/odds/results must accumulate; ROI/CLV, confidence intervals and sufficient out-of-sample sample size remain outstanding |
| Quantum | QUBO portfolio selection; exact and classical annealing baselines; optional D-Wave annealing and IBM gate-model QAOA adapters; repeated benchmark harness; derived cardinality penalty and correlation validation | Real QPU runs on both architectures, repeated benchmark, feasibility, cost/latency/quality comparison. No quantum advantage is established |
| Portfolio risk | EV gate and flat 1% per-pick cap; QUBO pairwise risk prototype | Bankroll allocation, market settlement, correlation estimation from data, exposure caps, drawdown and stress tests |
| Product integration | Research modules merged to the MFQ branch; prediction archive is a local SQLite CLI prototype | Persistent database, authenticated API/UI integration, user-facing provenance, audit log and operator controls |
| Operations | Unit tests and GitHub Actions | Production secrets, data retention, scheduled ingestion, alerting, backups, failure recovery and security review |
| Release | Research-only code merged; no production release | Persistent storage, licensed sources, integration, prospective paper-trading evidence, independent review and rollback plan |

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
- All five sports have independently calibrated models and sport-specific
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

The latest checked GitHub Actions run for PR #43 passed 112 repository tests,
the quantum simulator/dual-backend test stage, and Python compilation. PR #42
(the cross-sport market evaluator) and PR #43 (the prospective archive) are
merged. The archive is still a local SQLite prototype: the current Render
MFQ service is on the free plan and has no persistent database/disk attached,
so it has deliberately not been deployed there. Do not write archive data to
the service's ephemeral filesystem. Neither the D-Wave nor IBM QAOA adapter has
been run on hardware; both require separately configured provider accounts,
credentials, available hardware and budget approval. No licensed five-sport
dataset, live Pinnacle feed, prospective prediction sample, or profitable
walk-forward result is currently available.
