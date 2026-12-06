# Match-Factor — practical source terms recheck (2026-12-07)

This update follows the user's instruction that dependent sources are acceptable. Independence is no longer a rejection condition. Provider rights, free-tier restrictions and technical access rules still apply.

## NHL
- MoneyPuck publishes rich downloadable game/player/goalie/line and shot-level data, including over 2 million historical shots and current-season updates.
- The provider's data page explicitly limits free use to noncommercial purposes and journalists for ad-hoc use with credit; other uses require permission. It also says unapproved scraping will be blocked.
- Decision: technically attractive but **not cleared for the Match-Factor betting/commercial model** without written permission.
- HSP remains a better historical candidate for commercial reuse with the required prominent attribution notice, 1917-18 through 2008-09; validate exact files and season coverage before ingestion.
- Sources: https://moneypuck.com/data.htm ; https://hsp.flyershistory.com/

## NBA
- NBA.com Terms §9 explicitly restrict NBA Statistics to news reporting/private noncommercial purposes and prohibit gambling-related use, commercial products/services and comprehensive regularly updated statistical databases absent express prior consent.
- BALLDONTLIE's October 2026 terms permit commercial, AI and lawful betting use of data lawfully obtained from them, but they explicitly do not clear third-party rights. The free tier only includes teams, players and games; player game stats, injuries and advanced stats require paid tiers. An account is required.
- Decision: do not use NBA.com-origin data, Sportsleader/ESPN mirrors or wrappers for MFQ model collection absent express permission. BALLDONTLIE remains disabled because the free tier lacks the statistics needed and upstream rights are not cleared; no account or key has been created.
- Sources: https://www.nba.com/termsofuse ; https://www.balldontlie.io/terms ; https://docs.balldontlie.io/

## KHL
- KHL REST and Webcaster are one official KHL source family; IceStat is a dependent KHL.ru-derived context source.
- SportStatsAPI's free KHL access is limited to 100 requests/day and 5/minute, up to 15 minutes delayed, and explicitly noncommercial with visible attribution. Its richer Insights are not free.
- Decision: dependent sources are acceptable, but no free source is cleared for a monetized Match-Factor database/model from the reviewed terms. Keep KHL official data and SportStatsAPI out of bulk ingestion/public mirrors pending rights.
- Sources: https://sportstatsapi.com/coverage/hockey/russia/khl/ ; https://py.sportsdataverse.org/docs/khl/reference/khl_rest

## Major football
- OpenLigaDB API is currently free without registration; data is licensed ODbL 1.0. Commercial reuse is possible subject to attribution/share-alike obligations for redistributed modified databases.
- Terms say records are community-entered without editorial review and may be inaccurate, incomplete or late; API availability is not guaranteed. Fair use requires central caching, low polling frequency and exponential backoff.
- Football Charts publishes a separate open historical dataset under CC BY 4.0: version 2026.10, DOI 10.5281/zenodo.23348754, 76,991 completed matches from 92 leagues across February 2023–July 2026. It includes UTC match date, HT/FT score and goal minutes, but no odds, xG, lineups or player data. The live free API is personal/research only; public apps/sites/channels require a paid Commercial plan, so the API is disabled for MFQ.
- WFD remains the broader historical results candidate with per-row upstream source/licence and CC BY 4.0, pending local file/hash/schema validation.
- **Actual import completed:** the Football Charts GitHub sample file csl_2025_results.csv contains 240 Chinese Super League 2025 matches. All 240 rows passed CSV-width, duplicate, score arithmetic/result and goal-minute count checks. All 240 were inserted into Supabase as single_source historical_match_result observations. Git blob SHA-1: 237691a3aef025488d70a3641ea06799a778427d. This is a one-league sample, not the full 92-league archive.
- Sources: https://www.openligadb.de/en/terms-of-use ; https://doi.org/10.5281/zenodo.24420784 ; https://www.football-charts.com/zh-cn/dataset ; https://github.com/ddevetak/football-dataset-zh

## Tennis
- Valuebetennis currently reports 481,953 ATP/WTA singles matches from 2021 onward, CC BY 4.0, including UTC date, tournament/surface/round, player IDs, final score, duration and recorded opening/closing Pinnacle odds.
- Methodology still lists multiple upstream source categories, so preserve provider lineage and do not treat source components as independent. Field-level rights for Pinnacle-origin observations remain under review.
- Decision: bounded historical candidate, not yet ingested. Source: https://www.valuebetennis.com/en/donnees.htm

## American football
- nflverse states most datasets, excluding FTN datasets as of October 2026, are CC BY 4.0 and may be used commercially with attribution; FTN data is CC BY-SA 4.0.
- NFL schedule release asset games.csv is pinned in Supabase with SHA-256 509fa922cbc879922b7e443c31eba50ff66b07c640d2010ca96d12190d60e262, size 2,193,433 bytes, updated 2026-12-06. It is not downloaded/ingested yet.
- Decision: use exact CC BY 4.0 assets, exclude FTN unless share-alike is accepted, keep NCAA FBS separately labelled, and retain nflverse plus upstream attribution.
- Sources: https://github.com/nflverse ; https://github.com/nflverse/nflverse-data/releases/tag/schedules

## Volleyball
- Volleyball API free key allows 50 calls/day and 10/minute, only today's and yesterday's matches. Its terms allow use in own work/apps/sites and display to own users, but prohibit bulk downloads to rebuild a database, reselling/redistributing/re-publishing the data itself, and use to build a competing product. Commercial product use is on paid plans.
- Decision: no bulk ingestion, no competing database, and no paid plan. Keep source disabled for automated MFQ collection. Free tier may only be considered for narrow on-demand checks if a free key already exists and intended use is permitted.
- Sources: https://volleyballapi.com/terms ; https://volleyballapi.com/documentation/export-matches

## MLB
- Retrosheet explicitly allows commercial use of its historical files subject to its prominent required copyright/attribution notice. Coverage includes historical game logs and event records with known gaps and deduced records.
- Decision: preferred historical candidate; pin exact release/file hash and validate coverage before importing. Keep current MLB Stats API data subject to MLB's own terms.
- Sources: https://www.retrosheet.org/ ; https://retro.baseball-reference.com/data_use.html

## Current conclusion
- All eight directions retain practical source candidates; no requirement for source independence.
- A free endpoint or open-source wrapper is not itself a data licence.
- Best current historical ingestion priorities: NFL games.csv (pinned), WFD and Football Charts football results, Retrosheet MLB archive, HSP NHL archive, then Valuebetennis after field-level rights check.
- Blocked from the monetized Match-Factor model pending express permission: MoneyPuck free NHL data, NBA.com-origin statistics, Sportsleader/ESPN-origin data, free KHL API sources with noncommercial terms, and Volleyball API bulk/competing-product use.
- Data actually ingested in this pass: 240 Chinese Super League 2025 results from the Football Charts CC BY 4.0 sample. Full 92-league archive and other historical candidates are not yet ingested.
