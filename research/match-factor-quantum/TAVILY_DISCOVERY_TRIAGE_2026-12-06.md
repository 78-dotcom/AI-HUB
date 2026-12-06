# Tavily discovery candidate triage — 2026-12-06 (updated)

## Snapshot and scope

Read-only snapshot of `mfq.tavily_discovery_candidates` after the latest discovery additions.

- **47 candidate rows across 37 distinct domains**.
- All eight Match-Factor directions are represented.
- No candidate has been approved as a Primary or Control source.
- No sports facts were ingested from this Tavily ledger.
- Tavily relevance scores rank search results; they are not source reliability, independence, legal-rights or data-quality scores.

| Direction | Rows | Distinct domains |
|---|---:|---:|
| NHL | 7 | 6 |
| NBA | 5 | 4 |
| KHL | 6 | 5 |
| Major football | 5 | 5 |
| Tennis | 5 | 3 |
| American football (NFL/NCAA) | 5 | 5 |
| Volleyball | 8 | 8 |
| MLB | 6 | 5 |
| **Total** | **47** | **37** |

The initial batch contained 38 rows across 30 domains. The later append added 9 rows across six directions (NHL, NBA, KHL, tennis, volleyball and MLB). It added no new major-football or American-football candidates in that run; those directions still have five candidates each from the earlier batch.

## Candidate dispositions

### NHL

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| NHL.com historical statistics announcements (two URLs) | Official owner reference; not ingestion approval | Both URLs belong to the same NHL owner group. Existing rights review flags automated collection and commercial/database use restrictions absent permission. |
| SportsDataIO NHL data dictionary | Conditional commercial Primary lead | Product fields are documented; exact contract scope, feed-level upstream lineage, correction path and historical snapshots remain unproven. |
| Hockey-History historical results | Research lead only | Dataset licence, original collector, revision history and commercial model-use rights not established. |
| infoDOCKET article | Secondary pointer only | Reports on NHL historical statistics; not an event-level data owner. |
| Hockey-Reference | Exclude pending rights clearance | Sports Reference owner group; terms and upstream lineage need review. Do not treat it as independent from other Sports Reference properties. |
| YouTube NHL statistics video | Exclude as data source | Video/announcement, not structured event-level records; same NHL owner group. |

### NBA

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| choucsan GitHub NBA Games dataset and its collection page | Exclude from independent-owner count; rights review required | The project identifies NBA.com as the official statistics source. Different hosts do not create independent collection. |
| ESPN historical statistics article | Secondary context only | Editorial article, not a structured independent event-level feed. |
| Kaggle historical NBA dataset (two URLs) | Exclude from independent-owner count pending rights proof | Dataset description attributes underlying data to NBA.com. A Kaggle copy does not create independent provenance or upstream rights. |
| NBA.com Stats | Do not use for Match-Factor betting analysis | NBA Terms section 9 restricts NBA Statistics to legitimate news reporting or private non-commercial use and expressly prohibits gambling-related use. NBA Stats FAQ also says the statistics are not available for download. |

### KHL

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| Wikipedia KHL page | Context only | Not a structured event-level source. |
| fastRhockey / SportsDataverse package index | Wrapper/tooling lead only | Documents access to KHL REST/Webcaster; package licence does not grant rights to underlying KHL data. Same official KHL lineage. |
| QuantHockey KHL page | Secondary statistics lead only | Field-level upstream provenance, correction history and intended-use rights are not established. |
| Elite Prospects KHL pages (two URLs) | Exclude absent written permission | Same provider/owner group. Existing KHL audit records restrictions on AI/ML and betting use absent a separate written licence. |
| SofaScore KHL page | Aggregator lead only | Upstream collection/correction lineage and bulk/model reuse rights are not established. |

### Major football

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| IFKDB links directory | Discovery directory only | Follow individual linked archives and assess each dataset separately. |
| SportsDataLinks directory | Discovery directory only | Directory, not an event-data owner or licence. |
| Goalserve football API | Conditional commercial-provider lead | Advertises broad historical results and statistics; require exact competition/field coverage, upstream map, correction lineage and a written agreement covering storage, model and betting analytics. |
| Quora discussion | Exclude as data source | User discussion, not structured factual data. |
| SportsAPIPro football API | Conditional provider lead | Marketing claims do not establish ownership, point-in-time snapshots, completeness or intended-use rights. |

### Tennis

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| Cito historical tennis API and Challenger API (two URLs) | One conditional provider lead, not two sources | Same domain/operator. Verify the downloadable sample licence, source manifest, event-level upstream lineage, revision history and commercial/betting/model scope. |
| RapidAPI Tennis API listing | Directory/marketplace lead only | Marketplace listing does not identify the upstream owner or grant the required rights. |
| tennis-api.com (two URLs) | One conditional provider lead, not two sources | Same provider domain. Docs describe ATP/WTA results across supported levels, including Challenger and ITF, plus historical odds; terms, upstream lineage and immutable as-of behavior still need qualification. |

### American football (NFL/NCAA)

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| College Football Results data warehouse | Historical research lead | Verify exact dataset licence, original collectors, completeness and correction history before any ingestion. |
| SportsDataIO NCAA Football data dictionary | Conditional commercial-provider lead | Requires commercial agreement for business use; field-level upstream lineage and historical availability snapshots remain to be proven. |
| NC State NFL visualization page | Research/educational material only | Useful pointer to play-by-play history, not a cleared raw feed. |
| NCAA football statistics and records | Official owner reference | Useful for scoped reference checks; rights and historical revision semantics still need review. |
| Sports Reference NFL play-by-play announcement | Secondary owner reference | Sports Reference owner group; not independent of its own datasets and rights need clearance. |

### Volleyball

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| Ahmad Free Tools archive builder | Exclude as data source | A tool page, not a demonstrated licensed dataset or event-level owner. |
| Wikipedia volleyball box-score template | Schema/context only | Not an event-data owner. |
| Global Sports Archive | Aggregator lead only | Exact upstream collection, correction lineage, historical depth and reuse rights remain unproven. |
| LSU, Pitt and UCLA team archives | Scoped official-team leads | Useful for those teams/seasons only. Check actual match-level fields, archive completeness and site reuse terms. |
| NCAA volleyball statistics and records | Official owner reference | Scoped reference source; not a universal archive or independent Control for NCAA-derived feeds. |
| VolleyballScores article | Secondary editorial context only | Not a structured independent event feed. |

### MLB

| Candidate | Disposition | Reason / next evidence |
|---|---|---|
| Retrosheet official site | High-priority historical archive candidate | Its official notice permits commercial products with prominent attribution. CSV files cover games with compiled data from 1897–2025; play-by-play includes deduced event files and is subject to corrections. Qualify completeness and field semantics before use. |
| Retrosheet research page | Same Retrosheet owner | A second URL on the same owner is not a second source. |
| MLB article about Retrosheet | Secondary pointer only | Describes Retrosheet; not an independent event-data source. |
| Wikipedia Retrosheet page | Secondary context only | Not an independent data owner. |
| OpenWiki Retrosheet mirror | Exclude from independent count | Mirror/derivative content, not a new source owner. |
| Grokipedia Retrosheet article | Exclude from independent count | Secondary generated/encyclopedic content about Retrosheet, not a data feed. |

## Correct operating rule: one Primary + one Control

The earlier wording in this document that required **three independent sources for every historical fact is superseded** by the policy in PR #61, `SOURCE_POLICY_PRIMARY_PLUS_CONTROL_2026-12-06.md`.

- One rights-cleared **Primary** supplies model features.
- One separately qualified, field-level independent **Control** performs scoped QC.
- Control observations are audit evidence, not an automatic second feature feed.
- No third-source requirement applies to every row. A third source may be consulted to resolve a material dispute.
- A missing Control observation is uncovered/pending, never a pass.
- A shared upstream owner, collector or correction path means the field is not independently controlled.
- Historical pre-match facts still require trustworthy point-in-time evidence. Current endpoints must not be used to reconstruct past lineups, injuries, odds or starters.

## Highest-value follow-up leads

1. **MLB / Retrosheet:** qualify the official CSV archive and attribution conditions; treat it as historical only, not a live feed.
2. **NCAA football / CFBD:** terms effective 2026-08-12 expressly permit commercial use, private caching, backtesting, feature engineering and model training, while prohibiting raw-data redistribution. However, the provider does not guarantee completeness, stable IDs or correction timestamps, and upstream field provenance is not fully disclosed. Strong conditional Primary candidate; no independent Control established.
3. **Tennis:** compare the documented tennis-api.com and Cito coverage against ATP/WTA/ITF competition requirements. Neither is approved until rights, owner, correction and point-in-time semantics are verified.
4. **NHL/NBA:** SportsDataIO has a commercial licensing route and historical feeds, but its free Discovery Lab is personal/non-commercial only. Do not use NBA.com statistics for betting analysis.
5. **Volleyball:** FIVB VIS documents lineups, set/match statistics and rally/event exports, but official FIVB/Volleyball World products share an owner group; rights and independent Control remain unresolved.
6. **KHL:** keep automated ingestion on hold until a written legal basis and a genuinely independent Control are identified.

## Source references reviewed

- NBA Terms of Use, section 9: https://www.nba.com/termsofuse
- NBA Stats FAQ: https://www.nba.com/stats/help/faq
- SportsDataIO commercial rights: https://sportsdata.io/help/data-rights-and-licensing-questions
- SportsDataIO historical data: https://sportsdata.io/help/historical-data-integration-guide
- SportsDataIO pricing/licensing: https://sportsdata.io/pricing
- CollegeFootballData Terms (effective 2026-08-12): https://collegefootballdata.com/terms
- Retrosheet CSV downloads and commercial attribution: https://www.retrosheet.org/downloads/csvdownloads.html
- Retrosheet CSV field overview: https://www.retrosheet.org/downloads/csvoverview.html
- Tennis API results/history documentation: https://docs.tennis-api.com/results
- FIVB VIS Web Service documentation: https://www.fivb.org/VisSDK/VisWebService/webindex.html
- FIVB live export fields: https://www.fivb.org/VisSDK/VisWebService/VolleyLiveExportOption.html
- StatsBomb Open Data: https://github.com/hudl/open-data

## Final status

- Tavily candidates: **47**.
- Distinct candidate domains: **37**.
- Rights-cleared Primary providers: **0**.
- Qualified Control pairings: **0**.
- Sports facts ingested from Tavily: **0**.
- Candidate discovery is complete for this batch; qualification and bounded source sampling are the next tasks.
