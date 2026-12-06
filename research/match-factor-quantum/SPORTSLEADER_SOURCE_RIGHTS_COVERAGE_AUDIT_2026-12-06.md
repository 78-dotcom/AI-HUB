# Sportsleader source, rights, coverage, and deployment audit — 2026-12-06

## Executive result

The deployed `match-factor-sports-data` service is live on Render, but the currently available evidence does **not** qualify it as a commercially cleared source or an independent Control.

Sportsleader is a useful access/normalization layer for a subset of Match-Factor's eight directions. It is not a new independent upstream data owner: its own data repository says its datasets are collected chiefly from ESPN, with certain datasets also including the MLB Stats API, NBA official injury report, nflverse, official NHL API, and National Weather Service. It explicitly grants no separate licence to the underlying data and says the upstream source terms continue to apply.

The repository README describes 30 verified leagues across 11 sports, but its historical Parquet exports cover only MLB, NBA, NFL, NHL, college football, and men's college basketball. It does not cover KHL or volleyball in the verified catalog/export. ATP/WTA is listed for live ESPN-backed tools, but tennis is not in the historical Parquet export.

No source promotion or data ingestion is authorized by this audit.

## 1. Deployed service check

Render read-only inspection on 2026-12-06:
- Service: `match-factor-sports-data`
- Service ID: `srv-dc9hg1ui0phs73ao083g`
- URL: `https://match-factor-sports-data.onrender.com`
- Runtime: Node.js, package `sports-leader-mcp@0.10.1`
- Plan: Free, one instance, Frankfurt.
- Latest listed deployment: live, commit `2b7b9b3ed63f2c606264892483577b23e595628e`.
- Startup log says the stateless MCP HTTP server listens on port 10000 and supports MCP 2026-07-28 plus 2025-era protocol.

The available Render log query returned the deployment/startup sequence only. It did not show an MCP tool request after startup in the queried log window. This does not prove that the service was never used elsewhere; it means this audit could not verify an actual data-tool invocation from the observed logs.

The MCP server is not exposed as a direct callable tool in this ChatGPT session's available connector actions. Therefore this audit did not issue an MCP `tools/list` or `tools/call` request and did not fetch a live sports payload. The service's public documentation was inspected instead.

## 2. Live coverage versus historical export

The Sportsleader MCP README advertises 30 verified leagues across 11 sports, including:
- NFL and NCAA FBS football;
- NBA and NCAA basketball;
- MLB and NCAA baseball/softball;
- NHL and NCAA men's hockey;
- MLS and major European football competitions;
- ATP and WTA tennis;
- golf, MMA, racing, lacrosse, and Australian football.

It also says ESPN may expose additional leagues that are not in the verified catalog. Such unverified slugs must not be assumed to have stable coverage.

Historical Parquet exports are a narrower product:
- MLB
- NBA
- NFL
- NHL
- NCAA FBS football
- NCAA Division I men's basketball

The historical data README gives coverage back to 1993/94 for NBA and NHL, 1999 for NFL, 2003 for MLB, and 2021 for NCAA FBS football. It documents missing/partial historical player-box periods and null fields. Historical availability is not uniform across datasets or fields.

KHL and volleyball are absent from the verified Sportsleader catalog and historical export. Tennis appears in the live catalog but is absent from the historical export. The export is therefore not a complete historical backbone for all eight directions.

## 3. Upstream source lineage and rights

The Sportsleader data README states:
- Most game, box-score, roster, injury, transaction, lineup, depth-chart, and weather rows are collected from public sources, chiefly ESPN.
- Some datasets also include the MLB Stats API, NBA official injury report, nflverse, official NHL API, or National Weather Service, as identified for the dataset.
- Sportsleader is not affiliated with ESPN, those sources, or the leagues.
- It is a convenience copy; **no other licence is granted** by Sportsleader, and the underlying data remains under the terms of its source.
- It asks users to attribute ESPN and other named sources, plus Sportsleader.

Consequences for Match-Factor:
1. A Sportsleader response is not a second independent source against ESPN when the underlying source is ESPN.
2. A Sportsleader historical file is not commercially cleared merely because it is downloadable without an API key.
3. Each dataset and field must be mapped to its actual upstream source and licence before use.
4. NHL-derived rows that originate from the official NHL API inherit the NHL source-rights boundary; a wrapper or Parquet copy does not create permission.
5. NBA-derived rows sourced from NBA.com/NBA Stats or official NBA statistics remain subject to NBA's published restrictions, including the prohibition on gambling-related use absent express consent.
6. nflverse can only be used under the licence of the exact source release/dataset. A general mention of nflverse is not enough to clear all Endzone/NFL fields.
7. MLB Stats API rows need their own documented commercial-rights basis; public endpoint availability is not a commercial licence.
8. The README's statement that source names are identified "on the data set above" needs a machine-readable dataset/field provenance manifest before automated ingestion can be qualified.

## 4. Rights boundary verified from official terms

- NHL Terms of Service describe NHL content and materials as for private, non-commercial use and prohibit distribution, modification, rebroadcast, transmission, and derivative works absent permission. NHL embedded content is expressly non-commercial absent written approval.
- NBA Terms of Use Section 9 restrict NBA Statistics to legitimate news reporting or private non-commercial purposes and expressly prohibit use in connection with gambling, fantasy, commercial products/services, or comprehensive regularly updated statistical databases without prior consent.
- Sportsleader's own data repository grants no replacement licence to underlying data.

Accordingly, do not use Sportsleader's ESPN/NHL/NBA-derived statistics for commercial betting forecasts, model training, public-channel publication, or commercial backtesting unless the relevant upstream rights holder or an authorized licensor provides written permission covering that exact use.

## 5. Commercial route worth pricing, not yet approved

SportsDataIO publicly distinguishes:
- Discovery Lab: personal/non-commercial use only, next-day delayed, not licensed for commercial redistribution.
- Commercial League API: commercial agreement required; data rights can cover storing/caching, statistical/ML models, projections, analytics, and displaying derived outputs in a licensed product.
- Commercial prices are quoted based on leagues, feeds, and use case.

This is a plausible commercial procurement path for several North American directions, but it is not a free source and no price or upstream field-level rights schedule has been established here. Its contract must identify the upstream sources and rights for each required field, especially NBA/NHL statistics and betting-related derived forecasts, before it can be approved. No quote request or vendor contact was made.

## 6. Source qualification decision

| Direction | Sportsleader coverage | Historical export | Qualification |
|---|---|---|---|
| NHL | Yes | Yes | ESPN/official NHL-derived; not independent of those upstreams; commercial rights unresolved |
| NBA | Yes | Yes | ESPN/official NBA injury data may be present; NBA Stats rights boundary applies where sourced; commercial rights unresolved |
| KHL | No verified catalog entry | No | Not covered |
| Major football | Major listed leagues | No | Live coverage via ESPN; field-level rights unresolved |
| Tennis | ATP/WTA | No | Live coverage only; field-level rights unresolved |
| American football | NFL, NCAA FBS | Yes | Mixed ESPN/nflverse possible; exact dataset licence required |
| Volleyball | No verified catalog entry | No | Not covered |
| MLB | Yes | Yes | ESPN/MLB Stats API mixed provenance possible; commercial rights unresolved |

This table describes coverage, not approval. None of the Sportsleader data is promoted to Primary or independent Control by this audit.

## 7. Required technical follow-up

Before connecting Sportsleader to an automated Match-Factor ingestion path:
1. Add a machine-readable source manifest with dataset, field, upstream owner, upstream endpoint/release, licence URL/version, attribution, commercial-use flag, betting-use flag, retention rights, and independent-source group.
2. Ensure every returned record carries source lineage and original event/source timestamps, not only Sportsleader retrieval time.
3. Add source-family deduplication: ESPN-derived records and Sportsleader's ESPN copies must be assigned the same upstream source identity.
4. Add explicit deny rules for NBA/NHL fields whose rights are not cleared for the intended betting-related use.
5. Treat missing lineage or rights as blocked/unverified, not as a fallback to "public data".
6. Keep KHL and volleyball assigned to their own source-gap work; Sportsleader cannot close those gaps.

## 8. Safety boundary

This was a read-only audit. No Render configuration or environment variables were changed, no deployment was triggered, no API credentials were accessed or exposed, no vendor was contacted, no external sports data was fetched, no database was written, no source was promoted, and no PR was merged.

## Sources reviewed

- Sportsleader MCP README: https://github.com/WalrusQuant/sports-leader-mcp
- Sportsleader historical data README and source/rights declaration: https://github.com/WalrusQuant/sportsleader-data
- NHL Terms of Service: https://www.nhl.com/info/terms-of-service
- NBA Terms of Use, Section 9: https://www.nba.com/termsofuse
- SportsDataIO data rights and licensing FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- SportsDataIO product/access tiers: https://sportsdata.io/developers
- SportsDataIO pricing/licensing: https://sportsdata.io/pricing
