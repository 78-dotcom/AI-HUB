# Match-Factor zero-cost open-data audit — 2026-12-06

## Executive decision

The project budget for data acquisition is **zero**. This audit considers only sources that can be accessed without payment. It does not recommend subscriptions, paid trials, card-backed trials, vendor purchases, or paid API calls.

A free download or unauthenticated endpoint is not automatically licensed for commercial betting-related modelling. Every dataset remains blocked from production/model-eligible use until its exact upstream source, field lineage, applicable terms, commercial/betting rights, retention rights, and attribution are established.

This audit identifies a significant free research lead: **SportsDataverse**. It provides open packages and versioned data releases covering several Match-Factor directions, including a KHL loader. Its repository-level CC BY 4.0 licence is expressly limited to SportsDataverse's own rights and does not override league/provider rights. It is therefore a strong technical candidate, not blanket commercial clearance.

## Eight-direction coverage matrix

| Fixed direction | Zero-cost candidates found | Useful coverage | Current decision |
|---|---|---|---|
| NHL | SportsDataverse / fastRhockey; public NHL endpoints | Schedules, box scores, play-by-play, stats; historical release datasets | SportsDataverse is a research/engineering candidate. NHL-origin data rights remain unresolved for commercial betting use; public NHL terms are a blocker absent permission. |
| NBA | SportsDataverse / hoopR; public NBA endpoints; ESPN-backed loaders | Schedules, box scores, play-by-play, shot/stat endpoints | Technical candidate only. NBA terms expressly restrict gambling-related use of NBA Statistics absent consent; do not ingest NBA.com-derived stats into the commercial model. |
| KHL | SportsDataverse Python package lists KHL under European hockey feeds | League-specific feed is listed; exact endpoints, history depth, fields and source terms need direct qualification | New free technical lead. Not approved: package/repository licence does not prove KHL's permission for commercial use. |
| Major football | SportsDataverse soccer module; OpenLigaDB; football-data.org free tier; StatsBomb Open Data | SportsDataverse lists 12 leagues; football-data.org has a limited top-competition free tier; StatsBomb offers event data for selected competitions/seasons | Best free-source research area. Each competition/feed must be separately qualified; OpenLigaDB community data and ODbL obligations need explicit handling. |
| Tennis | ESPN public scoreboards; AIDb ATP results dataset; Live Tennis API public sample; Match Charting Project | Live scoreboards and historical match/result datasets; point-level datasets exist with restrictions | No currently verified commercial/betting-cleared free source. Live Tennis research dataset and Sackmann charting archive are non-commercial; ESPN/tour-site terms and automation rights need review. |
| American football (NFL + NCAA Football) | nflverse data releases; SportsDataverse / sportsdataverse-py; CollegeFootballData-derived datasets | NFL play-by-play and historical schedules/stats; CFB data and play-by-play | Strongest open-data candidate. Use exact nflverse-data release files under CC BY 4.0; exclude separately licensed FTN material. CFB upstream field lineage and licence must be checked dataset by dataset. |
| Volleyball | Public federation/competition websites; Volleyball API free endpoints; SportStatsAPI free tier | Free endpoints are limited to current/today-yesterday results; historical/rally data is advertised but paid or research-only | No verified free commercial-use historical/statistical source found. Do not treat free non-commercial API tier as cleared. Continue searching official federation and league match sheets. |
| MLB | SportsDataverse / baseballr; public MLB Stats API; Retrosheet | Schedules, box scores, Statcast/play-by-play, historical game records | SportsDataverse/Retrosheet are research leads. MLB Stats API terms/rights remain unresolved for commercial betting use; Retrosheet requires its own attribution/usage conditions. |

## Priority candidate: SportsDataverse

Public project:
- https://www.sportsdataverse.org/
- https://github.com/sportsdataverse/
- Python package: https://github.com/sportsdataverse/sportsdataverse-py
- Versioned data releases: https://github.com/sportsdataverse/sportsdataverse-data

What the project publicly documents:
- Open-source R, Python and JavaScript packages.
- Schedules, rosters, box scores, play-by-play and models across multiple leagues.
- The Python package lists NFL, NBA, NHL, MLB, soccer, NCAA sports and international hockey; the hockey module list includes KHL.
- The data release repository states that its own processed data and releases are CC BY 4.0 and may be shared/adapted commercially with attribution.
- The same repository expressly warns that its licence covers SportsDataverse's rights in collection, cleaning, joining and modelling, but does not grant rights held by upstream sources (for example league/team names, logos, provider terms, and odds).

Required next checks before ingestion:
1. Pin exact package version, repository commit, release tag and source file.
2. Inspect the producer repository and pipeline for each required sport/league.
3. Build a field-level manifest: field, upstream owner, upstream endpoint or release, original timestamp, SportsDataverse transformation, licence URL/version, attribution, commercial-use status, betting-use status, retention rights, and source-family ID.
4. For KHL, identify the exact official/third-party feed used by the package and its written/public licence; do not infer rights from the KHL loader's existence.
5. For NHL/NBA/MLB, block official-league-derived fields from commercial betting use unless an explicit rights basis is established.
6. Treat ESPN copies and SportsDataverse copies of ESPN data as one upstream source family, not independent Primary/Control sources.
7. Do not promote the package as an independent Control merely because it normalizes or republishes upstream data.

## Direction-specific findings and restrictions

### NHL and NBA
Public endpoints exist, but endpoint accessibility is not a licence. The previously audited NHL terms limit NHL content to personal/non-commercial use absent permission. NBA Terms of Use Section 9 expressly restrict NBA Statistics in connection with gambling and commercial products absent express consent. SportsDataverse loaders and wrappers do not change those upstream restrictions.

### KHL
SportsDataverse's current Python README lists KHL in its European hockey feed family. This is a material new discovery compared with the prior source-gap audit, which did not have this package-level KHL lead. It closes only the *technical discovery gap*, not the rights/provenance gap. Need inspect the actual KHL loader, data availability, endpoint, timestamps, history depth, and source terms. The KHL's own regulations identify KHL rights in statistical databases; no commercial permission is inferred.

### Football
SportsDataverse documents a soccer module across 12 leagues and multiple upstream sources (including ESPN, ASA, FotMob, UEFA/FIFA/MLS/NWSL APIs, Football-Data.co.uk, OpenLigaDB and open event datasets). These are not one homogeneous licence. Each competition and field needs its own source manifest. StatsBomb Open Data is useful for selected event-data competitions and seasons, but coverage is not universal.

### Tennis
The Live Tennis API academic dataset is explicitly non-commercial research/teaching only (CC BY-NC 4.0); its public sample does not grant commercial rights. The Jeff Sackmann archive mirror is CC BY-NC-SA 4.0. TennisMyLife public terms also restrict its ATP/WTA files to personal, educational and non-commercial research. These must not enter the commercial betting model. ESPN scoreboard endpoints are a technical lead only; terms and systematic retrieval rights remain to be established.

### American football
nflverse publishes versioned open data under CC BY 4.0 for the relevant nflverse-data releases. Use the exact release files and preserve attribution. Do not assume every dataset under the broader nflverse umbrella has the same licence: FTN charting/participation data has separate terms. College football feeds (including CFBD-derived data) require exact dataset and upstream rights mapping.

### Volleyball
Volleyball API's public free key provides a limited current-day/yesterday window and 50 calls/day; its own plan table marks commercial use as unavailable on Free. Its historical archive, lineups, player figures and richer modelling fields are paid. SportStatsAPI's free tier is explicitly non-commercial and does not include historical seasons/player statistics. Neither is an approved zero-cost commercial source. Search should continue against FIVB, CEV, national federations, league match sheets and open research repositories, recording source-specific terms and gaps.

### MLB
MLB Stats API is technically public, but public availability alone does not establish commercial betting rights. Retrosheet is a useful historical source with specific attribution/usage conditions. SportsDataverse/baseballr can simplify retrieval but does not grant upstream rights beyond its own licence.

## Source independence rule

A second website, wrapper, SDK, package, mirror, or database is not an independent Control if it republishes the same upstream source. Assign a source-family identifier at the field level. Where the upstream source cannot be established, mark lineage unknown and block the record. A Primary/Control pair must be independently sourced, not merely independently hosted.

## Zero-cost operating policy

- No paid subscriptions, paid plans, purchases, paid API calls, paid trials, or card-backed trials.
- Do not contact vendors to solicit paid quotes.
- Free account/API keys are not automatically forbidden, but do not create accounts or keys without a separate explicit need and approval.
- Prefer no-key public data, open GitHub releases, public federation match sheets, and datasets with explicit commercial licences.
- Do not scrape around access controls, bot challenges, or terms prohibiting automated access.
- Do not send records to Supabase or production ingestion until the provenance/rights gate passes.
- Preserve the eight-direction matrix on every audit; no direction may silently disappear.

## Sources reviewed

- SportsDataverse about: https://www.sportsdataverse.org/about
- SportsDataverse Python README: https://github.com/sportsdataverse/sportsdataverse-py
- SportsDataverse data release README and CC BY 4.0 scope: https://github.com/sportsdataverse/sportsdataverse-data
- SportsDataverse GitHub organization: https://github.com/sportsdataverse/
- NHL Terms of Service: https://www.nhl.com/info/terms-of-service
- NBA Terms of Use: https://www.nba.com/termsofuse
- Live Tennis API academic data terms: https://livetennisapi.com/data/academic
- Live Tennis API data repository: https://github.com/livetennisapi/livetennisapi-data
- Jeff Sackmann tennis archive mirror and licence: https://github.com/micahp/tennis-point-by-point-archive
- TennisMyLife terms: https://stats.tennismylife.org/tennis-match-database
- Volleyball API free tier and plan terms: https://volleyballapi.com/
- SportStatsAPI free volleyball plan: https://sportstatsapi.com/developers/free-volleyball-api/
- nflverse: https://github.com/nflverse/nflverse-data
- StatsBomb Open Data: https://github.com/statsbomb/open-data
- football-data.org: https://www.football-data.org/

## Audit boundary

This is a research/documentation change only. No external API requests, account creation, API-key creation, paid services, data downloads, database writes, source promotions, Render changes, deployments, or merges were performed.
