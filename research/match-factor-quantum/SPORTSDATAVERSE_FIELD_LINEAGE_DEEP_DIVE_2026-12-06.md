# SportsDataverse source-lineage deep dive — 2026-12-06

## Purpose

This is a deeper inspection of SportsDataverse's public module/source map. It distinguishes actual coverage across the eight Match-Factor directions, upstream source families, duplicate-source risks, and rights blockers.

No sports API was called, no data was fetched, no account/key was created, and no records were ingested. Findings are based on current public documentation and repository declarations.

## Key correction: SportsDataverse is not an all-eight-sports solution

The current sportsdataverse-py README documents NFL/CFB, NBA, NHL and European hockey including KHL, MLB and soccer. It does **not** document a tennis module or volleyball module.

Therefore:
- Technical acquisition candidate for NHL, NBA, KHL, major football, American football and MLB.
- Does not close tennis or volleyball.
- Must not be presented as coverage for all eight directions.

Primary docs:
- https://github.com/sportsdataverse/sportsdataverse-py
- https://sportsdataverse-py.sportsdataverse.org/docs/intro

## Upstream lineage by direction

### NHL
Documented source families: ESPN; NHL api-web; NHL EDGE; NHL Stats REST; NHL Records; Fox Sports.

The module is a wrapper/normalization layer, not a separate data owner. ESPN-backed fields must share an upstream-family ID with ESPN direct data. NHL api-web / Stats REST / Records / EDGE are NHL-origin and must be treated as one rights-holder family unless field-level evidence proves otherwise. Fox Sports cannot be assumed independent without knowing its upstream for each field.

**Disposition:** useful technical schema and endpoint map; not an approved commercial betting source. Previously audited NHL terms restrict NHL content absent permission. Multiple NHL endpoints are not independent Primary/Control sources.

### NBA
Documented source families: ESPN; stats.nba.com (large family of NBA Stats wrappers); Basketball-Reference; RealGM; public model datasets; Fox Sports.

Official NBA Stats API wrappers are not a rights workaround. NBA Terms of Use Section 9 expressly restricts NBA Statistics for gambling/commercial products absent express consent. ESPN or Fox fields may derive from the same official league feed; independence is not established by different hostnames.

**Disposition:** technical research only for NBA Stats-origin fields; block from commercial betting use absent express rights. For ESPN/Basketball-Reference/RealGM/Fox fields, upstream provenance and applicable terms remain to be established.

### KHL
The live docs provide a concrete module map:
- module: sportsdataverse.hockey.khl
- KHL site REST: 14 documented wrappers under www.khl.ru/rest
- KHL Webcaster mobile API: 9 wrappers under khl.api.webcaster.pro
- additional hand-written wrappers: 2

This is a meaningful technical discovery: two hostnames and 25 documented wrapper functions. It is **not** evidence of two independent sources. Webcaster may be an official/contracted delivery layer for KHL content, and the KHL site is itself the league source. Both must be treated as one KHL source family unless payload provenance proves otherwise.

Required technical inspection before implementation:
1. List every KHL wrapper and exact REST path/method.
2. Record request parameters, response fields, identifiers, timestamps and pagination.
3. Identify schedule, roster, game-event, player-stat, standings and correction fields.
4. Check whether both endpoints expose the same match IDs and overlapping values.
5. Establish source-owner and commercial rights for each field.
6. Confirm historical depth supports each team's last 10 completed matches, not only current/live fixtures.
7. Test whether corrections are timestamped and whether event time is distinguishable from retrieval time.

KHL statistical database rights are separately reserved by league regulations. Public loader and endpoint existence do not grant commercial betting rights.

**Disposition:** strongest newly discovered zero-cost KHL technical lead; still blocked for production/model use pending rights and lineage evidence. The two endpoints are not yet independent Primary/Control.

### Major football
The documented soccer module uses multiple source families: ESPN; American Soccer Analysis; FotMob; UEFA; FIFA; Football-Data.co.uk; OpenLigaDB; kloppy open event data; a reep identifier crosswalk; and a CC0 Transfermarkt dataset.

The package describes 12 major leagues, but source availability is not uniform across leagues, seasons or fields. A SportsDataverse row derived from ESPN is the same source family as ESPN direct. OpenLigaDB is a separate community-maintained source family, but ODbL obligations, contributor quality and coverage need handling. StatsBomb/kloppy event data is competition- and season-limited and cannot substitute for a complete live schedule/results source.

**Disposition:** promising free multi-source area. Next step is a competition-by-competition coverage matrix and exact field-level licence/provenance mapping. No universal "football source" should be declared.

### Tennis
No tennis module appears in the current SportsDataverse supported-sports/source table.

Separately audited free tennis data:
- Live Tennis API point-by-point public sample: CC BY-NC 4.0, research/teaching only; blocked for commercial use.
- TennisMyLife historical CSV: personal, educational and non-commercial research only; blocked.
- Jeff Sackmann-derived Match Charting datasets: CC BY-NC-SA 4.0; blocked.
- A small ATP 2015 sample with claimed CC BY 4.0 is a possible schema/test fixture only, subject to canonical repository/licence verification. It is not a live feed and does not establish a general licence for other seasons.

**Disposition:** SportsDataverse does not close tennis. Continue seeking first-party open results/statistics with explicit commercial reuse rights. Do not promote noncommercial research archives.

### American football (NFL + NCAA Football)
Documented source families: ESPN; stats.ncaa.org for NCAA football; NFL.com API ("Shield"); nflverse loaders; NFL Pro; PFF; Sleeper; On3 and 247Sports recruiting; Fox, Yahoo and CBS.

This is a mixed-rights environment. Exact nflverse release files can be used under their stated CC BY 4.0 licence where applicable, but do not generalize that licence to every module or source. NFL Pro and PFF are not presumed open just because wrapper code exists. NCAA stats and recruiting fields require their own source terms. ESPN/Fox/Yahoo/CBS can share upstream feeds and are not independent merely because they have different brands.

**Disposition:** strongest candidate for an open historical data pipeline via exact nflverse releases. Isolate CC BY 4.0 datasets from FTN or other separately licensed fields. NCAA FBS requires its own field-level manifest.

### Volleyball
SportsDataverse does not document a volleyball module.

A substantial public technical lead exists independently: FIVB VIS Web Service documentation says third-party applications can retrieve public volleyball and beach-volleyball data. Documented public request types include match lists, match results, live scores, player/team registrations and statistics. The GetVolleyMatch documentation shows UTC match time, team IDs/names, tournament, set score, end time and attendance; statistics docs expose per-set, match and tournament aggregates.

However, FIVB Terms of Service are a decisive rights blocker for automated commercial use:
- Section 8 prohibits exploiting the website/service or access for commercial or non-commercial purposes without prior written consent.
- Section 13 limits permission to view/store/print/reproduce/distribute proprietary material to personal non-commercial use and prohibits derivative works absent authorization.
- Third-party content may carry additional restrictions.

The public VIS interface is a technical discovery, not a free commercial data licence. Do not call it or ingest its data into Match-Factor unless rights are separately established.

**Disposition:** strong technical API documentation, but blocked for Match-Factor commercial betting use under published FIVB terms absent written consent. Continue searching for federation/league match sheets with explicit open licences or public datasets whose rights cover the intended use.

### MLB
Documented source families: ESPN; MLB Stats API; Baseball Savant / Statcast; Chadwick Baseball Bureau register; Fox Sports; SportsDataverse processed releases.

These are not all independent. MLB Stats API and Baseball Savant are MLB-origin families. A SportsDataverse release generated from either is not an independent Control. Fox/ESPN upstream provenance is unresolved field by field. The Chadwick register is an identifier resource, not a complete match-statistics source.

**Disposition:** useful technical coverage and historical data leads, but commercial/betting rights for MLB-origin statistics remain unresolved. Retrosheet is a separate historical candidate with its own terms/attribution, not a live feed.

## New FIVB volleyball findings

Official docs:
- VIS API introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- Public match request: https://www.fivb.org/VisSDK/VisWebService/GetVolleyMatch.html
- Statistic fields: https://www.fivb.org/VisSDK/VisWebService/VolleyStatistic.html
- Request catalogue: https://www.fivb.org/VisSDK/VisWebService/RequestList.html
- FIVB Terms: https://www.fivb.com/terms-of-service/

The documentation establishes a broad technical data model, but the terms prevent us from treating this as an approved free commercial source. It may still be useful as a reference for the schema needed by an independently licensed source.

## Independent Control and source-family policy

Use source-family IDs, not vendor names:
- NHL_OFFICIAL: NHL api-web, Stats REST, Records, NHL EDGE and league-published mirrors unless proven otherwise.
- NBA_OFFICIAL: stats.nba.com and NBA-origin copies unless proven otherwise.
- KHL_OFFICIAL: khl.ru REST and league-authorized Webcaster delivery unless proven otherwise.
- ESPN: ESPN-origin rows, including SportsDataverse ESPN wrappers/releases.
- NFLVERSE: exact CC BY 4.0 nflverse release datasets, separate from FTN or other sources.
- FIVB: FIVB VIS content and FIVB feeds.
- MLB_OFFICIAL: MLB Stats API and Baseball Savant/Statcast.
- Other source families must be assigned only after field-level evidence.

A Control candidate must have its own independently generated observation of the event/metric, not a different wrapper, CDN, endpoint, API client, or data warehouse containing the same original feed.

## Priority work order

1. KHL loader inspection: extract exact 25 wrapper paths and schema; compare KHL REST vs Webcaster overlap; determine if historical coverage supports rolling last-10 analysis. No live calls yet.
2. Football matrix: map the 12 soccer leagues to source families, season coverage, schedule/results/lineups/player stats/events and licence.
3. NFL/CFB: isolate exact CC BY 4.0 nflverse assets and map NCAA sources.
4. MLB: distinguish Retrosheet historical records, MLB Stats API and Statcast fields.
5. NHL/NBA: maintain hard rights blocks; search for genuinely independent open datasets that do not originate from official league stats.
6. Tennis: search for observed match-level results with explicit commercial reuse licence; keep NC datasets excluded.
7. Volleyball: search national leagues/federations for openly licensed match sheets; FIVB VIS remains rights-blocked.

## Conclusion

SportsDataverse is a useful free technical toolkit and source map, not a universal cleared data provider. It offers the most actionable new KHL technical lead in this audit, while revealing that tennis and volleyball are absent. FIVB VIS docs reveal rich public volleyball schemas, but FIVB's terms block commercial exploitation absent written consent. The eight-direction source-gap map remains active, and no source is promoted to Primary, Control, or model-eligible status by this document.

## Sources
- SportsDataverse Python README: https://github.com/sportsdataverse/sportsdataverse-py
- SportsDataverse live docs / Getting Started: https://sportsdataverse-py.sportsdataverse.org/docs/intro
- SportsDataverse data release architecture: https://github.com/sportsdataverse/sportsdataverse-data/blob/main/CLAUDE.md
- NHL Terms: https://www.nhl.com/info/terms-of-service
- NBA Terms: https://www.nba.com/termsofuse
- FIVB VIS API introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- FIVB public match schema: https://www.fivb.org/VisSDK/VisWebService/GetVolleyMatch.html
- FIVB statistics schema: https://www.fivb.org/VisSDK/VisWebService/VolleyStatistic.html
- FIVB request catalogue: https://www.fivb.org/VisSDK/VisWebService/RequestList.html
- FIVB Terms of Service: https://www.fivb.com/terms-of-service/
- Live Tennis API academic terms: https://livetennisapi.com/data/academic
- TennisMyLife dataset terms: https://stats.tennismylife.org/tennis-match-database
- nflverse data: https://github.com/nflverse/nflverse-data
- StatsBomb Open Data: https://github.com/statsbomb/open-data
