# Match-Factor — release readiness register

This register is deliberately conservative. A feature is not marked ready merely
because code exists. "Ready" requires lawful data access, reproducible tests,
validated out-of-sample performance, operational integration and monitoring.

## Current release decision

**NOT READY FOR PRODUCTION OR LIVE BETTING.** The research code is merged into
`mfq-quantum-lab-service`, but the PostgreSQL archive schema is provisioned and tested, and authenticated
API routes are implemented in PR #44 but not yet enabled in Render. The
five-sport data rights are not cleared, and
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
| Historical data | SQLite research CLI plus provisioned Supabase PostgreSQL schema for append-only predictions, odds and settlements (PR #44 in review) | Rights-cleared multi-season data; no genuine prospective prediction archive has yet accumulated records; authenticated API adapter and end-to-end write path remain outstanding |
| Features | Leakage-safe team form/Elo/rest prototypes | Sport-specific last-10 analysis, opponent strength, player stats, injuries, lineup confirmation, NHL goalies, surface/serve/return and schedule context |
| Models | Poisson, NBA normal-score and tennis point-level prototypes | Calibration, opponent-adjustment, uncertainty estimates, model comparison and walk-forward validation per sport/market |
| Backtesting | Market-agnostic binary/multiclass evaluator; Log Loss, Brier, calibration and no-vig market baseline; supports paired model/version evaluation | Genuine archived pre-match forecasts/odds/results must accumulate; ROI/CLV, confidence intervals and sufficient out-of-sample sample size remain outstanding |
| Quantum | QUBO portfolio selection; exact and classical annealing baselines; optional D-Wave annealing and IBM gate-model QAOA adapters; repeated benchmark harness; derived cardinality penalty and correlation validation | Real QPU runs on both architectures, repeated benchmark, feasibility, cost/latency/quality comparison. No quantum advantage is established |
| Portfolio risk | EV gate and flat 1% per-pick cap; QUBO pairwise risk prototype | Bankroll allocation, market settlement, correlation estimation from data, exposure caps, drawdown and stress tests |
| Product integration | Supabase `mfq` schema deployed and smoke-tested; authenticated FastAPI archive routes implemented in PR #44 | Configure least-privilege DB login/RLS policies and private Render secrets; verify live connection and end-to-end writes; user-facing provenance, audit log and operator controls |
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

The latest checked GitHub Actions run for PR #43 passed the repository tests,
quantum simulator/dual-backend stage, and Python compilation. PR #42 (the
cross-sport market evaluator) and PR #43 (the prospective archive CLI) are
merged. PR #44 contains the PostgreSQL schema migrations, authenticated archive routes
and API validation tests, and remains under review; repository tests, simulator
CI checks and compilation passed. The archive has two layers: a local SQLite research CLI and a persistent
Supabase PostgreSQL schema (three RLS-enabled tables, no public client access).
The schema migration was applied to the existing Supabase Free project and
verified with transaction-level smoke tests; the tests were rolled back and
no test data remains. The authenticated MFQ API routes are implemented in PR #44 but remain disabled
until a restricted database login, private Render secrets and an end-to-end
connection test are completed; there is still no prospective production archive. The current Render MFQ
service is on the free plan and has no persistent database/disk attached; do
not write archive data to its ephemeral filesystem. Neither the D-Wave nor IBM QAOA adapter has
been run on hardware; both require separately configured provider accounts,
credentials, available hardware and budget approval. No licensed five-sport
dataset, live Pinnacle feed, prospective prediction sample, or profitable
walk-forward result is currently available.
