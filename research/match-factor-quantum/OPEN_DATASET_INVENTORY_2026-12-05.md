# Open dataset inventory and own-database build plan — 2026-12-05

## Decision

Match-Factor should build its own normalized historical corpus from publicly accessible datasets and official/open endpoints, rather than wait for a single universal vendor. This document is an acquisition shortlist and rights/provenance register, **not an approval to ingest**. Every dataset remains isolated until its exact release license, upstream lineage, field coverage and point-in-time semantics are checked.

The operating rule remains:
- one selected primary feed per sport/field;
- one independent control resource for scoped QC, not a second feature feed;
- no assumption of independence from different vendor names, wrappers, mirrors or APIs;
- 20 most recent completed matches per participant for a forecast, with deeper history used for training where available;
- immutable snapshots with observed-at timestamps; no reconstruction of historical pre-match states from current-state endpoints;
- never silently mix competitions, participants, seasons, or deduced and directly observed records.

## High-value open-data candidates

| Direction | Candidate | What it offers | Initial disposition |
|---|---|---|---|
| NHL | SportsDataverse / MoneyPuck / public NHL datasets | Game logs, box scores, play-by-play, skater/goalie and shot/xG-oriented datasets; MoneyPuck shot data spans 2007–2026. | **No commercial ingestion approval.** MoneyPuck explicitly limits its downloadable data to non-commercial use unless separately approved; NHL site terms limit NHL content to personal, non-commercial use and restrict database ingestion absent written permission. SportsDataverse wrappers/releases require per-feed rights review. |
| NBA | SportsDataverse (hoopR / nba packages), NBA Stats endpoints via nba_api | Schedules, rosters, box scores, play-by-play and player/team stats. | **Candidate for prototype.** nba_api is an unofficial wrapper; its MIT license covers the code, not automatically NBA data. Check endpoint terms, rate limits and data lineage. |
| KHL | SportsDataverse KHL loaders using KHL REST and KHL Webcaster endpoints | Schedule/results and selected KHL game/player/team facts through public site endpoints. | **Technical candidate only / legal review required.** The package documentation flags Russian operators and potential sanctions/legal issues for published mirrors or redistribution. Do not scrape, mirror or ingest until owner/terms review. |
| Major football | OpenFootball repositories | Public-domain/CC0 fixtures and results across many countries and competitions. | **Good low-risk baseline for match identity, schedule and final result**, subject to repository-specific license confirmation. Not enough by itself for lineups, player statistics, shots, corners, cards or odds. |
| Tennis | Jeff Sackmann ATP/WTA datasets; Grand Slam point-by-point archive; Match Charting Project | Long historical match results/rankings and selected point-by-point or shot-chart detail. | **Research-only unless a separate commercial permission exists.** The reviewed mirror is CC BY-NC-SA 4.0; Match Charting Project is user-submitted and its data license/coverage must be checked. Do not put non-commercial datasets into a commercial training corpus. |
| NFL | nflverse | Play-by-play, schedules, rosters, player/team stats and derived analytics. Most data in nflverse releases is CC BY 4.0; FTN data is CC BY-SA 4.0 and requires share-alike treatment. | **Strong candidate by individual release.** Pin exact release and license; exclude FTN data from closed/commercial derived models unless share-alike obligations are acceptable. Confirm field-level source lineage and correction behavior. |
| NCAA football | CollegeFootballData (CFBD) | API schedules, results, play-by-play, team/player stats and advanced metrics. | **Strong rights-capable candidate under current API terms**, including commercial use, private storage, backtesting and model training. However, no guarantee of field completeness/corrections and no third-party programmatic access to stored raw responses; resolve QC workflow and upstream provenance before ingest. |
| MLB | Retrosheet; MLB Stats API / Baseball Savant through suitable wrappers | Retrosheet play-by-play and game/player CSVs; Statcast and MLB game data through other public interfaces. | **Retrosheet is the strongest historical candidate** with commercial reuse permitted subject to prominent attribution. Preserve directly scored vs deduced provenance. MLB Stats API / Baseball Savant wrappers are technical access tools, not blanket data licenses. |
| Volleyball | FIVB VIS public web service; VolleyballAPI | Public match metadata and selected official match fields; VolleyballAPI advertises set scores and archive seasons. | **No ready free deep-history source established.** FIVB public endpoints do not themselves grant commercial model/QC rights. VolleyballAPI free key is limited to today/yesterday; archive since 2001 is on paid Archive/Complete plans. Do not build around a paid tier without approval. |

## Important evidence and exclusions

### NHL and MoneyPuck restriction
MoneyPuck's public download page states that its data is free for non-commercial purposes and journalists' ad-hoc use; other uses require contacting the publisher for approval. Its shot dataset is technically rich (over two million shots from 2007–2026), but the public grant does not clear a commercial Match-Factor corpus. NHL.com terms likewise limit NHL content to personal, non-commercial use and prohibit copying or entering NHL content into a database absent express written permission or another legal basis. Therefore neither MoneyPuck downloads nor direct NHL site/API extraction is admitted to the commercial corpus under the reviewed public terms. A separately licensed provider or a written permission is required.

References:
- https://www.moneypuck.com/data.htm
- https://www.nhl.com/info/terms-of-service

### SportsDataverse
The SportsDataverse describes a family of open-source packages and versioned season data releases, with play-by-play and stats across CFB, MBB, WBB, NFL, NBA, WNBA, NHL, PWHL, MLB and more. Its Python documentation maps KHL to KHL REST and KHL Webcaster endpoints; MLB loaders include MLB Stats API, Baseball Savant, ESPN and other sources; soccer loaders include ESPN, FotMob, UEFA, FIFA, Football-Data.co.uk, OpenLigaDB and other sources.

This is valuable as a **catalogue and ingestion toolkit**, not proof that all underlying source data share one license or one independent provenance. Before using a release, pin its repository, commit/release, dataset-specific license, source endpoint, upstream owner and corrections. Do not count SportsDataverse and an upstream source it wraps as independent controls.

References:
- https://www.sportsdataverse.org/about
- https://github.com/sportsdataverse
- https://sdv-py.sportsdataverse.org/docs/intro
- https://py.sportsdataverse.org/docs/khl/reference/khl_rest

### nflverse
nflverse states that most data releases (except FTN data from October 2026 onward) are CC BY 4.0, permitting commercial use with attribution; FTN data is CC BY-SA 4.0, so derived models/apps may need to be shared under the same terms. Individual release pages and package documentation govern exceptions. This is a useful candidate, but it does not by itself prove independent collection from the NFL's official GSIS/Genius path.

References:
- https://github.com/nflverse
- https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md

### OpenFootball vs Football-Data.co.uk
OpenFootball repositories are marked CC0 and provide fixtures/results across many leagues. Their coverage is suitable for the football schedule/result foundation, not a substitute for detailed match/player stats.

Football-Data.co.uk explicitly limits its free CSV/Excel use to personal betting and/or academic research, manual download or at most light automated download, and says it is not intended for commercial or AI data-training projects. Therefore **exclude its free files from the Match-Factor commercial/AI training corpus** unless a separate lawful license is obtained. Do not bypass this with mirrors or third-party copies.

References:
- https://github.com/openfootball/world
- https://github.com/openfootball/football.json
- https://football-data.co.uk/contact.php

### Tennis datasets
The reviewed Jeff Sackmann archive mirror states CC BY-NC-SA 4.0, which is not suitable for a commercial Match-Factor corpus. A separate Live Tennis API public sample states CC BY-NC 4.0 and therefore is also not a commercial-use source. These can be used only in a genuinely non-commercial research environment if all license conditions are followed; keep them out of the commercial production corpus. For commercial use, continue evaluating a rights-cleared provider or collect prospective snapshots under explicit terms.

References:
- https://github.com/micahp/tennis-point-by-point-archive
- https://github.com/JeffSackmann/tennis_MatchChartingProject
- https://github.com/livetennisapi/livetennisapi-data
- https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454

### Retrosheet
Retrosheet permits commercial products and transfers of its information when the required prominent attribution statement is included. Its CSV collection spans game-level data from 1897–2025 and includes game info, team stats, batting, pitching, fielding and parsed plays. Some play-by-play is deduced from newspapers and box scores; this distinction must remain explicit in the database and QC strata. Retrosheet is historical, not a current/live feed, and disclaims accuracy guarantees while accepting corrections.

Required attribution from Retrosheet must be preserved in any applicable product/data documentation:
"The information used here was obtained free of charge from and is copyrighted by Retrosheet."

References:
- https://retrosheet.org/
- https://www.retrosheet.org/downloads/csvdownloads.html

### Volleyball
The VolleyballAPI match endpoint returns set-by-set score and match metadata. Its docs state that the free key reads today and yesterday, while Archive and Complete plans expose every season since 2001. Therefore this is not a free historical archive. FIVB VIS documents public match retrieval, but public technical access is not a commercial data license. Keep FIVB as a field/coverage discovery source until rights and lineage are settled.

References:
- https://volleyballapi.com/documentation/matches
- https://www.fivb.org/VisSDK/VisWebService/GetVolleyMatch.html

### Candidate aggregators and broad free packs
SportsDataHQ currently advertises downloadable CSV packs for the latest completed season for hockey and football, without API keys or payment cards. This is worth a metadata/license inspection, but do not assume the provider's label or free download grants commercial model training or independent provenance. Its upstream data source and dataset license must be inspected before any ingestion.

Reference:
- https://sportsdatahq.com/data

WalrusQuant's sportsleader-data repository publishes Parquet game/player/team/roster data for MLB, NBA, NFL, NHL, CFB and men's college basketball, with stated history windows by league. It is a useful candidate for a quick schema/coverage audit, but its README says the data is rebuilt from ESPN-reported data. Treat it as a repackaging/normalization layer, not an independent control against ESPN-derived feeds; verify repository license and upstream rights before use.

Reference:
- https://github.com/WalrusQuant/sportsleader-data

## Own database: implementation sequence

1. **Create a source registry**: source_id, sport, competition, dataset/release, exact URL, license identifier/version, attribution text, upstream owner, collector, correction authority, retrieval method, approved purpose, rights status, and review timestamp.
2. **Create a dataset manifest** before download: file names, row counts, date range, schema, SHA-256, source commit/release, license, and field-level provenance.
3. **Keep raw immutable**: store original payload/file and retrieval timestamp separately from normalized tables; never overwrite a prior response. Store corrections as new versions.
4. **Normalize identities**: canonical IDs for sport, competition, season, team, player, match, event and market. Maintain explicit crosswalk tables; do not join on names alone.
5. **Preserve provenance per field**: source, upstream owner, observed timestamp, event timestamp, correction/version, direct/deduced/reconstructed classification, and confidence/quality flags.
6. **Build sport-specific staging first**. Start with low-risk, high-value baselines: Retrosheet historical MLB; nflverse releases after per-release license checks; OpenFootball fixtures/results; SportsDataverse dataset inventory for NHL/NBA/CFB. KHL and volleyball remain legal/rights/coverage gated. Tennis commercial history remains a rights gap.
7. **QC separately**: control-source samples are stored as audit observations and never silently added as features. If independent control cannot be established, status is not_checked, not pass.
8. **Readiness gate**: a participant's 20-match forecast history is ready only when 20 distinct completed matches exist with required fields, point-in-time validity and passed QC policy. Do not backfill missing matches with another competition or current-state data.

## Current status

- Inventory research only; no dataset downloaded, imported or inserted into Supabase.
- No source approved as primary or control.
- No API key, account, trial, subscription, payment or vendor contact.
- No production migration, deployment or merge.
- PR #52 remains Draft and unmerged. Add this inventory as documentation only; do not claim that the latest documentation commit has passed CI.
