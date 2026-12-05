# Provider field-gap register — 2026-12-05

## Status

Research-only register on `mfq/primary-control-source-gate`. No provider is approved, no API key/trial/account was opened, no data was ingested, and no production action was taken.

## Fixed operating contract

- For each participant, use that team's or player's **20 most recent completed matches** before the target prediction cutoff.
- Build histories separately per team/player. Do not pool teams, opponents, players, competitions or seasons to fill a shortfall.
- Each historical row comes from one rights-approved primary source.
- One genuinely independent control resource audits the primary feed. It is not automatically a second model-feature feed and does not become independent merely because its vendor name differs.
- The control resource performs a reproducible, configurable QC sample plus targeted rechecks; it is not assumed to duplicate every primary row. The 20-match model window and QC `min_sample_size` are separate controls. Record audit scope, sample-selection method, denominator, checked fields and missing coverage; never mark an unchecked observation as passed.
- A material mismatch blocks the affected row/field/scope until resolved. No third provider is added to make a row look verified.
- A 20-match model window and the QC audit's configurable `min_sample_size` are separate controls. Do not reuse one number as the other.
- All historical pre-match context must be point-in-time correct. Current-state injuries, depth charts, lineups, projected/confirmed starters and current odds cannot be projected backwards into old matches.

## Official NHL/NBA reference candidates

- NHL.com states that historical player/team/game statistics and box scores extend back to 1917. Sportradar documents NHL history from 2013, detailed game feeds and a daily change log; its NHL API describes official NHL data collected by on-venue statisticians and monitored by Sportradar staff. These are technically strong reference sources, but not automatically independent from a primary feed using official NHL distribution.
- NBA.com/Stats states that official box scores extend back to 1946-47. Sportradar documents NBA history from 2013 and official NBA data from 2017, with game summaries, box scores, play-by-play and a daily change log. NBA.com/Sportradar are conditional control candidates only if the selected primary's upstream owner and correction path are demonstrably separate.
- A daily change log is not itself an immutable revision archive or proof of historical as-of reconstruction.

Sources: https://www.nhl.com/news/nhl-historical-stats-press-release-291394420 ; https://developer.sportradar.com/ice-hockey/docs/nhl-ig-historical-data ; https://developer.sportradar.com/ice-hockey/docs/nhl-ig-api-basics ; https://pr.nba.com/nba-stats-sap/ ; https://developer.sportradar.com/basketball/docs/nba-ig-historical-data

## Provider × field gaps

| Sport | Primary candidate evidence | Control candidate evidence | 20-match history / critical gaps | Current disposition |
|---|---|---|---|---|
| NHL | SportsDataIO documents box scores, play-by-play, injuries, goalie status and line combinations; Goalserve advertises hockey history since 2010 and broad NHL coverage. | MySportsFeeds is a possible independent collection operation; exact API rights and field lineage unresolved. | Need 20 completed game rows per team with opponent, shots/chances, special teams, goalie performance and player context. SportsDataIO historical guide does not retain historical depth charts or intermediate injury states; confirm whether game-start injury snapshot and goalie/lineup state are sufficient for each feature. Goalserve immutable as-of history and confirmed-goalie state are unproven. | No approval. Historical form may be technically possible; historical pregame lineup/injury reconstruction remains blocked pending field proof. |
| NBA | SportsDataIO documents starting-lineup workflow, injuries, box scores and play-by-play; Goalserve advertises NBA history. | MySportsFeeds candidate; Goalserve only if field-specific upstream is distinct. | Need 20 games per team/player with pace, possessions, ratings, usage/role and opponent strength. SportsDataIO depth charts are current-state and historical injury granularity between games is not retained; prior lineup/availability snapshots and corrections are not reconstructible from the archive alone. | No approval. Do not infer past starters/injuries from present-day state. |
| KHL | KHL.ru official statistics is the strongest technical reference; Goalserve advertises KHL historical hockey data since 2010 and scores/stats/lineups; Statorium documents KHL results, player/team stats, lineups and goalie stats on request. | KHL.ru can be used as an official reference, but not assumed independent if the primary derives from KHL's official distribution. Statorium is a possible control only after field-level collection lineage and QC rights review. | Need 20 games per team/player, including shots, power play/penalty kill, goalie metrics, confirmed starter state and lineups as known pregame. Official KHL rules identify KHL's Statistics and Analytics Department and STM/statistic crews as the official statistics process; public REST docs are community-maintained, and commercial model/QC rights and historical point-in-time snapshots remain unproven. | No approval. KHL.ru is a technical reference candidate; Goalserve broad candidate; Statorium conditional control candidate. |
| Major football | Goalserve broad competition coverage; SportsDataIO selected competitions with confirmed XI/bench workflow. | OpenFootball for historical fixtures/results; Statorium or another named feed only where field provenance/rights are proven. | Need 20 matches per team/player with opponent strength at match date, xG, shots, lineups/bench, formation, injuries, cards/corners and odds snapshots. Competition-by-competition coverage and historical pre-kickoff lineup/injury states remain unproven. | No approval. No universal provider; qualify by competition × field. |
| Tennis | Sportradar tiered ATP/Challenger/WTA coverage; Goalserve ATP/WTA/Grand Slam point-by-point claims; TennisData.App alternative. | TennisData.App or Sportradar may serve a control role only if upstream and rights are independently established for the exact tour/event. | Need 20 matches per player, surface-specific serve/return stats, opponent strength, rest/travel, retirement/walkover semantics and pre-match player status. Challenger/ITF/qualifier depth and event-level source overlap need proof. | No approval. Tour/tier/event coverage must be explicit. |
| NFL / NCAA football | SportsDataIO for NFL depth/injury feeds; CFBD rights candidate for NCAA stats/PBP; Goalserve alternate. | MySportsFeeds/nflverse for selected NFL fields; CFBD only when not also primary and upstream independence is evidenced. | Need 20 games per team/player with play-level efficiency, opponent strength, availability/inactive status, depth chart and snap context. SportsDataIO's reviewed CFB workflow lacks lineup/depth-chart feed; current vs historical states must be separated. | No approval. NFL and NCAA require separate feed qualification despite grouped model direction. |
| Volleyball | Goalserve confirms fixtures, scores, odds and standings; deeper player/lineup stats not established. | Statorium, Genius Sports (NCAA-specific), FIVB VIS only for licensed competitions/fields. | Need 20 matches per team/player with set/point events, serve/receive/attack/block efficiency, rotations, lineups and player availability. Public Goalserve docs do not establish this deep-stat feed. | No approval. Not prediction-ready for deep player/team-stat model from current public evidence. |
| MLB | SportsDataIO current deep feed with pitch-by-pitch PBP, starters and lineups; Goalserve alternative; Retrosheet historical event files. | Retrosheet historical control with required attribution; MySportsFeeds current-feed candidate subject to rights/lineage. | Need 20 games per team/player with starter/pitch-level data, bullpen usage, batting order, park factors and historical lineup snapshots. SportsDataIO archive has no prior revision trail/as-of query; Retrosheet is historical, not live, and coverage varies by era. | No approval. Retrosheet may support selected historical QC fields only. |

## Mandatory field evidence checklist

For every provider and every sport/competition, record each item as `documented`, `sample-verified`, `contract-confirmed`, or `not-established`:

1. Stable event, team and player identifiers; postponement/reschedule identity.
2. Exactly 20 most recent completed matches available per participant, without gaps hidden by deduplication.
3. Event date/time and original scheduled start, including timezone and changes.
4. Final result and full score; overtime/tiebreak/retirement/walkover semantics.
5. Opponent identity and a reproducible opponent-strength snapshot at that historical date.
6. Team/player box score and sport-specific advanced metrics.
7. Historical lineup/starting status as known before each match, with timestamp and confirmed/projected distinction.
8. Injury/availability state as known before each match, including source timestamp and status transitions.
9. Sport-specific starters: confirmed NHL goalie, MLB starting pitcher, NFL/NCAA inactive/depth status, tennis player status, volleyball lineup/rotation.
10. Odds and market state with bookmaker, market, price, observation time, opening/closing or full movement history as required.
11. Data corrections, revision history, point-in-time reconstruction and late-correction policy.
12. Field-level provenance: original collector, upstream owner, upstream exchange/reseller, rights holder and correction source.
13. Express rights for primary ingestion or control QC, as applicable; storage, historical analysis, model training, betting decision-support, derived commercial outputs and audit-evidence retention.
14. Rate limits, update cadence, outage handling, retention and deletion/termination terms.

## QC procedure for a 20-match window

1. Select the participant's 20 latest completed events strictly before the target cutoff from the primary source.
2. Canonicalize event and participant identity; reject duplicate, ambiguous, postponed/rescheduled or conflicting event keys until reconciled.
3. Apply the approved QC policy: select a representative sample from the primary history window using the configured `min_sample_size`, and add targeted checks for critical fields, anomalies and material changes. The sample-selection method must be reproducible and recorded.
4. Query the independent control resource for the selected events and exact fields within its licensed scope. Compare event identity, competition, scheduled time, final score and shared model-critical fields. Preserve raw denominators and discrepancy references.
5. Do not fill missing primary values with control values. The control resource validates the primary feed; it does not silently replace it or become a second feature feed.
6. Quarantine material discrepancies and mark absent control coverage as `not_checked`. A control audit performed after the target event cannot validate a historical prediction cutoff.
7. Confirm that all 20 matches have complete required primary statistics and that the applicable source/sport/competition/field-group control audit is current, passing and valid at the target prediction cutoff. If the primary history is incomplete, return `history_incomplete`; if QC is missing, stale, failed or under-sampled, return `qc_incomplete`; never `ready_for_prediction`.
8. Separately verify pre-match historical context availability. A final box score does not prove that the historical lineup/injury/odds state is known.
9. Freeze the exact sample, timestamps, source IDs, control audit IDs and policy version used for the prediction snapshot.

## Evidence newly added in this revision

- SportsDataIO Historical Data Integration Guide: https://sportsdata.io/help/historical-data-integration-guide
  - Archive stores the latest revision, not prior versions or point-in-time snapshots; no as-of query.
  - Historical injury data is a game-start snapshot; between-game practice/status changes are not retained.
  - Depth charts are current-state only.
  - Historical odds line movement is a stated exception.
- Goalserve API Reference: https://documentation.goalserve.com/
  - Current response exposes update timestamps; public docs reviewed do not prove an immutable historical revision archive or as-of query.

## Release gate

No sport/competition becomes prediction-ready until:
- primary rights are approved for the exact fields and uses;
- independent control rights and field-level upstream independence are approved;
- a real 20-match-per-participant sample passes the field completeness and QC procedure;
- all historical pre-match feature timestamps are defensible;
- calibration, walk-forward backtests and prospective paper trading pass their separate gates.

No vendor contact, trial, subscription, API key, ingestion, migration, deployment or merge is authorized by this document.


## Football and tennis evidence update — 2026-12-05

### Major football

- Sportradar: nine competition tiers. Tier 1 documents live extended player/team statistics, detailed timelines, pre-match lineups/formations, rosters and missing-player service. Tier 2 has deeper stats and lineups (formations for most matches). Tier 3 has pre-match lineups but formations for only a few matches. Tiers 4–5 provide lineups/hard facts post-match only; Tiers 7–9 lack lineup/player-stat depth. Competition and season tier must be captured explicitly. Historical data may extend to 2007 depending on competition/tier; usual availability is current season plus two prior seasons. Data is primarily collected by Sportradar. Historical stats retrieval does not by itself prove immutable pre-kickoff lineup/injury snapshots.
- SportsDataIO: confirmed XI and substitute benches, formation/pitch positions and injury fields; confirmed XI appears 10 minutes to one hour before kickoff. Public injury coverage is listed for selected competitions, including England Premier League, Spain Primera División, Germany Bundesliga, Italy Serie A, France Ligue 1, Netherlands Eredivisie, UEFA Champions League and selected international events. Odds feeds document opening, movements and closing prices for covered leagues. Its general historical archive still lacks prior revisions/as-of queries, so current feeds cannot reconstruct old pre-match states.
- Goalserve: vendor claims 500+ live soccer leagues, results since 2006, detailed player/team stats since 2016, historical lineups/cards/goals/substitutions, prematch/inplay odds, live lineups/formations 45–60 seconds before kickoff, and player shots/passes/crosses/assists/goals. Treat as advertised coverage, not sample-verified coverage. Public evidence reviewed does not establish immutable historical as-of snapshots, exact xG coverage, full injury history, field-level upstreams or sufficient rights.

Disposition: qualify per competition × season × field. No universal football provider. Do not assume xG, historical pre-kickoff XI, injury state or odds history merely from broad league coverage.

### Tennis

- Sportradar: Grand Slam Tier 1 has extended stats, 100% point-by-point from round 1 and post-match corrections. ATP/Challenger Tier 2 has official data, standard stats, point-by-point from round 1 and corrections. Upper WTA tiers have standard stats and point-by-point from round 1. ITF Tier 5 is documented only through 2024, without post-match corrections or court info. WTA 250/125 Tier 6 has point-by-point only from semifinals. Qualifiers can have lower coverage than main draws. Use per-match coverage flags, not assumptions from tournament brand.
- ATP source rights: ATP/Tennis Data Innovations announced a six-year Sportradar global ATP data and betting-streaming rights cycle beginning 2024, covering ATP Tour and Challenger. Sportradar's API FAQ says it supplies official data for ATP tournaments, while its tennis data collection is independent for other tennis competitions. Thus Sportradar cannot automatically be treated as an independent control against a primary that receives the same ATP/TDI distribution. For WTA, independent collection is a potential control path, but still requires exact field and contract proof.
- TennisData.App: API docs list separate ATP/WTA endpoints for matches, match stats, point-by-point, bookmaker odds and odds movements. Docs explicitly say there are no live/in-play odds and not all data is live. Endpoint existence does not establish all-event/qualifier coverage or point-in-time pre-match snapshots.
- Goalserve: ATP/WTA/Grand Slam point-by-point and 10+ years are advertised; Challenger/ITF/qualifier coverage, corrections and source lineage remain unproven.

Disposition: Sportradar is the technical lead for ATP/Challenger and its documented WTA tiers. TennisData.App and Goalserve remain alternatives, not approved providers. Do not mix tours or use another source to fill a 20-match player window silently.

### New evidence URLs

- https://developer.sportradar.com/soccer/docs/soccer-ig-data-coverage-tiers
- https://developer.sportradar.com/soccer/docs/soccer-ig-historical-data
- https://developer.sportradar.com/soccer/docs/soccer-ig-api-basics
- https://sportsdata.io/developers/coverages/soccer
- https://sportsdata.io/developers/workflow-guide/soccer
- https://www.goalserve.com/en/sport-data-feeds/football-api/coverage
- https://www.goalserve.com/en/sport-data-feeds/soccer-api/coverage
- https://developer.sportradar.com/tennis/docs/tennis-ig-data-coverage-tiers
- https://developer.sportradar.com/tennis/reference/faq
- https://www.atptour.com/en/news/sportradar-atp-partnership-december-2023
- https://tennisdata.app/tennis-api/docs/


## Volleyball and MLB evidence update — 2026-12-05

### Volleyball

- FIVB VIS Web Service documentation states that third-party applications can access public data about volleyball, beach volleyball and other events; registered users can access additional data and modify data.
- The documented volleyball live export fields include match events and IDs, time offsets, tournament/team/player information, set-start lineups, player/ball positions, score, set statistics, rally-by-rally lineups, rally scores, match statistics and player/team statistic metadata.
- This is much deeper technical coverage than the public Goalserve volleyball evidence (fixtures, scores, odds, standings). FIVB VIS is now the leading official technical reference candidate, not an approved source. Public-data access does not prove commercial storage, model-training, betting-decision-support or QC retention rights. Independence from vendors using official event feeds is unproven.
- VolleyballAPI.com documentation advertises per-set results, every rally, per-player serve/reception/attack/block figures, starting-six court zones, substitutions and coaches. Legal identity, rights, field lineage and competition coverage remain unverified; candidate only.

Disposition: investigate FIVB VIS rights and competition coverage before considering Goalserve for deep-statistics use. No provider approved.

### MLB

- SportsDataIO's public MLB coverage documents schedules/probable pitchers, team/player box scores and logs, pitch-by-pitch play-by-play, projected/confirmed starting lineups, daily depth charts, injury/IL/suspension information, transactions and timestamped odds movements.
- Historical caveat remains: the general SportsDataIO archive has no prior revision trail or as-of query; historical injuries are game-start snapshots and depth charts are current-state only. Do not reconstruct old pregame lineup/injury/probable-pitcher states from current data.
- Sportradar MLB API documents historical seasons from 2013 and Statcast from 2020. New fields are generally not backfilled. Its Global Baseball historical guide describes completed-game corrections and a rolling 24-hour updated-events feed; this is correction monitoring, not a long-term immutable revision archive. Official MLB distribution/correction overlap with a primary must be checked before control use.
- Retrosheet remains a commercial historical candidate with required attribution, useful only for fields/seasons actually covered; it is not a live source.

Disposition: SportsDataIO is the current deep-feed technical lead; Sportradar is a substantial alternate/conditional control candidate; Retrosheet is a possible historical QC resource. No provider approved.

### New evidence URLs

- https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- https://www.fivb.org/VisSDK/VisWebService/VolleyLiveExportOption.html
- https://docs.api.fivb.com/dotNetSDK/api/Fivb.Vis.Events.Live.html
- https://volleyballapi.com/documentation
- https://sportsdata.io/developers/coverages/mlb
- https://sportsdata.io/developers/workflow-guide/mlb
- https://developer.sportradar.com/baseball/docs/mlb-ig-historical-data
- https://developer.sportradar.com/baseball/docs/global-baseball-ig-retrieving-historical-data
- https://www.retrosheet.org/gamenew.htm


## Rights and upstream-lineage findings — 2026-12-05

### SportsDataIO
- Public FAQ expressly supports commercial storage, statistical/ML models, derived analytics and betting analytics/modeling/decision-support under an appropriately scoped commercial license.
- Raw-feed resale/redistribution is prohibited; attribution is standard.
- Raw/derived post-termination retention is negotiable and must be written into the individual contract.
- Discovery Lab is personal/non-commercial only.
- Open gaps: field-level upstream owner and correction path; express permission for independent QC copies/comparisons and retained audit evidence; exact leagues/feeds/use case; retention after termination.
- Status: best public rights language among current broad candidates, but still not rights-cleared.

### Sportradar ATP / TDI
- Official ATP Addendum (02 Dec 2024) says TDI owns/licences Official ATP Data and Sportradar supplies under a sublicense.
- Under the addendum, match-related data/information may not be shared beyond Sportradar, TDI and ITIA without written permission (subject to legal/regulatory exceptions); licensed materials must be removed and returned/destroyed at termination.
- For customers buying Official ATP Live Odds/Data, extra restrictions prohibit collating data, using unofficial TDI feeds, using unauthorised third-party odds feeds, or creating markets with unauthorised third-party data.
- These conditions are scope-specific, not automatically universal across every Sportradar tennis API. But they may directly conflict with Match-Factor's independent QC, cross-source comparisons, odds inputs and long-term historical retention if the chosen product/license is covered.
- Status: no ATP approval until the actual feed schedule expressly authorizes model/backtest use, QC sharing/audit retention, permitted odds sources, retention and termination handling.

### FIVB VIS
- Public documentation confirms third-party access to public volleyball/beach-volleyball/event data; registered users can access additional data and modify data.
- It does not itself grant commercial storage, model training, betting decision-support, redistribution, QC sharing or post-termination retention. Upstream owner and correction lineage by field are also undocumented in the reviewed public material.
- Status: technical reference candidate only; rights and lineage unresolved.

### Goalserve
- Public website terms are dated 30 Nov 2020 and framed around website/service subscriptions. They do not affirmatively grant the API rights required for model training/backtesting, commercial derived outputs, betting decision-support, QC comparisons, raw retention or post-termination retention.
- The API docs say registration and a private API key are required; they are not a licence schedule.
- Status: no approval without signed API/feed terms, third-party rights, field-level upstream maps, correction history and retention rights. No trial/account was opened.

### Independence implications
- Different ATP/TDI distributors can share the same underlying umpire/scoring origin. A separate secondary feed is a different distribution route, not automatically an independent data source.
- FIVB VIS and vendors consuming the same official competition feed are potentially common lineage until proven otherwise.
- SportsDataIO's in-house operations claims do not establish independent upstream ownership for every field.
- If the control shares the primary's authoritative event/scoring lineage, mark QC control unavailable for that field; do not waive independence.

### Required written confirmations before approval
1. Exact legal licensor and rights chain for every feed/field/competition.
2. Upstream data owner, collection method, correction source and any shared distribution partner.
3. Explicit permission for commercial storage, model training, backtesting, betting decision-support and derived outputs.
4. Explicit permission to query a separate control provider, compare data, retain QC samples and audit evidence, and disclose necessary fields to the control.
5. Point-in-time snapshots and immutable correction/revision history, including event timestamps and availability timestamps.
6. Retention period during and after contract termination, including backups and derived datasets.
7. Attribution, sublicensing, geographic scope, event/tier restrictions, SLA, API cadence, and deletion/return obligations.

No provider has been approved or connected. No contract, trial, account, API key, payment, data import or production change was initiated.


## Additional legal and provenance findings — 2026-12-05

- **CFBD (NCAA Football):** Terms effective 2026-08-12 expressly permit commercial use, private storage, historical analysis/backtests, feature engineering, ML training and commercial derived outputs; data collected during active access may be retained after termination. No raw-data redistribution or substitute API. API keys are non-transferable; third parties may not directly access the key or stored raw responses. No SLA or guarantee of specific fields/correction timing. Source lineage and internal QC/audit permission still need verification.
- **TennisData.App:** Terms last updated 2026-11-15 expressly permit commercial analysis, storage, combining/transforming, third-party AI/LLM use, model training/testing and retention of lawfully downloaded data and derived outputs after subscription expiry. Raw dataset/database redistribution and substitute data services are prohibited. The terms do not transfer third-party rights the service does not own/license, disclose exact upstreams for each field, or clearly settle disclosure to an independent QC provider. Data can be delayed/incomplete/corrected and the service depends on external providers. API product is separate and not all data is live.
- **Retrosheet:** explicitly permits commercial products and other uses with prominent required attribution; disclaims accuracy guarantees and notes corrections may occur. Historical scope/field lineage must be mapped; not a live source.
- **Statorium:** purchased feed is licensed to one domain/app unless otherwise agreed; API token may not be shared; no resale/redistribution without approval. Public terms do not expressly grant model training/backtesting, betting decision-support, QC audit or post-termination retention.
- **MySportsFeeds:** FAQ says it uses its own collection workflow: crowdsourced suggestions, moderator review and in-house staff entering/reconciling play-by-play. This supports technical independence as a candidate, but public website terms are not an API commercial licence; site terms limit downloaded material to personal use and prohibit direct competitive use. Registration page describes free current-season access as non-commercial. Need a separate API contract expressly covering commercial model use, storage, QC and retention before considering any role.
- **No automatic rights inference:** public terms for a website, API docs, free trial, free credits or marketing page do not replace the exact API/product licence and upstream rights schedule.

### Required follow-up evidence by candidate

1. CFBD: source acquisition/collection and correction lineage by endpoint/field; historical timestamp semantics; internal QC comparison/audit permission.
2. TennisData.App: third-party data licensors by tour/event/field; whether source permits downstream model training, historical storage and QC comparisons; exact data correction/version semantics.
3. Retrosheet: season/event coverage map and provenance for lineup, starting pitcher and play-by-play fields.
4. Statorium: written rights for commercial model/backtest use, one-domain deployment, QC comparison and retention; KHL field-level source owner.
5. MySportsFeeds: current API-specific commercial agreement, competition rights, non-compete scope, retention and QC permission; source/collection details per sport and field.

No API keys, accounts, trials, paid plans, vendor contacts, imports or production changes were initiated.
