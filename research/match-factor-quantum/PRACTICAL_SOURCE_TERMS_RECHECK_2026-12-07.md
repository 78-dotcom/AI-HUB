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
- Decision: do not use NBA.com-origin data, Sportsleader/ESPN mirrors or wrappers for MFQ model collection absent express permission.
- Source: https://www.nba.com/termsofuse

## KHL
- KHL REST and Webcaster are one official KHL source family; IceStat is a dependent KHL.ru-derived context source.
- SportStatsAPI's free KHL access is limited to 100 requests/day and 5/minute, up to 15 minutes delayed, and explicitly noncommercial with visible attribution. Its richer Insights are not free.
- Decision: dependent sources are acceptable, but no free source is cleared for a monetized Match-Factor database/model from the reviewed terms. Keep KHL official data and SportStatsAPI out of bulk ingestion/public mirrors pending rights.
- Sources: https://sportstatsapi.com/coverage/hockey/russia/khl/ ; https://py.sportsdataverse.org/docs/khl/reference/khl_rest

## Major football
- OpenLigaDB API is currently free without registration; data is licensed ODbL 1.0. Commercial reuse is possible subject to attribution/share-alike obligations for redistributed modified databases.
- Terms say records are community-entered without editorial review and may be inaccurate, incomplete or late; API availability is not guaranteed. Fair use requires central caching, low polling frequency and exponential backoff.
- Decision: practical dependent results/fixture source for supported leagues; store confidence and timestamps, retain ODbL obligations, and do not infer xG, lineups, injuries or odds.
- WFD remains the broader historical results candidate with per-row upstream source/licence and CC BY 4.0, pending local file/hash/schema validation.
- Sources: https://www.openligadb.de/en/terms-of-use ; https://doi.org/10.5281/zenodo.24420784

## Tennis
- Valuebetennis currently reports 481,953 ATP/WTA singles matches from 2021 onward, CC BY 4.0, including UTC date, tournament/surface/round, player IDs, final score, duration and recorded opening/closing Pinnacle odds.
- Methodology still lists multiple upstream source categories, so preserve provider lineage and do not treat source components as independent. Field-level rights for Pinnacle-origin observations remain under review.
- Decision: bounded historical candidate, not yet ingested. Source: https://www.valuebetennis.com/en/donnees.htm

## American football
- nflverse states most datasets, excluding FTN datasets as of October 2026, are CC BY 4.0 and may be used commercially with attribution; FTN data is CC BY-SA 4.0.
- NFL schedule release asset games.csv is pinned in Supabase with SHA-256 509fa922cbc879922b7e443c31eba50ff66b07c640d2010ca96d12190d60e262, size 2,193,433 bytes, updated 2026-12-06.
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
- Best current historical ingestion priorities: NFL games.csv (pinned), WFD football results, Retrosheet MLB archive, HSP NHL archive, then Valuebetennis after field-level rights check.
- Blocked from the monetized Match-Factor model pending express permission: MoneyPuck free NHL data, NBA.com-origin statistics, Sportsleader/ESPN-origin data, free KHL API sources with noncommercial terms, and Volleyball API bulk/competing-product use.
- No source data file was downloaded or bulk-ingested in this update.
