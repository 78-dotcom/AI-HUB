# Tavily discovery candidate triage — 2026-12-06

## Snapshot

Read-only review of `mfq.tavily_discovery_candidates`. These rows are discovery leads only; none is a verified data source or an approved ingestion source.

- Candidate rows: **62**
- Unique source domains: **47**
- Unique result URLs: **62**
- Unique titles: **56**
- Rows with a populated `published_date`: **0**
- All 62 rows have a Tavily relevance score. That score is not a reliability, accuracy, independence or licensing assessment.

## Coverage by the eight project directions

| Direction | Candidates | Unique domains | Assessment |
|---|---:|---:|---|
| NHL | 11 | 8 | Includes NHL.com and historical play-by-play leads; several secondary/paid sources |
| NBA | 6 | 5 | Kaggle/GitHub/ESPN leads; **NBA.com did not appear** |
| KHL | 12 | 9 | Broadest candidate count, but no KHL official domain surfaced |
| Major football | 5 | 5 | Mostly directories and commercial API leads; no major league official endpoint surfaced |
| Tennis | 5 | 3 | API vendors surfaced; ATP/WTA/ITF official sources did not |
| American football | 7 | 7 | NCAA.org and CFBStats surfaced; NFL official endpoint did not |
| Volleyball | 10 | 10 | NCAA and university archive pages; coverage is fragmented |
| MLB | 6 | 5 | Retrosheet and MLB.com surfaced; also derivative encyclopedia entries |

American football remains **one direction**; NFL and NCAA are separate competition codes within it.

## Candidate leads worth examining first

These are prioritization leads, not source approvals.

- **NHL:** NHL.com historical statistics pages; BigDataBall season play-by-play pages. SportsDataIO is a commercial lead; HFBoards is community discussion, not a primary statistics feed.
- **NBA:** Kaggle historical dataset and the `choucisan/nba_games` GitHub collection are leads for schema/coverage inspection. ESPN's historical-statistics article is secondary. NBA.com itself is missing from this discovery batch and needs a targeted search.
- **KHL:** EliteProspects, SofaScore, 365Scores, BetExplorer and the Kaggle player-performance dataset are leads. Official KHL endpoints still need to be discovered and assessed.
- **Major football:** ifkdb and SportsDataLinks are directories; SportsAPIPro and Goalserve appear commercial. These are not substitutes for official league/team feeds.
- **Tennis:** tennis-api.com, RapidAPI and Cito API are vendor leads. The Cito result surfaced under `lolesportsapi.com`, so domain/product identity needs verification. Official ATP, WTA and ITF endpoints are still missing.
- **American football:** NCAA.org and CFBStats are the strongest current college-football leads. Sports Reference and the NC State research page are useful leads for NFL historical play-by-play; Sportradar and SportsDataIO are commercial.
- **Volleyball:** NCAA.org plus Pitt, Michigan, UCLA and LSU university archives may provide usable public historical records, but they do not yet provide league-wide coverage.
- **MLB:** Retrosheet is the strongest historical archive lead; MLB.com has a history article. Grokipedia, Wikipedia and OpenWiki are derivative references, not independent source owners.

## Data-quality findings

1. **No candidate has a populated discovery publication date.** Do not use the empty field as an event timestamp or evidence that the underlying page is undated. The ingestion path must extract publisher timestamps from the actual source page/API.
2. **Discovery score is not quality.** A high score can belong to a derivative or irrelevant page. Candidate qualification must inspect coverage, field depth, IDs, event-time semantics, update cadence, access mode, license and upstream ownership.
3. **Multiple URLs from one domain are one upstream owner unless evidence proves otherwise.** Different pages, seasons, API endpoints, mirrors or datasets from the same organization do not create independent Control sources.
4. **Commercial and registration-gated candidates remain unapproved.** A discoverable API is not automatically free or permitted for storage, model training, public output or commercial use.
5. **No candidate has been promoted, rights-approved or ingested by this triage.**

## Next discovery queries

Run targeted discovery rather than another broad query:

- NBA.com official stats and game logs, explicitly constrained to `nba.com/stats`.
- KHL official statistics, game reports and historical box scores on KHL-owned domains.
- ATP, WTA and ITF official match/statistics archives.
- Official Premier League, UEFA, LaLiga, Bundesliga, Serie A and Ligue 1 historical statistics.
- NFL.com official statistics plus NCAA/CFBStats college-football records.
- Volleyball World and NCAA official match/statistics archives.
- MLB.com official game logs/Statcast alongside Retrosheet.

After targeted discovery, inspect each candidate directly. Keep it in the candidate ledger until source ownership, exact fields, coverage, timestamps and rights are established. Then assign a separate Control source from a genuinely different upstream owner for each feature path.
