# NBA commercial data-source qualification — 2026-12-06

## Executive disposition

NBA remains the most severe source-coverage gap in the current eight-direction registry: the 2026-12-06 live-readiness audit found **zero enabled mapped upstream owners** for NBA. This note screens two potentially relevant API providers and reaffirms the official NBA rights boundary.

- NBA.com statistics: **not approved** for automated commercial betting/model use without written permission.
- BALLDONTLIE: **conditional candidate only**. Its own terms explicitly allow lawful commercial, betting-industry and AI/model-training use of data obtained through its API, but the provider says it aggregates third-party data, does not guarantee origin, and does not clear third-party rights. The free tier lacks game/player statistics and injuries; useful model features require paid access.
- DunkAPI / SportsDataHQ: **conditional candidate only**. Its public page advertises commercial use and rich historical NBA data, but its upstream lineage is not disclosed sufficiently to determine whether NBA.com restrictions or another third-party rights chain applies. It is also part of the same SportsDataHQ vendor family already assessed in PR #69, so it is not an independent Control merely by being a separate product/API brand.
- No source promoted, no account created, no API key, no data calls, no ingestion, and no spend.

## 1. Official NBA statistics rights boundary

NBA.com Terms of Use, Section 9, restrict NBA Statistics to legitimate news reporting or private non-commercial purposes; expressly prohibit use in connection with gambling (including legal gambling), fantasy games, commercial products/services, and comprehensive regularly updated statistical databases absent express prior consent. NBA.com FAQ also says its statistics are not available for download.

This applies to data actually obtained from NBA.com/NBA Stats or derived from that restricted content. A third-party wrapper, mirror, SDK, CSV export, or API endpoint does not itself remove the upstream restriction.

**Decision:** do not scrape, bulk-download, store, train on, or use NBA.com-derived statistics for Match-Factor's betting/commercial model without written NBA permission or a demonstrably separate rights basis.

## 2. BALLDONTLIE (BDL)

### Publicly stated permissions

The BALLDONTLIE Terms of Service (last updated 20 October 2026) say its API Data may be used for lawful personal or commercial purposes, including paid products, analytics, AI/model training, backtesting, lawful sportsbook/wagering products, and displaying statistics alongside the user's own projections. Section 6 permits copying, caching, storing, modifying, combining, publishing, displaying, and creating derivative works, subject to the terms. The terms do not require attribution or a separate BDL commercial licence for these stated uses.

### Material limitation: third-party rights and lineage

The same terms state:
- BDL is not the original producer of underlying sports facts.
- Data may be compiled and aggregated from various third-party sources.
- BDL does not guarantee origin, official status, accuracy, completeness, consistency, uniqueness, or timeliness.
- BDL does not claim that it owns or has cleared every third-party intellectual-property, publicity, privacy, contractual, or other right.
- BDL's permission covers only rights it can grant and does not provide clearance of third-party rights.

Therefore, the BDL commercial-use permission is not by itself enough to clear NBA statistics that may originate from NBA.com/NBA Stats or another restricted provider. The exact upstream origin for every relevant NBA field must be established before use.

### Coverage and cost boundary

The public NBA API documentation currently shows:
- Free: teams, players, and games; 5 requests/minute.
- ALL-STAR: $9.99/month; adds game player stats, active players, and injuries; 60 requests/minute.
- GOAT: $39.99/month; adds season averages, advanced/tracking stats, lineups, matchups, win probabilities, box scores, odds, props, plays, and other advanced endpoints; 600 requests/minute.
- ALL-STAR and GOAT subscriptions are per league. A 7-day GOAT trial requires a payment method.

This means the free tier is not sufficient for the required team/player form, injuries, lineups and advanced-stat analysis. No trial or account is authorized or created.

**Decision:** conditional candidate for rights/lineage diligence only. Not Primary or Control; no ingestion.

## 3. DunkAPI / SportsDataHQ

The public DunkAPI page advertises:
- NBA play-by-play and shot locations from 2003-04 to present.
- Historical sportsbook lines from 2012-13, with broader multi-book archive in prior seasons and reduced book count in the current daily feed.
- NBA data such as scores, box scores, play-by-play, injuries and advanced metrics.
- Free allocation of 500 credits/month without a payment card; paid plans advertised from $19/month.
- Commercial use inside one's own product/model, while raw data-feed resale is restricted.

Its public source statement says games, box scores, play-by-play, shot locations, win probability and injuries come from public data; odds are captured from sportsbooks; several advanced metrics are calculated by the provider. It does not disclose sufficient field-level upstream ownership, licence chain, or proof that NBA.com/NBA Stats restrictions do not apply to the underlying statistics.

DunkAPI is a SportsDataHQ product already assessed as part of the same provider family in PR #69. A second API product from that vendor is not an independent source owner. Do not count it as an independent Control against another SportsDataHQ product or any feed that shares the same upstream source.

**Decision:** useful technical/coverage lead, but not rights-cleared and not independent Control. No API calls or ingestion.

## 4. Requirements to close the NBA gap

Before any provider can be considered for Primary or Control, obtain and retain:
1. Field-by-field upstream origin, including game stats, advanced stats, player tracking, injuries, lineups, play-by-play, odds and props.
2. Evidence of rights to commercially use each upstream field in a public-facing sports forecasting/betting-analysis product, including model training, backtesting, derived metrics and display to users.
3. Explicit confirmation that no NBA.com/NBA Stats restricted data is included, or a copy of the applicable NBA permission/sublicence.
4. Historical coverage, point-in-time semantics, event IDs, publication/update/correction timestamps, and a documented change history.
5. A separately owned Control source with independent upstream lineage for the same metric definitions and event windows.

If any field lacks that evidence, block that field and dependent model feature; do not infer approval from another field or from the API vendor's general terms.

## Sources reviewed

- NBA Terms of Use: https://www.nba.com/termsofuse
- NBA Stats FAQ: https://www.nba.com/stats/help/faq
- BALLDONTLIE Terms of Service: https://www.balldontlie.io/terms
- BALLDONTLIE NBA API documentation and plans: https://docs.balldontlie.io/
- BALLDONTLIE NBA pricing/endpoint matrix: https://nba.balldontlie.io/
- DunkAPI: https://dunkapi.com/
- SportsDataHQ source/rights triage: PR #69, https://github.com/78-dotcom/AI-HUB/pull/69
- Eight-direction live data readiness and owner gap audit: PR #66, https://github.com/78-dotcom/AI-HUB/pull/66

## Safety boundary

Research/documentation only. No account creation, payment method, trial, API key, API call, data download, ingestion, database write, source promotion, Production/Render change, merge, or deployment.
