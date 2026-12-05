# SportsDataIO provider qualification — 2026-12-05

## Executive result

**SportsDataIO is a high-priority commercial primary-source candidate for several directions, but is not yet demonstrated as a complete deep-data provider across all eight Match-Factor directions. It is not approved, connected, or admitted to verified data.**

This is a material update to the earlier source-pair audits: the current SportsDataIO competition directory lists named competitions across all eight directions, including KHL, ATP/WTA/ATP Challenger, NCAA Football, and multiple volleyball leagues. Its commercial licensing FAQ says negotiated commercial licences can cover storage, statistical/ML models, derived analytics, and betting-related modelling/decision-support. But a closer review of technical guides found uneven feed depth and specific gaps, so the project should plan for a multi-provider primary-source set unless a provider confirms more coverage in writing.

However, neither a competition-directory entry nor a generic licensing FAQ proves that the exact feed has the needed depth, upstream independence, event-level provenance, historical retention rights, or all contractual rights. No rights decision is made here.

## Public evidence

1. **Competition breadth.** SportsDataIO's current competition directory advertises 75 sports and 1,753 competitions. It lists NFL, NCAA Football, MLB, NBA, NHL, KHL, major European football competitions, ATP Tour, WTA Tour, Grand Slam, ATP Challenger Tour, WTA 125, and numerous national/international volleyball competitions:
   - https://sportsdata.io/developers/competition-coverage

2. **Commercial product split.** The developer guide distinguishes:
   - League API: commercial, deep sport-specific feeds; sales-enabled contract; described as including in-game data, play-by-play, injuries, lineups, odds and player news where supported.
   - Global Sports API: broad coverage across 100+ sports, but top-line schedules and scores rather than the deep statistics/odds/play-by-play of League API.
   - Discovery Lab: real data delayed by one day, explicitly personal/non-commercial, and therefore not eligible for Match-Factor's public/commercial pipeline.
   - Scrambled free trial: data is synthetic/scrambled and must not be used for model analysis, backtesting or display.
   - https://sportsdata.io/developers
   - https://sportsdata.io/developers/apis

3. **Commercial use rights.** SportsDataIO's current licensing FAQ states that commercial agreements may permit ingestion, caching and storage; statistical and machine-learning model inputs; projections, ratings and derived analytics; and betting analytics/modeling/decision-support. The exact feeds and use case must be in the agreement. Attribution is standard. Raw feed resale/standalone redistribution is not permitted. Post-termination retention is determined by the individual agreement.
   - https://sportsdata.io/help/data-rights-and-licensing-questions

4. **Coverage caveat.** SportsDataIO itself says competition breadth does not mean equal data depth. The directory is a discovery index, not proof that every listed competition has player statistics, lineups, injuries, live play-by-play, odds, or historical point-in-time snapshots. League API and Global Sports API entitlements must be checked separately for each competition and field group.

## Match-Factor coverage matrix — public directory evidence only

| Direction | Named competition examples in directory | Current assessment |
|---|---|---|
| NHL | NHL | Deep core feeds documented; projected/confirmed goalie endpoint and current line combos. Historical line combos and on-ice/shift tracking are absent. |
| NBA | NBA | Deep core feeds and projected/confirmed starting lineups documented; verify historical point-in-time snapshots. |
| KHL | KHL | Competition listed, but no KHL-specific detailed feed guide verified; deep stats/goalie/lineup feeds unproven. |
| Major football | Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Eredivisie, UEFA competitions and others | Confirmed XI/bench workflow documented; injury coverage is limited to selected competitions. |
| Tennis | ATP Tour, WTA Tour, Grand Slam, ATP Challenger Tour, WTA 125, Davis Cup/BJK Cup events | Dedicated tennis API documents scores/stats/PBP/odds; detailed 2025 coverage says ATP/WTA 250+; Challenger/WTA125/ITF depth unproven. |
| American football | NFL, NCAA Football | NFL depth-chart/injury workflow documented; CFB has live stats/PBP/odds but explicitly no lineup/depth-chart feed. |
| Volleyball | CEV Champions League, FIVB events, multiple national leagues and cups | Competition directory lists leagues, but Global Sports API event-result guide does not yet list volleyball score results; deep feeds unproven. |
| MLB | MLB | Deep live/final box scores, pitch-by-pitch PBP, starting pitchers and projected/confirmed lineups documented. |

The directory establishes that these competitions are listed, not that every required Match-Factor field is available. The next qualification unit is **competition × feed category × time coverage**, not sport name alone.

## Upstream ownership and independence

The public pages reviewed do not disclose the field-level upstream owner or collection method for each SportsDataIO feed. Its commercial rights FAQ is promising, but does not establish whether a given fact is:
- collected directly by SportsDataIO staff/contractors;
- licensed from a league or official data partner;
- supplied by another data vendor;
- relayed from a common upstream also used by the proposed control source.

Therefore SportsDataIO may be evaluated as a primary vendor, but an independent QC control cannot be selected until the relevant feed's upstream chain is documented. Separate vendor brands are not evidence of independence.

## Required written answers before any source approval

Request a feed-by-feed response for all requested competitions and fields:

1. Legal contracting entity and the exact product/API (League API vs Global Sports API).
2. Field-level provenance: original collector, upstream owner, upstream vendor, subcontractors and any official league/rights-holder relationship.
3. Whether data is directly observed/collected or licensed/relayed; identify shared upstreams with named likely control providers.
4. Exact coverage by competition, season and field: fixtures, final results, lineups, player availability/injuries, player/team stats, play-by-play, goalie/starting-lineup confirmation, odds and timestamps/revisions.
5. Update cadence, correction history, point-in-time/historical snapshots, stable event/player identifiers and event status semantics.
6. Express permission for internal storage, retention, historical backtesting, feature engineering, model training, prediction generation, betting analytics/decision support, and publication/monetization of derived outputs.
7. Raw-data retention and deletion obligations during and after termination; whether previously delivered raw and derived data may be retained after contract end.
8. Rights and permission to use a separately licensed control feed for QC comparison, store discrepancy metadata and retain audit evidence.
9. Attribution wording, territory, sublicensing constraints, API rate limits, SLA, support, and any restrictions on odds or bookmaker-derived feeds.
10. A sample payload and data dictionary for each feed before technical integration.

## Recommended next step

Prepare a no-commitment coverage and rights specification for SportsDataIO sales/support, requesting written answers and a quote only after the requested feeds are enumerated. Do not start a subscription, import real data, or set a source role to `primary` until an authorized human reviews the exact order form and provenance schedule.

## KHL alternative — Statorium

Statorium publicly lists a KHL API with fixtures/results, player and goalie statistics (goalie stats on request), team/player game stats, lineups, period scores and live updates:
- https://statorium.com/ice-hockey-api/khl-api

Its public terms identify JB SOFT LLC as operator, license purchased data to one domain/mobile app unless otherwise agreed, and prohibit resale/redistribution without approval:
- https://statorium.com/terms-of-use

The reviewed public terms do not expressly grant Match-Factor's full model-training, betting-prediction, derived-commercial-output and post-termination retention scope. Statorium remains a potentially useful independent-collection KHL candidate, but is not approved and must not be purchased/imported until the exact rights are confirmed in writing.

## Decision log

- SportsDataIO: **high-priority primary-source candidate; rights-capable in principle; feed-level provenance and exact feed entitlements unresolved.**
- Discovery Lab: **exclude from commercial/public Match-Factor use**; personal/non-commercial and next-day delayed.
- Scrambled trial: **integration-shape testing only**, never model analysis/backtest.
- Statorium KHL: **independent-collection candidate; exact commercial/model-use rights unresolved.**
- No provider contacted, no account/key/trial/subscription opened, no data imported, no source approved, and no live database changes made.


## Feed-depth review — official technical documentation

This second pass checked sport-specific workflow/API documentation. It narrows the initial broad-coverage conclusion: SportsDataIO has useful deep feeds in several core leagues, but the public documentation does not yet prove the same level of depth across all eight Match-Factor directions.

| Direction / competition | Publicly documented feed evidence | Model-critical limitation / open point |
|---|---|---|
| NHL | Live/final box scores and play-by-play; starting-goaltender endpoint returns projected and confirmed starters; injuries and current line combinations are documented. Confirmed starter status is an explicit field. | Starting goalie confirmation is useful. Skater line combinations are current/latest, not historical; NHL play-by-play cannot reconstruct shifts or who was on ice. Confirm whether the exact NHL feed and historical snapshots are included in a commercial offer. |
| NBA | Live/final box scores and play-by-play; projected/confirmed starting lineups; depth charts and injury records. Starting-lineup endpoint refresh interval is documented as 3 minutes. | Need exact history/point-in-time coverage and correction audit. |
| MLB | Live/final box scores and pitch-by-pitch play-by-play; projected/confirmed starting lineups; starting pitcher and game-day info. Lineup endpoint is documented at 3-minute call intervals. | Confirm historical lineup snapshots and correction history, not just current endpoint values. |
| NCAA Football | Live/final game state, team/player stats, box scores, play-by-play, injuries and odds/line movement are documented. | The CFB workflow guide explicitly says SportsDataIO does **not** provide depth-chart or lineup information for college sports. This is a material gap for a lineup-sensitive model; injury notes do not substitute for confirmed starters. |
| NFL | Coverage directory lists NFL; the available-feeds guide describes depth charts plus injuries as the way to infer expected starters/inactives. | No single confirmed-lineup endpoint should be assumed. Validate NFL-specific inactive status and point-in-time timing in the exact API feed. |
| Major football | Soccer workflow docs describe confirmed starting XIs and substitute benches, typically 10 minutes to 1 hour before kickoff, plus lineups/formation/injuries. | Injury coverage is explicitly limited to selected competitions. A competition being listed does not mean injuries, odds, player stats and lineup feeds all exist for it. Verify each target league. |
| Tennis | Dedicated Tennis API markets schedules, live scores, player/team stats, play-by-play, odds and historical data. A 2025 confirmed-coverage page describes ATP/WTA 250 and above. | The current competition directory lists ATP Challenger and WTA 125, but the reviewed detailed coverage material does not prove the same live/stat/odds feed depth for Challenger, WTA 125 or ITF. ITF is not established by the reviewed directory. |
| KHL | Current competition directory lists KHL. | No KHL-specific feed guide/API coverage page was verified in this pass. NHL goalie, injury, line-combo and play-by-play capabilities must not be extrapolated to KHL. |
| Volleyball | Current competition directory lists many national and international competitions. | SportsDataIO's Global Sports API guide says event results are currently available across soccer, basketball, baseball, American football, ice hockey and tennis, with additional sports/competitions coming soon. This does not yet confirm volleyball score feeds, let alone deep stats/lineups. A directory listing is not feed entitlement. |

Official documentation reviewed:
- NHL workflow: https://sportsdata.io/developers/workflow-guide/nhl
- NHL API documentation: https://sportsdata.io/developers/api-documentation/nhl
- NBA coverage: https://sportsdata.io/developers/coverages/nba
- MLB coverage: https://sportsdata.io/developers/coverages/mlb
- NCAA Football workflow: https://sportsdata.io/developers/workflow-guide/ncaa-football
- Soccer workflow: https://sportsdata.io/developers/workflow-guide/soccer
- Tennis API: https://sportsdata.io/tennis-api
- 2025 tennis confirmed coverage: https://sportsdata.io/tennis-confirmed-coverage
- Global Sports API workflow: https://sportsdata.io/developers/workflow-guide/global

### Updated decision

SportsDataIO is a **high-priority candidate for deep primary feeds in NHL, NBA, MLB, NFL, NCAA Football and selected major football/tennis competitions**, subject to exact order-form entitlements and upstream provenance. It is **not yet demonstrated as a complete deep-data provider for KHL or volleyball**, and NCAA Football has a confirmed lineup/depth-chart gap. Tennis Challenger/WTA 125/ITF depth remains unconfirmed.

Do not design the eight-sport ingestion plan around a single SportsDataIO feed until a competition × field × cadence matrix is confirmed in writing. The most likely architecture is a multi-provider primary-source set, with sport-specific independent QC controls.
