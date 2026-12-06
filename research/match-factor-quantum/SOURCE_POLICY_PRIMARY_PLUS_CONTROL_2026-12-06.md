# Match-Factor source policy: one Primary + one Control

**Decision date:** 2026-12-06  
**Scope:** NHL, NBA, KHL, major football, tennis, NFL, NCAA football, volleyball and MLB.  
**Status:** research policy proposal on a Draft branch. It does not approve any provider, grant data rights, enable ingestion or authorize Production changes.

## 1. Governing rule

Match-Factor uses exactly this default evidence model:

1. **Primary source:** one rights-cleared provider/feed supplies the model's routine input data.
2. **Control source:** one separately qualified source is used for scoped quality-control checks. It is not automatically merged into model features and does not silently replace Primary values.
3. **No third-source requirement.** Do not search for or require three independent publishers for every historical record. A third source may be consulted only to resolve a material dispute, not as a routine admission condition.

The Control must be independent enough for the specific audited field and period. Different vendor names, API hosts or file formats do not establish independence. If the Control shares the Primary's upstream owner, original collector, exchange or correction chain for a field, that field is **not independently controlled**; record the limitation rather than pretending it passed.

## 2. What the two sources do

### Primary
- Supplies the event, participant, result and sport-specific statistics used by the model.
- Every observation retains provider, source record ID, event key, field, observed-at time, provider revision/correction time where available, licence/rights reference and ingestion timestamp.
- Preserve the provider's raw response or permitted immutable snapshot/hash where the licence allows it.
- Missing fields remain missing. Do not substitute values from Control without a separately documented, permitted reconciliation rule.

### Control
- Checks a declared sample of Primary observations for declared fields and periods.
- The audit records sampling method, sample size, matched count, discrepancy count/rate, material discrepancies, control coverage, owner/lineage assessment, checked-at time, expiry and policy version.
- The Control is QC evidence, not a second model-feature feed.
- An absent Control observation is **not** a pass. It is reported as uncovered.
- If the Control finds a material discrepancy, quarantine the affected event/field or source window pending resolution. Do not average conflicting values or choose whichever value favours a prediction.

### Audit scope
QC is scoped, not universal. It may be stratified by competition, season, field, event type and provider update path. Higher-risk fields (starting goalies/pitchers, starting lineups, player availability, event identity, final scores and odds timestamps) receive tighter checks than low-impact descriptive fields.

The QC sample-size and discrepancy thresholds must be set before an audit, justified by the sport/field and recorded in a versioned policy. A passing sample does not prove every unobserved record is correct.

## 3. Candidate source map — not approvals

| Direction | Primary candidate(s) to qualify first | Control candidate(s) to qualify | Current blocker / boundary |
|---|---|---|---|
| NHL | SportsDataIO deep feed; Goalserve as alternate | MySportsFeeds is the most plausible separate-collection lead; official NHL stats only for fields where Primary lineage is demonstrably separate | No provider approved. SportsDataIO/Goalserve rights, field lineage and historical point-in-time snapshots need contract/sample proof. Do not treat NHL.com or Sportradar as independent when they share official NHL collection/correction lineage. Confirmed goalie state is essential. |
| NBA | SportsDataIO deep feed; Goalserve alternate | MySportsFeeds independent-collection lead; NBA.com only as a conditional official reference | No provider approved. NBA.com-derived mirrors are one lineage. Do not use NBA.com data for gambling-related analysis under the existing project safeguard. Need possessions/pace, player minutes, availability and historical snapshots. |
| KHL | Goalserve or Statorium only as technical candidates; official KHL endpoints as a reference route | No qualified independent Control identified yet | Pause automated/public ingestion pending legal review and written model, storage, betting and QC rights. KHL REST and Webcaster are one official owner group, not two controls. |
| Major football | Goalserve or SportsDataIO, chosen per competition and required fields | OpenLigaDB for eligible competitions as a community-entered result cross-check; a separately collected licensed provider for lineups/statistics | No universal provider. Exact competition coverage, field lineage, commercial/model rights and point-in-time lineups/xG/odds must be proven. WFD bulk/commercial rights need written clarification. OpenLigaDB coverage must be verified season by season. |
| Tennis | Sportradar for documented ATP/Challenger tiers; Goalserve or SportsDataIO alternatives by tour | A separately collected provider with event/point-level lineage; Cito sample only for its verified licensed sample scope | No provider approved. Separate ATP, WTA, Challenger, WTA 125 and ITF coverage. Sackmann and Live Tennis non-commercial datasets are excluded from commercial production. |
| NFL | SportsDataIO or Goalserve, after exact field qualification | MySportsFeeds independent-collection lead; official GSIS/Genius only if source lineage permits | No provider approved. Inactive lists, depth charts, play-by-play corrections and historical as-of snapshots need proof. |
| NCAA football | CollegeFootballData (CFBD) is the first rights-capable candidate; Goalserve alternate | A separately collected source such as a qualified MySportsFeeds/other feed, only after NCAA field-level lineage proof | CFBD terms are commercially promising for permitted cached/model use, but do not guarantee completeness or independent provenance. Do not reuse NFL calibration or assume NFL provider coverage applies. |
| Volleyball | Goalserve only for fixtures, scores, odds and standings at currently documented depth | No qualified deep-statistics Control identified yet; FIVB VIS is conditional on scorer/source independence and rights | Do not feed player/rotation/rally features from a schedule-and-score-only product. Need licensed set/point/rotation data and a separately qualified control. |
| MLB | SportsDataIO deep feed; Goalserve alternate after pitch-level sample | Retrosheet for covered historical event fields, with required attribution; not a live control | No provider approved. Verify starting pitchers, batting order, pitch-level fields, corrections, park/weather and rights. Retrosheet is historical only and its coverage/accuracy limitations must remain visible. |

A candidate can be Primary in one competition/field and Control in another only where its actual field-level collection lineage and rights support that exact role. Do not promote a provider because it has a broad sport list.

## 4. Qualification checklist before enabling a source

For each Primary and Control pairing, obtain and record:

- Exact provider, product, endpoint, competition, season and fields.
- Binding rights for automated collection, private storage, backtesting, feature engineering, model training, derived commercial predictions, betting analytics/decision-support and QC comparison.
- Rights to retain permitted raw snapshots, audit evidence and derived outputs after termination.
- Field-level upstream owner, original collector, subcontractors/exchanges and correction path.
- Sample payloads and coverage tests for the actual required fields.
- Update cadence, event-time semantics, observed-at timestamps, revision/correction timestamps and historical as-of limitations.
- Control independence assessment for each field group, not just the provider brand.
- QC sampling policy, discrepancy thresholds, escalation and expiry.
- Deletion, retention, rate-limit and redistribution obligations.

A public website, free endpoint, package licence or repository licence is not by itself proof that the underlying sports data may be collected, stored or used in a commercial betting model.

## 5. Historical data and model-readiness boundary

The Primary feed supplies historical match rows. Control performs scoped QC; it does not create historical data that Primary never captured.

For historical pre-match reconstruction:
- use only information actually available before the target event;
- require a trustworthy event-time or observation-time trail for lineups, injuries, starters, odds and other time-sensitive fields;
- mark unavailable historical features as missing;
- never infer a past lineup or injury state from a current endpoint;
- never fabricate historical odds or point-in-time snapshots.

The current requirement of 20 completed pre-event matches per team/player is a **model sample requirement**, not a Control sample requirement. It remains subject to sport-specific feature completeness and freshness. A model must not be declared ready merely because 20 score rows exist.

## 6. Failure handling

- Primary unavailable: affected prediction is blocked or marked incomplete.
- Control unavailable/insufficient coverage: QC status is pending/expired, not pass.
- Material discrepancy: quarantine affected scope; preserve both observations and investigate.
- Shared upstream discovered: mark that field pairing non-independent and find another Control or explicitly leave the field without independent QC.
- Rights unclear or expired: do not ingest or use the affected data.
- Missing lineup/goalie/pitcher/odds inputs essential to a market: NO BET.

## 7. Current implementation and next engineering work

The research branch already contains a Primary/Control/QC architecture in the verified-data gate and related Supabase migrations. It expects source IDs/owners, rights status, an audit ID, QC status, sample counts, discrepancy thresholds, timestamps and expiry. This is the intended shape for the one-Primary/one-Control rule.

However:
- the live Production database has not had these pending branch migrations applied;
- no Primary/Control assignments or QC audits are approved in Production;
- the verified participant-history table currently has zero rows;
- score-only verified history and verified facts do not amount to a complete pre-match feature history;
- no sport is currently approved for live betting.

### 7.1 Deployed sports data connector — technical feed, not a rights approval

The Render service `match-factor-sports-data` is live from `WalrusQuant/sports-leader-mcp`, version 0.10.1 (deployed commit `2b7b9b3`). Its current documented surface is 43 live-data tools plus 11 research-lab tools (54 total), covering 30 verified leagues across 11 sports. Live-data capabilities include schedules/scoreboards, game summaries and plays, team/player statistics and game logs, injuries, odds, standings, rankings and news. A public historical Parquet export is documented for MLB, NBA, NFL, NHL, NCAA FBS football and men's Division I college basketball from the 2021 season through the current season.

This is an acquisition/normalization layer, **not 54 independent data sources** and not automatically a data owner. The README documents ESPN as the main upstream for live sports endpoints and identifies separate upstreams for some fields (for example NHL goalies/shift charts). Qualification must therefore be field-by-field:
- record the actual upstream owner and endpoint for every field;
- treat ESPN-derived mirrors and ESPN-backed endpoints as one lineage for Control purposes;
- keep the historical export's documented limitations visible (older scoreboard days omit period scores, records, odds and broadcasts; no historical odds store is claimed by the research lab);
- do not assume that the repository's MIT software licence grants rights to underlying ESPN or other sports data;
- use only in research/staging until upstream collection, storage, historical retention, commercial model and betting-analytics rights are established.

The Render deployment is confirmed live, but the service's MCP tools are not yet wired into the Match-Factor ingestion pipeline. No automatic import into verified history is claimed here.

### 7.2 Tavily discovery run — candidates only

On 2026-12-06, the AI HUB Render service passed a live Tavily API smoke test and completed a new one-shot discovery batch. The append-only candidate ledger increased from 38 to 47 rows (30 to 37 distinct domains): 9 new candidate URLs were stored across 6 of 8 directions (NHL, NBA, KHL, tennis, volleyball and MLB). This batch returned no stored candidates for major football or American football.

The returned set includes low-confidence or unsuitable leads (for example a YouTube video, Grokipedia summary and generic tool page). These are discovery leads only: they are not accepted sports data, not rights-cleared, not independently QC-verified and not eligible for model features, backtests or predictions. Tavily is a discovery/search layer, not a sports-data owner.

### 7.3 OpenLigaDB import status

The OpenLigaDB API is publicly accessible without an API key and its retrieved database is licensed under ODbL 1.0, including commercial use subject to attribution and share-alike requirements for publicly distributed modified databases. Its own documentation says records are community-entered, not editorially reviewed, and coverage varies by competition/season; it has no immutable historical snapshots. The service asks clients to poll its last-change endpoint, cache results and respect its fair-use limits.

The Production staging table `mfq.openligadb_match_staging` currently contains **0 rows**. The source is registered but has not yet been imported. Treat it as a result-history candidate/control only for competitions and seasons whose coverage has been sampled; do not infer lineup, injury, odds or other point-in-time features from it.

Next steps, in order:
1. Build a non-production adapter for the deployed sports-leader MCP service and retrieve a bounded sample (one league/season per supported sport) with full source lineage and timestamps.
2. Qualify underlying data rights and historical as-of coverage before persisting any of those records as model inputs.
3. Complete provider qualification for one sport/competition at a time, beginning with fields that can actually be licensed and time-stamped.
4. Approve one Primary and one Control only after rights and lineage evidence are reviewed.
5. Build a small, reproducible pilot and measure missingness, coverage, discrepancy and correction lag.
6. Only then enable that source pair in a non-production ingestion environment.
7. Connect a sport-specific model only when its required inputs and point-in-time history are available; calibrate chronologically before paper trading.

## 8. Supersession

This document supersedes any earlier Match-Factor research note that says three independent sources are required for every historical fact or record. The operating policy is **one Primary source plus one independent Control source for scoped QC**. Historical audit notes may still describe how many publishers were inspected in a particular research exercise; those counts are not the production admission rule.
