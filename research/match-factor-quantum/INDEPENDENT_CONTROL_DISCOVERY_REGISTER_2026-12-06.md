# Match-Factor — independent Control discovery register (2026-12-06)

## Scope and decision rule

This register records zero-cost candidates that might independently observe the same match or metric as a proposed Primary. It covers the fixed eight directions:

1. NHL
2. NBA
3. KHL
4. Major football
5. Tennis
6. American football (NFL + NCAA Football)
7. Volleyball
8. MLB

A second website, wrapper, SDK, endpoint, API client, reseller, or normalized database is not independent if it republishes the same upstream observation. A candidate is not qualified merely because it has a permissive licence. The same field/metric, event identity, observation time, collection method, upstream lineage, correction process, and rights must be established.

No sports-data payloads were downloaded and no external sports-data APIs were called. No accounts, keys, paid services, database writes, ingestion, Render changes, deployments, source promotions, or merges were performed.

## Executive outcome

**No fully qualified independent Primary/Control pair was discovered in this pass.**

One new bounded lead was identified for volleyball: Sport Eden publishes team Elo ratings under CC BY 4.0, including commercial reuse. However, the available documentation does not sufficiently disclose the underlying match-result sources and calculation lineage to prove independence from any proposed result source. It is therefore an *unqualified derived-feature candidate*, not a Control.

Several apparent alternatives were explicitly rejected as Controls because their lineage is shared, their rights are non-commercial/unclear, their fields do not match, or their data are synthetic.

## Eight-direction register

| Direction | Primary candidate family | Possible Control lead | Independence finding | Rights / technical status | Decision |
|---|---|---|---|---|---|
| NHL | NHL official feeds; SportsDataverse NHL wrappers | Sportradar NHL historical documentation; independent historical hockey archives to investigate | Sportradar documentation says its NHL data transitioned to official NHL data in 2015. For modern seasons, this is not independent of NHL-origin statistics. Other archives not yet proven field-level independent. | Sportradar is a commercial provider, not a zero-cost acquisition path. NHL-origin content remains rights-blocked for commercial betting use absent permission. | No Control |
| NBA | NBA official stats; SportsDataverse/hoopR NBA | Independent scorekeeping or box-score datasets to investigate | NBA Stats wrappers and derivative datasets remain NBA-origin. A separate hosting domain does not establish independent observation. | NBA Terms §9 expressly prohibit gambling-related use of NBA Statistics absent express prior consent. | No Control |
| KHL | KHL REST; KHL Webcaster | Independent match reports/scorekeeping from clubs, broadcasters or competition partners | KHL REST and Webcaster share KHL event/player/club identifiers and belong to one KHL source family. No independently collected field set with documented rights was qualified. | KHL technical package documentation flags owner and sanctions/legal review before hosted publication or redistribution. | No Control |
| Major football | WFD CC0-upstream subset; openfootball; StatsBomb selected event data | Federation/competition official match sheets; a separate scorekeeper's match reports | WFD rows sourced from openfootball are the same upstream family. StatsBomb event data is a different observation family for selected matches, but does not cover the same universal final-result field set across all competitions. Federation match sheets may be useful but reuse/automation rights need verification per competition. | WFD is a conditional historical result candidate; StatsBomb has dataset-specific terms; no universal independent pair. | No Control |
| Tennis | ATP 2015 sample; tournament result archives | Match Charting Project; Live Tennis API; official tournament scorecards | Match Charting Project is crowdsourced shot-by-shot observation and could be methodologically distinct for its charted matches, but its licence is CC BY-NC-SA 4.0. Live Tennis API free access is limited and its broader historical access is plan-gated; the non-commercial research dataset cannot be used commercially. | Non-commercial or access-limited; ATP 2015 sample is one season only. | No Control |
| American football (NFL + NCAA Football) | nflverse release assets; CFBD candidates for NCAA | Independent game books / official school or conference box scores | nflverse contains multiple upstream families; another wrapper over nflverse is not independent. Official game books may provide a separate event record, but rights and machine-readable coverage must be checked school/conference by school/conference. NCAA/CFBD rights remain unresolved. | nflverse exact non-FTN releases remain conditional; NCAA blocked pending exact upstream rights. | No Control |
| Volleyball | Federation/league score sheets; public result archives | Sport Eden Volleyball Elo; independent national-federation match sheets | Sport Eden Elo is a separate calculated product, but its underlying match-result lineage and independent event collection are not sufficiently disclosed in the reviewed page. It cannot yet serve as a Control for scores or match stats. | Elo data page states CC BY 4.0 and commercial reuse with attribution. Method and upstream provenance remain an evidence gap. | Unqualified derived-feature lead only |
| MLB | Retrosheet | Lahman database; MLB Stats API; Baseball Savant | Lahman is season/player statistical data, not a same-field game-by-game PBP Control. MLB Stats API and Baseball Savant are MLB-origin and not independent from one another. Retrosheet remains the best rights-documented historical candidate, but a second independent event record with compatible coverage was not qualified. | Retrosheet permits commercial use subject to its prominent required notice; MLB-origin feeds need separate rights clearance. | No Control |

## Candidate notes and source evidence

### 1. NHL — Sportradar is not a zero-cost independent Control

Sportradar's NHL historical documentation states that its NHL API reaches back to 2013 and that in 2015 it transitioned to official NHL data. Its documented feeds include schedules, transfers, seasonal statistics, game summaries, analytics, faceoffs, play-by-play and shot zones.

This establishes technical depth, not free availability or independent provenance. The documented modern data lineage converges on official NHL data, and Sportradar is a commercial provider. It does not qualify as a zero-cost independent Control.

Reference: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-historical-data

### 2. NBA — preserve the hard rights boundary

NBA Terms of Use §9 says NBA Statistics may only be used for news reporting or private non-commercial purposes and prohibits use in connection with gambling activity absent express prior consent. This applies regardless of whether the data are accessed directly or through an unofficial wrapper.

A separate site that republishes NBA Stats does not become an independent Control. A candidate must demonstrate a distinct event-collection process and its own rights basis.

Reference: https://www.nba.com/termsofuse

### 3. KHL — source-family duplication remains the decisive blocker

KHL REST and Webcaster share cross-system game, tournament, player and club identifiers. Their overlap is evidence of a shared KHL source family, not two independent observations.

The next viable research target is not another API wrapper. It is a separately maintained match record whose collector, timestamp semantics, correction history and rights can be established—for example, a club or competition partner's own match protocol. No such candidate is approved by this register.

### 4. Major football — event datasets can cross-check only their own scope

WFD records per-row upstream source information. Any WFD row sourced from openfootball must remain in the openfootball source family. Do not count the normalized WFD copy as a second observation.

StatsBomb Open Data may offer a different event-level observation for selected matches, but it cannot be used as a universal Control for all competitions or for every final-score field without checking its match coverage and data semantics.

Federation and competition match sheets are a plausible discovery path for a separate final-score observation. Their public visibility alone does not establish commercial reuse or automated retrieval rights.

### 5. Tennis — rich charting data exists, but licence blocks commercial use

Jeff Sackmann's Match Charting Project documents more than 5,000 user-submitted professional matches with shot-by-shot observations. Its README expressly states CC BY-NC-SA 4.0 and non-commercial use only. This is a potential research-only independent observation for its charted subset, not a commercial Match-Factor Control.

Live Tennis API documents historical results, point/rally charting, live feeds and access tiers. Its repository documentation says completed-match listings require Basic or History plans, while Free access is limited to a single completed match and a small monthly history sample. The separate academic dataset is non-commercial. Do not treat a free sample as a free full archive.

References:
- https://github.com/JeffSackmann/tennis_MatchChartingProject
- https://github.com/livetennisapi

### 6. American football — game books are the next independent observation target

For NFL, use nflverse only at exact release/asset level and preserve its own source lineage. Do not count nflreadr/nflreadpy or other wrappers as independent from the same nflverse release.

A school's or conference's official game book may be an independently generated box-score record for NCAA Football, but this must be assessed individually: who produced it, whether the PDF is a primary scorekeeping artifact, whether it can be reused commercially, whether a stable archive exists, and whether machine extraction can be audited. NCAA rights do not inherit from NFL/nflverse licensing.

### 7. Volleyball — Sport Eden Elo is a lead, not a match-record Control

Sport Eden's volleyball Elo download page states that its Elo data are CC BY 4.0, including commercial copying, sharing and adaptation with attribution. The page exposes team identifiers, names, country, league, rating, rating change and date.

However, the page does not provide sufficient field-level provenance for the match-result inputs, full match list, event timestamps, source-family IDs, correction history or rating calculation reproducibility. The rating is a derived feature, not a raw observation of an individual match. It cannot validate an individual match score or a rally statistic.

Required next evidence:
- source list for every match result feeding the ratings;
- date/time and stable match identifiers;
- treatment of neutral venues, competition weighting and home advantage;
- Elo initialisation, update formula and season reset policy;
- correction/revision policy;
- reproducible versioned snapshots and checksums.

Reference: https://sporteden.com/rankings/elo/volleyball/download

### 8. MLB — keep the metric definitions aligned

Retrosheet offers game-level CSVs and event files and explicitly permits commercial products subject to its required prominent copyright notice. Its own coverage notes distinguish complete, deduced and missing event files.

Lahman is not automatically an independent Control for Retrosheet PBP: its common use is season/player statistics, a different aggregation and metric layer. MLB Stats API and Baseball Savant are both MLB-origin families and must not be counted as independent from each other.

Reference: https://www.retrosheet.org/downloads/csvdownloads.html

## False-Control rejection list

| Apparent second source | Why it does not qualify |
|---|---|
| SportsDataverse wrapper vs its upstream league/provider feed | Same upstream data; package licence does not confer upstream rights |
| KHL REST vs KHL Webcaster | Shared KHL event/player/tournament identifiers; same source family |
| NBA Stats vs hoopR / unofficial NBA API wrappers | Same NBA-origin statistics; gambling-use restriction remains |
| NHL API vs SportsDataverse/fastRhockey | Same NHL-origin source family; rights do not change |
| WFD vs openfootball for rows attributed to openfootball | WFD is a normalized copy of that upstream row |
| nflverse vs nflreadr/nflreadpy | Loader/client is not an independent event collector |
| MLB Stats API vs Baseball Savant | MLB-origin source family |
| Jeff Sackmann Match Charting Project for commercial use | CC BY-NC-SA 4.0 is non-commercial |
| TennisMyLife / non-commercial point-by-point datasets | Explicit non-commercial restrictions |
| Synthetic CC0 volleyball rally datasets | Not observed real matches; unsuitable for form, backtesting or calibration |

## Required next actions

1. Keep all eight directions visible in the source registry; do not mark any missing direction as complete.
2. For volleyball, request no vendor quote and make no account: inspect only public Sport Eden methodology and provenance documentation, then decide whether the Elo series can be reproducibly validated as a standalone feature.
3. For major football and NCAA Football, inspect public federation/competition game books and match sheets for independently produced event records, checking rights per competition.
4. For KHL, search for club/competition-partner match protocols and independently maintained historical results, not more wrappers around KHL endpoints.
5. For NHL/NBA, search for non-league-origin observed datasets with explicit commercial/betting rights; do not use official league statistics under restrictive terms.
6. For MLB, investigate independent game-score records with explicit commercial rights and align only identical fields and game IDs with Retrosheet.
7. For tennis, continue searching for explicitly commercial CC BY/CC0 match-level results; keep non-commercial charting data excluded.
8. For NFL, qualify official game-book archives as a potential independent observation; audit NCAA separately.
9. Do not run ingestion preflight or write to Supabase until a user-approved, rights-cleared sample pair exists.

## Final status

No new source is promoted to Primary or Control. The only new lead in this pass is Sport Eden Volleyball Elo, which remains unqualified for lack of input lineage. All eight directions remain represented; the existing rights blockers and zero-budget rule remain in force.
