# Goalserve provider qualification — 2026-12-05

## Executive result

**Goalserve is now a high-priority broad-coverage primary-source candidate, but it is NOT approved, connected, or admitted to verified data.**

Compared with the first SportsDataIO pass, Goalserve materially improves the candidate map for KHL and volleyball and advertises a wide multi-sport package. Public technical coverage pages list:
- NHL, NBA, MLB, NFL/NCAA, major football competitions, ATP/WTA/Grand Slam tennis, and KHL.
- KHL feed categories for live scores, live stats/lineups, results/schedules, odds and profiles in its published full-package matrix.
- A dedicated volleyball feed for fixtures, live scores, pre-match/in-play odds and standings, including Champions League, Italian Serie A1, World Championship, Nations League, Brazil Super Liga and Olympics.

The important caveat is equally material: Goalserve says its data is aggregated through live stadium/TV reporting, statistical data collection and data exchange with other providers. That means Goalserve cannot be assumed independent of SportsDataIO or any proposed QC control. Its public terms page is dated 2020 and does not expressly grant the complete Match-Factor rights package (private historical retention, model training, betting decision-support, derived commercial outputs, QC comparison and post-termination retention). Exact contractual terms and feed-level provenance are mandatory.

No contact, account, trial, key, subscription, data import or source approval was initiated.

## Public evidence and scope

### General platform

Official Goalserve pages describe REST API responses in XML/JSON, plus webhook notifications. The public Full Package page advertises livescores, player/team statistics, fixtures and pre-game/in-play odds across sports. Goalserve says its API data is aggregated through several methods: live stadium/TV reporting, statistical data collection and data exchange with other providers. It advertises real-time scores refreshing every 2–4 seconds for most sports and a 30-day full-access trial.

Sources:
- https://www.goalserve.com/en
- https://documentation.goalserve.com/
- https://www.goalserve.com/en/sport-data-feeds/full-package-api/coverage

### Sport-by-sport preliminary assessment

| Match-Factor direction | Public evidence | What remains unproven for our model |
|---|---|---|
| NHL | Dedicated hockey product; historical data advertised since 2010; live box scores/player statistics, injuries, rosters and odds. Full-package matrix lists NHL livescores, live stats/lineups, results/schedules, odds and profiles. | Confirm historical point-in-time snapshots, goalie starter status (projected vs confirmed), shift/on-ice data, line-combination history, shot/attempt definitions, corrections and exact feed entitlements. |
| NBA | Dedicated NBA product; NBA/NCAA live data and 10+ years of stats history advertised; full package lists NBA. | Confirm historical lineup/injury snapshots, play-by-play completeness, player props history, corrections, and per-competition/field-level cadence. |
| KHL | Dedicated hockey coverage advertises NHL/KHL, historical data since 2010 and detailed coverage; full-package matrix lists KHL with livescores, live stats/lineups, results/schedules, odds and profiles. | Confirm which exact KHL seasons and fields are included, goalie starts/confirmation, player and team box-score depth, shot metrics, injuries, lineup timestamps and correction history. |
| Major football | Goalserve advertises 500+ football leagues/tournaments, 90+ with detailed data, and a wide all-sports package. | Need a named competition × field matrix: confirmed XIs/bench, formation, player/team stats, injuries, cards, corners, xG (if any), odds and historical snapshots. Coverage breadth is not uniform depth. |
| Tennis | Dedicated Tennis API advertises ATP, WTA and Grand Slam point-by-point coverage, 10+ years of stats history and bookmaker odds. | Exact Challenger, WTA 125, ITF and qualification-round coverage; point-by-point completeness, surface, indoor/outdoor, retirement/walkover semantics, player-level history and correction/version snapshots. |
| NFL / NCAA Football | Dedicated NFL product advertises NFL/NCAA live data and 10+ years history. | Distinguish NFL vs NCAA field coverage. Confirm official inactive/lineup status, depth charts, snap/play-level completeness, injury timing and correction history. |
| Volleyball | Dedicated Volleyball API confirms fixtures, live scores, pre-match/in-play odds and standings. Named events include CEV Champions League, Italy Serie A1, World Championship, Nations League, Brazil Super Liga and Olympics. | The published description does not establish player/team box-score depth, lineups, player availability, set/point event feeds or historical depth. Treat it as schedule/result/odds candidate only until the detailed field matrix proves more. |
| MLB | Dedicated MLB product advertises live data, 10+ years stats history; Goalserve's broad product description includes stats, player profiles, odds and historical data. | Confirm pitch-by-pitch PBP, starter confirmation, pitch metrics, historical lineup snapshots, corrections and exact field-level history. |

Official pages:
- Hockey: https://www.goalserve.com/en/sport-data-feeds/ice-hockey-api/description
- Hockey coverage: https://www.goalserve.com/en/sport-data-feeds/ice-hockey-api/coverage
- Hockey history / products: https://www.goalserve.com/en/sport-data-api
- Volleyball coverage: https://www.goalserve.com/en/sport-data-feeds/volleyball-api/coverage
- Volleyball description: https://www.goalserve.com/en/sport-data-feeds/volleyball-api/description
- Tennis and sport list: https://www.goalserve.com/en/sports-data-api
- API reference: https://documentation.goalserve.com/

## Legal and provenance gate

### What is publicly disclosed

Goalserve's public FAQ says its data is aggregated through:
1. live stadium / TV reporting;
2. statistical data collection;
3. data exchange with other providers.

This is not a field-level source map. The same league can have different collection chains for scores, lineups, injuries, player statistics and odds. Goalserve may be suitable as a primary vendor, but its upstream owner for each audited field must be identified before selecting an independent QC source.

The public Terms and Conditions page identifies Fandata Systems Limited and was last updated November 30, 2020. The reviewed public text is not an API data licence and does not expressly grant all of the following Match-Factor rights:
- ingestion, private caching and long-term historical retention of raw API data;
- use in statistical/ML models, feature engineering and backtesting;
- betting analytics, predictions and decision-support;
- publication/monetization of derived outputs;
- QC comparison against a separately licensed control source and retention of discrepancy/audit evidence;
- post-termination retention of raw and derived data.

Do not infer these permissions from the fact that Goalserve markets feeds to betting-related products or has a sportsbook solution. The exact API contract/order form must grant the required uses and clarify third-party rights.

Sources:
- https://www.goalserve.com/en (FAQ: aggregation method and free-trial statement)
- https://www.goalserve.com/en/terms-and-conditions (public Terms and Conditions; last updated 2020-11-30)
- https://documentation.goalserve.com/ (API access and endpoint documentation)

### Required written answers before any approval

Request a written response and contract schedule covering:

1. Contracting entity, product names, feeds, API endpoints and all named competitions.
2. Field-by-field provenance for every requested field: original collector, upstream owner, upstream vendor/exchange, league/rights-holder, subcontractors and correction provider.
3. Whether each field is direct collection, licensed feed, data exchange, TV-derived or another method; identify common upstreams with SportsDataIO, Sportradar, Statorium, MySportsFeeds and any proposed control vendor.
4. Competition × season × field coverage, including sample payloads and data dictionaries.
5. Exact historical depth by field, point-in-time snapshots, timestamp semantics, revision/correction history and retention guarantees.
6. Confirmed vs projected starter/lineup states, injury availability semantics, and how late changes are timestamped.
7. Express rights for private ingestion/storage, historical backtesting, feature engineering, model training, prediction generation, betting analytics/decision-support and commercial derived outputs.
8. Rights to use a separately licensed control feed for QC comparison, store discrepancy metadata and retain immutable audit evidence.
9. Raw-data retention and deletion obligations during and after termination; whether previously delivered raw/derived data may be retained after termination.
10. Third-party rights-holder restrictions, attribution, territory, sublicensing, display and redistribution restrictions.
11. Rate limits, service levels, update cadence, outage/correction support and API versioning.
12. Whether the 30-day trial requires payment details, auto-renews or imposes different data-use terms. No trial is to be started before these terms are reviewed.

## Role in the source strategy

- Goalserve: **broad primary-source candidate** for NHL, NBA, KHL, major football, tennis, NFL/NCAA and MLB; volleyball is currently evidenced only for fixtures/scores/odds/standings.
- Goalserve must not be used as the independent QC control for a primary field if both feeds share the same upstream collector, data exchange or correction source.
- SportsDataIO remains a separate commercial primary candidate where its deeper sport-specific feeds and written rights schedule fit better.
- No third provider is being added to the per-record verification rule. Each accepted record still has one primary source; its independent control is the second source only. Candidate vendors are alternatives by sport/field, not a reason to corroborate every record with three vendors.

## Decision

**Status: QUALIFICATION PENDING — NOT APPROVED.**

Goalserve moves up the research priority list because its public coverage matrix is materially broader than the first-pass assessment suggested, including KHL and named volleyball competitions. But its aggregated sourcing and unresolved API rights are hard blockers. Do not register, start a trial, buy a feed, import data, or set any source role to primary/control until written provenance and rights schedules have been reviewed.

## Next qualification tasks

1. Compare Goalserve vs SportsDataIO by exact competition × field × history requirements for NHL, NBA, KHL, major football, tennis, NFL/NCAA and MLB.
2. Keep volleyball separate: determine whether a result/odds-only feed is enough for the planned volleyball model or whether a provider with lineups/player/set-level statistics is required.
3. Map upstream owners before selecting any independent QC pairing.
4. Keep all source roles at candidate and all production ingestion disabled until rights review and empirical QC pilot are complete.
