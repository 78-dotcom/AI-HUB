# Match-Factor — release readiness register

This register distinguishes implemented research code from verified data coverage,
predictive quality and production readiness. A passing unit test proves only the
behavior exercised by that test; it does not establish forecast accuracy.

## Current release decision

**NOT READY FOR PRODUCTION OR LIVE BETTING.** PR #51 is an open draft research
change. The eight-sport ingestion registry, sport-neutral last-20 history layer,
and sport-specific simulation prototypes are implemented and covered by focused
tests. They are not a rights-cleared production data pipeline, calibrated models,
or evidence of profitability.

## Readiness by area

| Area | Implemented and tested in this branch | Still required before release |
|---|---|---|
| NHL | Normalized CSV import; shared last-20 team history; low-score feature/model prototype | Written permission for automated collection and intended use; licensed player/goalie feeds; confirmed starting goalie; shots/chances, special teams and calibration |
| NBA | Separate score Monte Carlo prototype; shared last-20 history | Rights-cleared stats provider; pace/possessions, opponent-adjusted ratings, minutes, injuries/rest and calibration. Do not use NBA.com data for gambling-related analysis |
| KHL | Normalized CSV import; shared last-20 team history; low-score feature/model prototype | Documented licensed historical/live provider; lineup, goalie and team-strength inputs; calibration |
| Football | football-data.org adapter behind explicit approval gate; shared last-20 history; low-score model prototype | Written provider approval for this application's intended public/commercial betting use; xG/xGA, lineups, tactical context and calibration |
| Tennis | Serve-point Monte Carlo prototype; shared last-20 player history | Licensed point/match data; surface-specific serve/return, opponent quality, fatigue and calibration |
| American football (NFL/NCAA) | Event-based scoring Monte Carlo prototype; shared last-20 history | Licensed historical/player/team data; NFL and NCAA must be calibrated independently; team/player availability and game-context features |
| Volleyball | Rally-level best-of-three/five Monte Carlo prototype; shared last-20 team history | Licensed match/set/rotation data; competition-specific rules and serve order; player availability and calibration |
| MLB | Overdispersed run Monte Carlo prototype with starter/bullpen components and extra-inning top/bottom halves; shared last-20 team history | Licensed pitch/batter data; verified starters, workload, bullpen availability, batting order, park/weather, calibration, and regulation half-inning modeling (current aggregate model does not represent the home team's possible 8.5-inning batting exposure) |
| Odds | Fair-odds and overround utilities | Timestamped bookmaker prices, permitted Pinnacle data if contracted, market settlement rules and archived closing prices |
| Historical data | Sport-neutral last-N builder; fail-closed Supabase three-owner views/RPC reader; conservative canonical-key backfill and insert/update trigger | Rights-cleared coverage for every sport; actual 20 completed pre-event matches per team/player; independently corroborated source rows and point-in-time timestamps |
| Features | Leakage-aware pre-event cutoff, opponent Elo context and rest gaps in shared history; sport-specific prototype inputs | Complete sport-specific features, lineup/injury verification and opponent-adjusted form |
| Models | Research simulation prototypes for all eight directions | Independent sport/league/market calibration, uncertainty, baselines and chronological walk-forward validation |
| Backtesting | Metrics and leakage checks exist | Genuine archived pre-match forecasts and odds; predeclared out-of-sample sample size; confidence intervals and benchmark comparisons |
| Quantum | QUBO portfolio selection, exact/classical baselines and optional D-Wave/IBM adapters | Repeatable hardware runs, same-instance comparisons, feasibility, cost/latency/quality. No quantum advantage is established |
| Portfolio risk | EV gate, flat 1% per-pick cap and QUBO pairwise-risk prototype | Empirical correlations, exposure/drawdown limits, settlement and stress tests |
| Product integration | Authenticated `/api/match-factor/verified-history` endpoint, verified-history adapter and last-20 builder are implemented and tested | Wire verified-only history into a real prediction/backtest path; add UI integration, source/data timestamps, missing-input disclosure, audit log and operator controls |
| Operations | Four CI workflows pass on current PR head; Supabase security/performance/health advisors report no warnings; three-owner view, RPC role and point-in-time checks pass | Independent review, production secrets, retention, scheduled licensed ingestion, monitoring, backups and rollback |
| Release | Open draft PR #51 | Review, merge approval, deployment checks, paper-trading sign-off and rollback plan |

## Non-negotiable safeguards

1. Never collect or persist provider data before rights are verified for the
   exact application, fields, storage and intended use.
2. Do not use NBA.com statistics for gambling-related analysis.
3. Do not enable NHL automated ingestion until written permission is obtained.
4. Do not enable football-data.org collection for public/commercial use until
   the provider approves the intended application and plan.
5. Reject CSV imports without source, terms/license URL and affirmative rights
   declarations for betting, storage and public/commercial use. Declarations
   are audit metadata, not proof of legal entitlement.
6. Never fabricate historical odds, forecasts, lineups, injuries, starters or
   results. Missing inputs remain missing and block affected recommendations.
7. Do not publish a pick when essential lineup, injury, goalie/pitcher, price
   or market inputs are missing; mark the candidate incomplete or NO BET.
8. Keep live betting disabled until rights, paper-trading and out-of-sample
   gates are met. Never describe a model output as guaranteed.
9. Keep quantum and classical results separate. Record benchmark, hardware,
   shots/reads, provider timing, costs, feasibility and repeated runs.
10. A QPU result is not automatically better than the classical baseline.

## Minimum go-live acceptance criteria

- Rights clearance documented for every sport, provider, data field and use.
- Complete timestamped ingestion with provenance and quality checks; no silent
  substitutions, guessed values or look-ahead leakage.
- All eight directions have independently calibrated sport-specific models
  and validation sets. NFL and NCAA calibration remain separate. Each team's
  or tennis player's 20 most recent completed pre-event matches are stored
  independently; pooled league samples do not satisfy this requirement.
- Genuine chronological walk-forward backtests and prospective paper trading
  over a sufficiently large, predeclared sample; compare against market closing
  prices and simple baselines.
- Calibration and ROI uncertainty reported; negative or inconclusive results
  are acceptable and must not be hidden.
- Portfolio exposure and drawdown controls tested under correlated-loss and
  missing-data scenarios.
- Quantum benchmarking on identical problem instances against exact and strong
  classical baselines; use quantum hardware only if repeatable practical
  benefit justifies its cost.
- User-facing interface shows data timestamp, source, missing fields,
  probability, fair odds, price, EV, uncertainty and PASS/NO BET status.
- Full CI green, independent review complete, secrets managed, monitoring and
  rollback tested.
- Paper-trading approval explicitly recorded before any live execution.

## What is actually verified now

- All four CI workflows passed on PR head `41883a85386e813090114f34f4a8129e7c201d8b`: Match-Factor history, Python checks, repository Tests and MFQ quantum simulator.
- Supabase `mfq.entity_match_history` contains 32,778 rows. Conservative v1 keys are populated for 32,769 entity identities and 31,163 event identities. Nine ambiguous NHL player identities remain unkeyed; 87 KHL player rows lack team/opponent event identifiers; 1,528 MLB event rows remain unkeyed pending doubleheader-safe reconciliation.
- A database trigger now generates the same conservative keys on future inserts/identity updates. A rollback-only insertion test confirmed key generation; a rollback-only duplicate-player-ID test confirmed ambiguous identities are left unkeyed.
- The three-owner `mfq.verified_research_facts` view currently exposes **29 score facts** from the Borussia Mönchengladbach 2025/26 pilot; `mfq.verified_score_history` exposes **58 score-only participant rows** across those events. `mfq.verified_entity_match_history` remains at **0 rows** because stats and lineup context do not have three-owner corroboration. Of the 294 OpenLigaDB/OpenFootball exact overlaps, 29 now have a third independent Wikipedia-community source; the remaining 265 two-owner facts remain excluded. Canonical keys identify entities/events; they do not prove source independence.
- The server-only history RPC is `SECURITY INVOKER`, has an empty `search_path`, requires `current_user = service_role`, and grants EXECUTE only to `service_role`. SQL checks confirm `anon` and `authenticated` cannot execute it. The RPC and Python adapter both reject records collected on/after the target date to prevent point-in-time leakage.
- Supabase security, performance and health advisors report no warnings. Only the 29 score facts with three owners are exposed; the remaining two-owner candidates and all 2026/27 current-season candidates remain blocked. No prediction/backtest entry point has yet been wired to this verified-only path.
- The 2026/27 Bundesliga pilot found 100 completed OpenLigaDB fixtures: 33 exact score overlaps with OpenFootball, 66 completed results without a second score source, and one completed fixture identity unmatched. No 2026/27 rows were promoted.
- The authenticated verified-history API route is available. The participant-history builder requires three independent owners and a separate last-20 sample per participant. The 29 score facts are stale: latest match 2026-05-16 (203 days before 2026-12-05); `ready_for_prediction` remains false. The live probability/backtest entry points do not yet consume the verified-only path.
- No rights-cleared eight-sport dataset meeting the 20-match target, live
  Pinnacle feed, profitable walk-forward result, or hardware-proven quantum
  advantage is verified here.
