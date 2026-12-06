# American-football source-pair audit — 2026-12-05

## Scope and decision

Match-Factor treats NFL and NCAA football as separate competition datasets inside one American-football direction. A source covering one competition does not corroborate a match in the other. The minimum remains two genuinely independent upstream owner groups per event; no third source is being sought.

**Decision: no two-owner, rights-cleared pair is approved for either NFL or NCAA football. No data was imported and no source-rights decision was written.**

## Candidate review

### CollegeFootballData (CFBD) — NCAA candidate

- Operator: Rad Sports Analytics LLC.
- Its Terms effective 2026-08-12 expressly permit commercial applications, private caching/storage, historical analysis, backtesting, feature engineering, model training and commercialization of independently created derived outputs.
- Raw API data may not be redistributed as a standalone dataset, bulk feed, database mirror or substitute API. API keys are organization/user-specific and must remain server-side.
- The API exposes game schedules/results, team box scores and player box scores; published availability ranges vary by data family and do not guarantee completeness.
- The service is specifically CollegeFootballData. It is a candidate NCAA provider, **not an NFL second source**.
- Source pages:
  - https://collegefootballdata.com/terms
  - https://api.collegefootballdata.com/data-availability
  - https://apinext.collegefootballdata.com/api/games

Status: **candidate only**. Rights terms are promising for the intended derived-output use, but feed-specific provenance, field coverage, current-season completeness, API quota and exact event-level reconciliation with a second NCAA provider remain unresolved. No API key was requested or used.

### nflverse — NFL candidate, feed-by-feed only

- The nflverse data repository publishes automated data releases, and most data is stated to be CC BY 4.0; FTN data is CC BY-SA 4.0 as of October 2026. Individual release documentation controls where a feed has a specific licence.
- nflfastR documents NFL play-by-play back to 1999 and describes scraping/building play-by-play. Its README credits historical JSON and scraper contributors. This is not sufficient to establish a separate upstream owner for every feed or every season.
- The repository's own automation documentation identifies different upstream contributors for different products: for example, FTN supplies charted data; participation data before 2023 came from NFL Next Gen Stats and later data from FTN; other packages consume Pro-Football-Reference or other upstream data. These are not one blanket independent owner.
- Sources:
  - https://github.com/nflverse/nflverse-data
  - https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md
  - https://github.com/nflverse/nflfastR
  - https://github.com/nflverse/nflreadr/blob/main/vignettes/articles/nflverse_data_schedule.Rmd
  - https://github.com/nflverse/nfl_data_py

Status: **candidate only**. CC licensing is useful but does not establish that nflverse is an independent upstream owner of NFL raw facts. Each dataset release must be mapped to its actual origin before owner counting. Do not count NFL.com-derived records and a downstream mirror/scrape of those same records as two owners.

### SportsDataIO — possible second provider for NFL and NCAA

- SportsDataIO's public licensing FAQ says commercial licences can permit ingestion, caching, storage, and using data as model inputs for statistical/ML systems and derived analytics, subject to the exact feeds and licensed use case.
- Its self-serve Discovery Lab is personal/non-commercial only; a public-facing, revenue-generating or business-operated product requires a commercial agreement. Commercial pricing is quoted per league, feed and use case.
- Its historical-data guide says historical records are accumulated from live coverage, rather than collected retroactively. It also says the archive does not retain prior versions, correction logs or point-in-time snapshots.
- Public materials reviewed do not identify the upstream origin of each NFL/NCAA feed sufficiently to establish event-level independence from CFBD, nflverse or league feeds.
- Sources:
  - https://sportsdata.io/help/data-rights-and-licensing-questions
  - https://sportsdata.io/terms-of-service
  - https://sportsdata.io/help/historical-data-integration-guide
  - https://sportsdata.io/pricing

Status: **commercially licensable candidate only**. The intended Match-Factor use would require a commercial agreement that explicitly covers the exact NFL/NCAA feeds, historical retention, model training, prediction generation and public/commercial derived outputs. No free Discovery Lab data is eligible for this project's commercial pipeline. Before counting it as a second owner, obtain written feed-level provenance and reconcile event/fact rows. No sales enquiry, subscription or data import was made.

### GridIron Data — not an independent second owner for its sourced facts

Its documentation identifies data sources by product:
- schedules, stats and betting lines: ESPN;
- injury statuses: ESPN, cross-checked against Sleeper;
- depth charts and official inactives: nflverse;
- snap-share data: nflverse / Pro-Football-Reference game-level snap counts.

Its Pro + Commercial licence permits model training and commercial derived predictions under its stated conditions, but the service republishes or combines other providers' data for the fields above. It therefore cannot be counted as an independent upstream owner against ESPN, nflverse or PFR for those same facts. Its own projections may be an independent derived product, but they are not a second corroborating source for raw match facts.

Sources:
- https://www.gridirondata.com/pages/docs.html
- https://www.gridirondata.com/pages/commercial-license.html

Status: **not accepted as a second owner for raw NFL match facts**. Do not count multiple feeds that trace back to ESPN/nflverse/PFR as independent.

### NFLMeta — excluded for model training

Its public terms permit some paid-plan commercial application/inference uses but explicitly prohibit model training/fine-tuning and systematic extraction that reconstructs its database. That does not satisfy Match-Factor's historical model-training and backtesting requirements.

Sources:
- https://nflmeta.org/api-docs/commercial-use
- https://nflmeta.org/terms

Status: **not eligible for Match-Factor model-training inputs unless separate written permission changes those restrictions**.

## Two-owner conclusion by competition

| Competition | Candidate 1 | Candidate 2 | Current decision |
|---|---|---|---|
| NCAA football | CFBD / Rad Sports Analytics LLC | SportsDataIO (commercial agreement and feed provenance unresolved) | No approved pair |
| NFL | nflverse (feed-specific upstream lineage unresolved) | SportsDataIO (commercial agreement and feed provenance unresolved) | No approved pair |

The candidates above are not being counted as verified owners yet. Separate websites, APIs, licences or file formats do not prove independent upstream collection. A source pair becomes eligible only after exact feed/field provenance, intended-use rights, event identity, timestamp quality and agreement are checked.

## Operational safeguards

- No third provider was searched for this pair; the project requires two, not three.
- No API key, free trial, paid subscription or sales enquiry was used.
- No data was downloaded or imported.
- No source was marked approved, restricted or rejected. Any operational hold remains distinct from a formal rights decision.
- No raw NFL/NCAA facts may enter verified features, backtests or forecasts until two independent owners are cleared and agree on the same event/fact.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
