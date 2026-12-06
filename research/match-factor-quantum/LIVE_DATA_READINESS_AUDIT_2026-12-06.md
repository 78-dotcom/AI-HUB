# Match-Factor live data readiness audit — 2026-12-06

## Executive result

This is a read-only audit of the connected Production Supabase project, Render services, GitHub PR chain and the current source qualification research. No Production writes, migrations, deployments, provider registrations, purchases or source promotions were performed.

**The corpus is larger than the verified corpus.** Production contains 32,778 participant-history rows, but the live verified participant-history view returns zero rows. The live verified score-history view returns 588 rows and the live verified-facts view returns 294 rows; both are exclusively FOOTBALL. This is not sufficient coverage for any of the project's eight directions: NHL, NBA, KHL, major football, tennis, American football (NFL and NCAA), volleyball and MLB. The verified participant-history view returns zero rows across all eight; verified score/fact rows currently exist only for major football. No direction is model-ready.

## 1. Production Supabase snapshot

Project: `qklegntwetagsgdctrlr` (EU West, PostgreSQL 17).

| Object | Live count / state |
|---|---:|
| `mfq.research_sources` | 93 source records |
| `mfq.source_owner_registry` | 20 owner records |
| `mfq.tavily_discovery_candidates` | 47 candidate rows |
| `mfq.research_observations` | 1,244 observations |
| `mfq.entity_match_history` | 32,778 history rows |
| `mfq.openligadb_match_staging` | 0 rows |
| `mfq.verified_entity_match_history` | **0 rows** |
| `mfq.verified_score_history` | 588 rows |
| `mfq.verified_research_facts` | 294 rows |

### Source-owner mapping is incomplete

Of the 93 registered source records, only 29 have an `upstream_owner_id`; 64 have no mapped upstream owner. Of the 93, 56 enabled sources still have no owner mapping. These entries cannot prove independent ownership and must fail closed under the new Primary/Control policy. The 20 rows in `source_owner_registry` do not mean every source is mapped to one of them.

After normalizing the current `sport_scope` tokens, the source registry has records in all eight directions. Counts overlap because many sources cover multiple directions:

| Direction | Registered source records | Enabled | Enabled A-primary tier |
|---|---:|---:|---:|
| NHL | 32 | 29 | 2 |
| NBA | 32 | 26 | **0** |
| KHL | 17 | 14 | 2 |
| Major football | 39 | 33 | 1 |
| Tennis | 32 | 28 | 3 |
| American football | 14 | 12 | 3 |
| Volleyball | 8 | 5 | 2 |
| MLB | 9 | 8 | 2 |

These are registry classifications, not rights approvals or verified independent providers. NBA.com Stats, NBA.com Game Recaps and the NBA Official Injury Report are all disabled in Production pending rights clearance. The enabled BoxScore Lab NBA CSV entry says its data is derived from NBA Stats and has no mapped upstream owner; do not count it as an independent Control.

A second read-only grouping by mapped upstream owner shows the actual independent-owner gap:

| Direction | Enabled mapped source records | Distinct enabled owners | Primary-tier owners | Secondary-tier owners |
|---|---:|---:|---:|---:|
| NHL | 2 | **1** | 1 | 0 |
| NBA | **0** | **0** | 0 | 0 |
| KHL | 2 | **1** | 1 | 0 |
| Major football | 3 | 3 | 1 | 1 |
| Tennis | 3 | 3 | 3 | 0 |
| American football | 5 | 4 | 3 | 2 |
| Volleyball | 2 | **1** | 1 | 0 |
| MLB | 3 | 2 | 1 | 1 |

NHL.com and NHL EDGE share one upstream owner; KHL.ru and KHL Webcaster share one owner; FIVB VIS and Volleyball World share one owner. These pairs are not independent Control sources. The registry currently has no mapped, enabled NBA source owner. Even where two or more owners exist, rights approval, exact field assignment and passing QC are still absent in Production.

### Raw participant-history distribution

| Direction | Rows | Events (distinct match IDs) | Source records |
|---|---:|---:|---:|
| FOOTBALL | 7,248 | 3,624 | 2 |
| KHL | 835 | 374 | 3 |
| MLB | 1,528 | 798 | 2 |
| NBA | 9,679 | 1,153 | 2 |
| NCAA_FOOTBALL | 689 | 564 | 2 |
| NFL | 1,501 | 751 | 2 |
| NHL | 11,236 | 881 | 4 |
| TENNIS | 10 | 5 | 1 |
| VOLLEYBALL | 52 | 25 | 1 |
| **Total** | **32,778** | — | — |

The `quality_status` field has 468 rows marked `cross_checked` and 32,310 marked `single_source`. Treat `cross_checked` as a legacy row label, not as proof of a passing independent-owner QC audit. The current live verified participant-history view requires non-null canonical event/entity keys, enabled source records with mapped upstream-owner IDs, at least two distinct owner IDs, and agreement across grouped fields. It currently returns zero rows.

### Verified views are football-only

- `mfq.verified_score_history`: 588 rows, 294 distinct events, all `FOOTBALL`.
- `mfq.verified_research_facts`: 294 rows, 294 distinct canonical facts, all `FOOTBALL`.
- No verified score-history rows currently exist for NHL, NBA, KHL, tennis, volleyball, MLB, NFL or NCAA football.

The 588 score-history rows are two team-perspective rows per 294 football events; they are not 588 independent games.

### Important source-lineage warning

Examples of current history labels and row counts:

- NHL: 9,607 rows labelled Sportsleader Data Releases; 1,581 labelled Sportsleader MCP; 40 PlayerWON; 8 NHL.com.
- NBA: 9,635 rows labelled Sportsleader MCP; 44 NBA.com.
- KHL: 813 KHL Webcaster; 18 Silasporta; 4 KHL.ru.
- Football: 7,206 OpenFootball; 42 LiveScores.
- MLB: 1,500 Sportsleader MCP; 28 MLB Official Stats.
- Tennis: 10 TennisExplorer.
- Volleyball: 52 Volleyball.it.

These source labels are not a count of independent upstream owners. Sportsleader Data Releases and Sportsleader MCP are documented as wrappers/convenience distribution paths over ESPN and other named public providers; they must not be counted as independent from the upstream records they reproduce. NBA.com-origin data is excluded from betting analysis under the project's existing restriction. The current source registry has no mapped owner for the Sportsleader MCP source record.

There is also a provenance reconciliation item: the research policy note describes the hosted Sportsleader MCP tools as not yet wired into the Match-Factor ingestion pipeline, while Production history already contains rows labelled with that hosted endpoint. Reconcile the actual import job, retrieval logs and row-level provenance before relying on those labels.

## 2. Live schema is behind the current Draft source policy

The Production migration ledger currently ends at `20261205155933_mfq_align_verified_views_two_owner_threshold`.

The following pending migration families are **not present** in the live Production migration ledger:

- PR #52: Primary + Control/QC schema and scoped source-role assignments.
- PR #58: event-time assignment and verified-read gates.
- PR #60: full-UTC-day participant assignment coverage, effective-time fact checks and matching Control observations.
- PR #61: policy documentation only.

Read-only checks also show that `mfq.source_quality_audits`, `mfq.source_role_assignments` and `mfq.source_rights_reviews` do not exist in Production yet. Do not assign Primary/Control roles or claim the new QC/rights model is active in Production. The Draft PR chain has successful CI runs on the inspected heads, but passing CI is not a Production migration or release approval.

### Draft field-level lineage work — PR #65

PR #65 extends the pending migration chain with append-only source-homogeneous participant batch manifests, exact-path Primary/Control field evidence, a single-history as-of RPC and a bounded bulk history RPC. The bulk reader returns up to 20 rows per participant only when every requested field has exactly one valid pair. Python reconstructs model features from Primary field values and independently validates all required paths. Parent-row JSON and SQLite fallback remain excluded from the prediction path.

This work is still Draft and CI-only. On PR #65 head `8c6119973c7697237f5726fa63f0384f4f404447`, push and pull-request workflows passed, including the complete isolated Supabase migration replay and database behavior tests. It does not change the Production snapshot above, does not create source rights, does not promote any provider, and has not ingested source-specific field batches. Keep the Production prediction gate blocked until the complete migration chain is reviewed, explicitly approved and applied, then qualifying source-specific batches are collected under approved rights.

## 3. Tavily and Render status

### Tavily discovery

- Candidate ledger: 62 rows, 47 distinct domains, 62 unique URLs and 56 unique titles, spanning all eight directions overall.
- **0 of 62 rows have a populated `published_date` field.**
- Append windows: 38 candidates across all eight directions on 2026-12-05 15:00 UTC; 9 across six directions on 2026-12-06 16:00 UTC; 15 across five directions on 2026-12-06 19:00 UTC.
- The two latest append windows are partial. The candidate ledger stores only returned candidates, not one row per attempted direction, so the database alone cannot distinguish an unrequested direction from a successful zero-result search or a failed search. Per-direction statuses are returned by the endpoint but are not persisted.
- **Draft PR #66** (head `353879f06f989247492b414a71d2f020210dfdbb`) forces every public discovery request to search all eight fixed directions; a client cannot narrow the sweep. Query set `open-license-and-rights-v2` prioritizes open-license/commercial-use candidates while retaining official-domain terms checks, including NBA.com. Tests assert that a legacy request containing only `NBA` still triggers all eight. Its pull-request workflow passed. This change is not deployed and adds no Production migration or data write. A durable per-direction run-audit ledger remains a follow-up.
- Tavily API key name is present in the AI-HUB Render environment; the value was not accessed. Render logs show the 2026-12-06 startup Tavily smoke test passed (one result, response time 1.28s).
- Candidate records remain discovery leads only. No rights approval or sports-fact ingestion follows from a successful search.

The authenticated discovery endpoint is `POST /api/search/mfq-discover`; the code requires an authenticated application session. The one-shot startup discovery path runs only when `MFQ_TAVILY_DISCOVERY_AUTORUN=1`. The current environment contains the variable name, but its value was not exposed during this audit. No attempt was made to bypass the session requirement.

The OpenLigaDB source registry entry is enabled at tier `C_community`, but `mfq.openligadb_match_staging` contains 0 rows. Its ODbL 1.0 license permits commercial use with attribution, but the API terms warn against using the data where incorrect entries could cause harm. Keep it as fixture discovery/non-decisive cross-check only until independent validation and the point-in-time data path are established.

### Sportsleader MCP

Render service `match-factor-sports-data` is live on the Free plan from `WalrusQuant/sports-leader-mcp`, deployed commit `2b7b9b3`, version 0.10.1. The endpoint is `https://match-factor-sports-data.onrender.com/mcp`. It is a technical acquisition/normalization layer, not an independent source owner. Its documented live feeds use ESPN as a principal upstream and its historical Parquet exports are convenience copies of ESPN and named public providers. The software's MIT licence does not grant rights to the underlying sports data. No provider rights were approved by this deployment.

## 4. Provider qualification findings from current first-party documentation

### Conditional candidates

**NCAA football — CollegeFootballData (CFBD).** Its Terms effective 2026-08-12 expressly permit commercial use, private caching/retention, historical analysis, backtesting, feature engineering, model training and commercial derived predictions, while prohibiting raw-data redistribution. The terms do not guarantee completeness, stable identifiers, correction timestamps or any specific endpoint field. Upstream provenance is not fully disclosed. Treat CFBD as a strong conditional Primary candidate for NCAA football only; it is not yet a qualified independent Control.  
Reference: https://collegefootballdata.com/terms

**MLB — Retrosheet.** Its official homepage lists the latest release as 2025-11-27, with complete AL/NL play-by-play coverage for 1910–2025 and box-score coverage through 2024 for the AL/NL. CSV daily logs and parsed play-by-play are downloadable. Retrosheet expressly permits commercial products with its prominent attribution statement, but disclaims accuracy guarantees and liability; some play-by-play records are deduced and later corrected. This is a high-priority historical Primary candidate, not a current 2026 feed, and still requires an independent Control.  
References: https://www.retrosheet.org/downloads/csvdownloads.html ; https://www.retrosheet.org/downloads/csvoverview.html

**Tennis — tennis-api.com.** First-party documentation describes ATP/WTA completed-match results across supported levels, including Challengers and ITF, plus historical odds and point-by-point records with variable match coverage. The provider's upstream owner, applicable commercial/betting rights, correction history and immutable point-in-time semantics still require evidence. Treat as one conditional provider lead, not an approved source.  
Reference: https://docs.tennis-api.com/results

**SportsDataIO — NHL/NBA/MLB/NFL/CFB.** Commercial licences can permit data storage, model inputs and derived analytics, but pricing is scoped by league, feeds and use case. Its Discovery Lab is for personal/non-commercial use only and must not be used for a commercial Match-Factor product. Historical feeds become static after the season; historical injury status changes and historical depth charts are not retained, and some betting feeds provide closing rather than full movement history. Strong conditional commercial-provider candidate, not a free production source.  
References: https://sportsdata.io/help/data-rights-and-licensing-questions ; https://sportsdata.io/help/historical-data-integration-guide ; https://sportsdata.io/pricing

**Volleyball — FIVB VIS.** Official documentation exposes lineups, set and match statistics, rallies and event data. FIVB VIS and Volleyball World are one upstream owner group in the current owner registry, not two independent confirmations. Rights to automated collection, storage and model use still need confirmation.  
References: https://www.fivb.org/VisSDK/VisWebService/webindex.html ; https://www.fivb.org/VisSDK/VisWebService/VolleyLiveExportOption.html

### Exclusions / holds

- **NBA.com statistics:** NBA Terms section 9 restricts NBA Statistics to legitimate news reporting or private non-commercial use and expressly prohibits gambling-related use. The NBA Stats FAQ says statistics are not available for download. Do not use NBA.com data for Match-Factor betting analysis.  
  References: https://www.nba.com/termsofuse ; https://www.nba.com/stats/help/faq
- **KHL:** no qualified independent Control has been identified. Keep automated collection on hold pending written legal basis and field-level provenance. KHL.ru and Webcaster are the same official owner group.
- **StatsBomb Open Data:** valuable event/lineup data for selected football competitions, but the published repository describes it as data shared for research and analytics; do not treat it as blanket commercial/betting model rights.  
  Reference: https://github.com/hudl/open-data
- **OpenLigaDB:** potentially useful score-only community cross-check under ODbL 1.0, but its current Production staging table is empty, it has no immutable historical snapshots, and coverage/accuracy varies by competition and season.

## 5. Immediate engineering priorities

1. **Do not backfill verified views from legacy status labels.** First resolve canonical keys, source-owner mappings and field-level lineage for the 32,778 historical rows.
2. **Reconcile the Sportsleader ingestion provenance.** Identify the exact job/API calls and map every imported field to ESPN or another actual upstream owner. Mirrors and wrappers inherit the same lineage.
3. **Finish and review the Draft migration chain** (#51 → #52 → #58 → #60 → #61) on its intended integration base. Keep Production unchanged until the complete chain, security grants, temporal semantics and all CI tests are reviewed together.
4. **Run one bounded non-production qualification pilot** with a single competition and a small sample. Record raw response/hash, source event ID, field-level owner, observed-at time, effective time, correction/revision time, rights reference and missingness.
5. **Prioritize candidates by usable rights and data depth:** CFBD for NCAA football; Retrosheet for historical MLB; one licensed commercial feed for NHL/NBA; a separately qualified tennis provider; hold KHL; treat volleyball as schedule/results-only until deep statistics and rights are established.
6. **Keep the model gate closed** for any sport lacking its required 20 complete pre-event matches per entity, point-in-time features, approved Primary, scoped Control QC and chronological calibration evidence.

## Audit boundary

This audit used read-only GitHub, Supabase and Render inspection plus first-party public documentation. No Production data was changed, no migration was applied, no service was redeployed, no provider account or subscription was opened, no secret value was read, and no data source was promoted.
