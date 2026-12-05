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
| Historical data | Sport-neutral last-N builder; fail-closed Supabase two-owner views/RPC reader; conservative canonical-key backfill and insert/update trigger | Rights-cleared coverage for every sport; actual 20 completed pre-event matches per team/player; independently corroborated source rows and point-in-time timestamps |
| Features | Leakage-aware pre-event cutoff, opponent Elo context and rest gaps in shared history; sport-specific prototype inputs | Complete sport-specific features, lineup/injury verification and opponent-adjusted form |
| Models | Research simulation prototypes for all eight directions | Independent sport/league/market calibration, uncertainty, baselines and chronological walk-forward validation |
| Backtesting | Metrics and leakage checks exist | Genuine archived pre-match forecasts and odds; predeclared out-of-sample sample size; confidence intervals and benchmark comparisons |
| Quantum | QUBO portfolio selection, exact/classical baselines and optional D-Wave/IBM adapters | Repeatable hardware runs, same-instance comparisons, feasibility, cost/latency/quality. No quantum advantage is established |
| Portfolio risk | EV gate, flat 1% per-pick cap and QUBO pairwise-risk prototype | Empirical correlations, exposure/drawdown limits, settlement and stress tests |
| Product integration | Authenticated `/api/match-factor/verified-history` endpoint, verified-history adapter, last-20 builder, fail-closed `prediction_gate.py`, server-only `mfq_verified_event_facts` RPC adapter, and `verified_backtest.py` are implemented in the feature branch | Connect reviewed/calibrated sport-market engines through the gate; populate rights-cleared target facts and final-result facts; archive odds/settlements for ROI and CLV; add UI, source timestamps, audit log and operator controls |
| Operations | Two-owner adapter, structured append-only source-rights review log and rights-filtered verified views implemented in the feature branch; rights-aware offline audit tests added | Apply and verify the pending Supabase migration chain; independent review, production secrets, retention, scheduled licensed ingestion, monitoring, backups and rollback |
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

- Rights clearance documented and approved for every sport, provider, data field, collection method and intended use; commercial/public output scopes must be explicit.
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

- All four required CI workflows passed on PR head `3c3eca1256b9f1a09050a6660341ac5ae32c79e0`: Match-Factor history tests, Python checks, repository Tests and MFQ quantum simulator tests. The rights-gate suite now explicitly asserts that migrations cannot insert either approved or restricted rights decisions; only an authorized human reviewer may create those records. The repository Tests workflow also completed `deno check` on the archive Edge Function and the full Python suite. New focused coverage includes the fail-closed prediction gate, verified event-facts adapter and verified walk-forward evaluator. CI success validates code paths; it does not establish data coverage, calibration or forecast accuracy.
- Supabase `mfq.entity_match_history` contains 32,778 rows. Canonical entity keys are populated for 32,769 rows and canonical event keys for 31,250 rows. Nine NHL rows remain without a safe entity key; all 87 KHL player rows now have event keys copied from their exact, unique team-event mapping; all 1,528 MLB rows remain without event keys pending doubleheader-safe reconciliation. Ambiguous identities are not guessed.
- The canonical-key trigger and rollback-only key-generation/conflicting-player-ID tests were completed in the earlier verified work. Live Supabase already contains `trg_mfq_entity_history_canonical_keys` and its function even though migration `20261205231200_mfq_generate_canonical_history_keys_on_ingest` is absent from the migration ledger; the pending migration drops and recreates that same trigger, so schema/ledger drift must be reconciled before applying the chain. The pending backfill also leaves a player-name group unkeyed when upstream IDs conflict or are mixed between present and missing; the live audit currently finds no such mixed-ID groups. Keys identify records; they do not prove source independence.
- KHL player-event backfill is recorded in migration `20261205054158_mfq_sync_player_event_keys_from_team_rows`. It copies a key only when source, competition, season, match ID and date match exactly and the team rows resolve to one unique event key. A database trigger handles either team-first or player-first insert order; MLB remains deliberately blocked.
- The pending feature-branch migration chain now ends with a two-owner verified-view definition. Historical three-owner migration slots in the pending chain were neutralized to no-ops; the score view uses the two-owner threshold throughout, and the final reassertion migration defines all three verified views at >= 2. Earlier already-applied migrations on live Supabase may still define three owners until the full pending chain is applied.
- Fresh live two-owner coverage audit (2026-12-05): `mfq.entity_match_history` contains 32,778 rows. There are 7,348 canonical event groups across sports, but **zero** event groups have two distinct mapped upstream owner groups. By sport: FOOTBALL 3,624 events / 0 eligible; KHL 374 / 0; NBA 809 / 0; NCAA_FOOTBALL 564 / 0; NFL 750 / 0; NHL 1,195 / 0; TENNIS 5 / 0; VOLLEYBALL 27 / 0. MLB has 1,528 history rows but zero canonical event keys, so it cannot enter verified history. Multiple source IDs do not solve this: NHL/NBA/NFL duplicates still resolve to at most one owner group, while unmapped sources are excluded. This is the concrete reason the verified history views correctly return zero rows today.

- The source registry currently contains 91 sources: 82 enabled, 21 mapped to reviewed owner records across 15 owner groups. Enabled status alone does not mean a source is eligible for Match-Factor verified facts; rights and upstream independence remain separate gates.
- The local CSV importer, football-data.org adapter and OpenLigaDB season importer now require the same separate six-scope rights registry before any network fetch or persistence. CSV self-declarations alone are insufficient, and the former `FOOTBALL_DATA_USE_APPROVED` environment flag cannot bypass review. NHL automated collection remains hard-disabled.
- **Legacy rights/retention gap:** the live audit found existing raw rows from unreviewed or restricted providers (including 42 LiveScores participant rows, 55 NBA rows across observations/history, 817 KHL participant-history rows plus 25 KHL observations, 7,206 OpenFootball participant rows plus 415 observations, and 294 OpenLigaDB observations). The pending gate blocks future writes and excludes these sources from new verified views but does not purge legacy data. A separate retention review and explicit cleanup authorization are required before any such rows are used or retained beyond audit purposes.


- The verified prediction path now loads participant history and target-event facts only from server-side, rights-filtered Supabase RPCs. It requires 20 fresh two-owner matches per participant, complete sport-specific statistics, and two-owner/two-source target facts observed before kickoff. The walk-forward evaluator obtains `final_result` from the same verified-facts view at/after kickoff; callers cannot supply labels. Blocked fixtures remain visible in coverage. Tests cover missing/short/stale/single-owner data, incomplete target facts, malformed probabilities and leakage-safe scoring.

- The complete 18-migration pending chain (from `20261205230000` through `20261205242500`) was replayed in a single transaction against the live schema and rolled back successfully, including the new verified event-facts RPC. This was a dry-run only. The live migration ledger still ends at `20261205071914` (`mfq_lock_openligadb_staging_rls_append_only`). The structured-rights table, eligible-sources view, two-owner target-facts RPC and archive two-owner trigger remain absent; the pending chain has not been applied.
- After revising the operational-hold migration to remove all automated `restricted` review inserts, the exact 18-migration chain was replayed again in order in one transaction and rolled back successfully. A repository-wide scan of those pending SQL files found no `INSERT INTO mfq.source_rights_reviews`. Candidate sources with unresolved use scopes are merely disabled operationally with preliminary terms-risk notes; their formal rights status remains `unreviewed` until an authorized human reviewer records a decision. The live migration ledger and schema remain unchanged.

**Structured rights gate implemented in the feature branch, pending live migration:** `mfq.source_rights_reviews` is an append-only review log, and all three verified views now require an approved review with collection, storage, model-training, prediction-generation, public-output and commercial-use scopes. BEFORE INSERT/UPDATE triggers also enforce the gate on raw research observations, participant history and OpenLigaDB staging writes. Missing reviews fail closed. No approvals are seeded. The migration is not applied to live Supabase; the live views therefore remain ungated by this new mechanism until the full migration chain is reconciled and applied. See [SOURCE_RIGHTS.md](SOURCE_RIGHTS.md).
- OpenLigaDB and OpenFootball have 294 exact 2025/26 Bundesliga score overlaps. These meet the new two-independent-owner count, subject to the separate source-rights, provenance, event-identity and freshness checks; the live views still need the pending two-owner migration before these facts can appear.
- The Wikipedia Borussia Mönchengladbach pilot produced 29 candidate score observations that matched both existing sources. Its match rows cite Kicker reports, so Wikipedia is not accepted as a distinct upstream owner until provenance and rights are independently cleared; it is not needed to meet the two-owner minimum. The source is disabled; the 29 observations remain audit-only.
- The live Supabase verified views currently expose **0** rows in `mfq.verified_research_facts`, **0** in `mfq.verified_score_history`, and **0** in `mfq.verified_entity_match_history`. No historical fact is currently eligible for model features or backtests through the verified path.
- The feature branch defines detailed participant history through the two-argument `public.mfq_verified_history` RPC and final-score-only history through the distinct `public.mfq_verified_score_history` RPC. Both are `SECURITY INVOKER`, use an empty `search_path`, require `current_user = service_role`, and grant EXECUTE only to `service_role`. The participant adapter uses only the detailed RPC, filters requested entity keys locally, and never substitutes score-only rows. These RPC migrations are **pending** on live Supabase: the live project still has the legacy three-argument score-only `mfq_verified_history` function. The migration sequence drops that overload before creating the two-argument participant RPC, then creates the separate score RPC. Do not deploy the updated API until these migrations are applied. The RPCs and Python adapter enforce the two-owner threshold and point-in-time collection cutoff. Live prediction/backtest entry points are not yet wired to the API.
- A fresh live coverage audit found entities with at least 20 raw matches in FOOTBALL (110), KHL (22), NBA (107), NCAA_FOOTBALL (26), NFL (32) and NHL (77); TENNIS and VOLLEYBALL currently have zero such entities. These are raw single-owner/uncleared records: **zero entities across all eight directions have 20 independently verified matches**. The counts do not make those rows eligible for model use.
- Official football-source review is now documented in `SOURCE_RIGHTS.md`: OpenLigaDB's ODbL 1.0 explicitly permits commercial use with attribution; internal storage alone does not trigger share-alike, while public redistribution of a modified database does. Its API currently needs no key or registration, but the terms require caching, restrained polling and backoff. The importer now sends a contact-bearing User-Agent and retries 429/5xx. OpenFootball's repository data is CC0, but generated JSON and upstream Football.TXT country repositories are one owner group; OpenLigaDB and OpenFootball are plausible distinct owners, pending row-level provenance and human six-scope review.
- The deployed `mfq-archive` Edge Function v3 and `mfq_archive_rpc` still support only five internal sport codes and use distinct HTTPS domains plus a client-supplied `rights_verified` flag; this does not prove two independent owners. The feature branch now tracks the Edge Function source and migration `20261205242000_mfq_archive_eight_sport_two_owner_guard.sql`, which add NFL, NCAA_FOOTBALL, volleyball and MLB codes, source-ID binding, registered-provider URL checks, rights eligibility and a database-level `>=2 upstream_owner_id` gate. The migration passed a transaction-wrapped syntax check and was rolled back; it is **not applied**. The deployed Edge Function remains v3 until the full rights migration chain is reconciled and the function is explicitly deployed. The archive currently contains 0 predictions, 0 odds snapshots and 0 settlements.
- The archive credential registry contains one enabled hashed key named `render-mfq`, last used 2026-12-04 13:09 UTC. This is an archive-ingest credential, not an Odds API key. `ODDS_API_KEY` and `OPENROUTER_API_KEY` are declared as manual Render variables (`sync: false`), but their live presence/validity could not be confirmed through the available Render read interface.
- The participant-history response now distinguishes complete history from model readiness. `ready_for_prediction` requires 20 fresh pre-event matches and every sport-specific normalized field in `MODEL_REQUIRED_STATS` on every selected row; score-only rows, short samples and missing metrics fail closed. Current target-match lineups, injuries, confirmed goalies/pitchers and market-specific checks remain separate and are not yet wired into prediction entry points.
- A live Supabase comparison on 2026-12-05 found 294 exact 2025/26 Bundesliga event/fact/value matches between OpenLigaDB and OpenFootball, zero conflicting values and no 2026/27 overlaps in the currently stored observations. This is candidate reconciliation evidence only, not a verified prediction sample or rights approval; OpenLigaDB's API accuracy-risk clause and OpenFootball's row-level provenance still require authorized human review.
- The generic `team_history.py` and `features.py` research prototypes are not the verified Supabase reader and must not be treated as production betting inputs. The accepted data path is the fail-closed `verified_history.py` adapter; it currently returns no verified history.
- No sport currently has the required 20 completed, pre-event matches per team/player backed by two independent, rights-cleared owners. The live views still reflect the prior three-owner threshold until the pending migration chain is applied. No calibrated eight-sport prediction pipeline, verified walk-forward backtest, profitable result, live odds archive or hardware-proven quantum advantage is established.

- Live `mfq.openligadb_match_staging` now has RLS enabled with no client-facing policies, and its private `mfq` schema has no USAGE grant for `anon` or `authenticated`. The immutable UPDATE/DELETE trigger is installed; `service_role` has SELECT/INSERT only (UPDATE/DELETE/TRUNCATE revoked). Live verification confirms the table is empty, the trigger exists, and no client role has access. `service_role` bypasses RLS by design; no public access policy is required.


## Independent-source rights audit checkpoint — 2026-12-05

The expanded review is documented in `SOURCE_RIGHTS.md`. It identified a commercially usable historical candidate for MLB (Retrosheet), a commercially usable American-football API candidate (CollegeFootballData), feed-specific CC BY data from nflverse, and CC BY 4.0 NHL-derived analytics from Puck Nightly. These do not yet create complete two-owner verified match-history pairs. Raw NHL, NBA, KHL and volleyball facts remain blocked or lack a second independent cleared owner; tennis remains pending exact dataset provenance and official-source rights. No rights approvals or imports were performed. The source pair for football remains a candidate only pending row-level provenance and review of the OpenLigaDB accuracy-risk clause.

Additional checks narrowed the candidates further: Retrosheet is a commercially reusable MLB historical source only through its published 2025 coverage (not a current 2026 20-game/team feed); CFBD has clear commercial/model-use terms but needs row-level upstream provenance; nflverse licensing is feed-specific; Hoops Nightly and Puck Nightly license only their own derived metrics, not raw NBA/NHL feeds; Valuebetennis offers CC BY 4.0 2021–2026 results/odds but its input lineage must be resolved before independent-owner counting; Tennis Data Innovations prohibits commercial scraping/model use without a licence. See SOURCE_RIGHTS.md.



The complete 18-migration pending chain was re-run in a single transaction after adding Flashscore and UEFA restrictions; it completed successfully and was rolled back. It was re-run again after applying `20261205071914` (OpenLigaDB staging RLS/append-only hardening) and again completed successfully with `ROLLBACK`; no pending-chain schema/data changes persisted. The live migration ledger still ends at `20261205071914`. Live checks still show no rights-review table or eligibility view. Do not treat either dry-run as an applied migration.

## Live two-owner gate status — 2026-12-05

A direct `pg_get_viewdef` audit of live Supabase confirms that all three current verified views still require `count(DISTINCT upstream_owner_id) >= 3` (including the score-history join). The feature branch contains the corrected two-owner definitions, but the pending rights migration chain has not been applied. Do not lower the live threshold in isolation: the live `source_rights_reviews` table and `prediction_eligible_sources` view do not yet exist, so doing so would re-admit sources that the rights audit has restricted. Apply the reconciled migration chain only as a coordinated, reviewed schema change; no live schema change was made in this pass.


## Additional restricted sources — 2026-12-05

The pending operational-hold migration disables Flashscore/Livesport and UEFA.com pending authorized human review; it does not record formal restricted decisions. Their published terms raise material concerns about commercial/automated database and model-training use. Flashscore remains a discovery-only lead source, not a persistent data input; UEFA.com remains reference-only unless written permission is obtained. The migration is still pending and no live rows were changed.

The football-data.org connector is now explicitly marked permission-gated in the source register; its current published terms do not clearly grant the complete commercial model-training and long-term retention scopes. No token was used and no API call was made.


## Cross-sport source-rights audit completion — 2026-12-05

Detailed independent-owner and rights reports are now present for all eight
Match-Factor directions. None currently has an approved, rights-cleared
independent two-owner pair admitted to verified research or predictions:

- **Football:** OpenLigaDB + OpenFootball remain candidates only; 294 exact
  2025/26 Bundesliga event/fact/value matches were reconciled, but rights and
  row-level provenance reviews remain open.
- **NHL:** no pair; NHL.com/Sportradar share the official NHL rights ecosystem;
  SportsDataIO and MySportsFeeds require feed-level provenance and written scope.
- **NBA:** no pair; Sportradar is the official NBA statistics provider; NBA.com
  public terms prohibit gambling/commercial use absent consent; SportsDataIO's
  NBA upstream provenance remains unknown.
- **KHL:** no pair; KHL.ru/Webcaster are one owner group; Statorium is an
  independent-collection candidate but model/betting/commercial rights are not
  expressly established; Goalserve mixes direct collection and data exchange.
- **Tennis:** no pair; tour/official rights restrictions remain; Sportradar,
  TennisData.App and AcesAPI require additional rights and/or field-level
  provenance evidence.
- **American football (NFL/NCAA):** no pair; CFBD is an NCAA candidate and
  nflverse is a feed family with mixed upstream origins; SportsDataIO requires
  commercial agreement and field-level provenance.
- **Volleyball:** no pair; FIVB VIS and Volleyball World are within a shared
  rights-holder ecosystem; Genius Sports has a strong NCAA relationship but
  not equivalent FIVB competition coverage; independent API candidates need
  upstream provenance and model-use rights.
- **MLB:** no pair; Retrosheet is a commercially usable historical candidate
  through 2025 only; MLB Official Stats and Baseball Savant are one owner group;
  SportsDataIO requires agreement and field-level provenance.

Audit reports: FOOTBALL_PAIR_AUDIT_2026-12-05.md,
AMERICAN_FOOTBALL_PAIR_AUDIT_2026-12-05.md, MLB_PAIR_AUDIT_2026-12-05.md,
NHL_PAIR_AUDIT_2026-12-05.md, TENNIS_PAIR_AUDIT_2026-12-05.md,
KHL_PAIR_AUDIT_2026-12-05.md, NBA_PAIR_AUDIT_2026-12-05.md and
VOLLEYBALL_PAIR_AUDIT_2026-12-05.md. These are research assessments, not formal
legal decisions. No API credentials, trials, paid subscriptions, provider
sales enquiries, data imports, rights approvals or Supabase migrations were
initiated as part of these audits. Keep the prediction gate fail-closed.
