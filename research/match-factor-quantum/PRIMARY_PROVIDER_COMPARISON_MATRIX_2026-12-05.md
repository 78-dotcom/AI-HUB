# Primary provider comparison matrix — 2026-12-05

## Purpose and decision rule

This is a public-evidence shortlist for selecting one primary provider per competition/field group. It is not a source approval, procurement decision or ingestion authorization.

The project uses one rights-cleared primary source for routine model inputs plus one genuinely independent control resource for scoped quality-control audits. The control resource is not automatically a second model-feature feed and is not silently merged into primary records. Its audit scope, sample denominator, fields checked and uncovered fields must be explicit. A provider can be a primary candidate in one sport and a control candidate in another only if its actual collection chain and rights support that role. Never infer independence from different vendor names.

## Comparative matrix

| Direction | Strongest current primary candidates | Evidence-backed strengths | Material gaps / required proof | Current research preference |
|---|---|---|---|---|
| NHL | SportsDataIO; Goalserve; Sportradar NHL API; official NHL stats as a possible control endpoint | SportsDataIO documents live/final box scores, play-by-play, projected/confirmed goalie status, injuries and current line combinations. Goalserve lists NHL live scores, stats/lineups, results, odds and profiles, with historical data advertised since 2010. Sportradar documents NHL historical data from 2013, detailed game feeds and a daily change log; its NHL API says data is official NHL data collected by on-venue statisticians and monitored by Sportradar staff. NHL.com says historical box scores and player/team/game stats are available back to 1917. | SportsDataIO: historical point-in-time line combinations and on-ice/shift tracking absent in reviewed docs. Sportradar's official NHL data lineage may overlap with official NHL endpoints and must be checked against the selected primary before it can qualify as control. NHL.com/NHL API is official and useful for spot-checking final facts, but is not independent if primary data derives from the same NHL official distribution. Goalserve: no equivalent confirmed-goalie state/history documented; disclose upstream by field. | SportsDataIO remains lead deep-feed candidate; Sportradar and NHL.com are conditional control candidates only after exact field-level upstream and rights review; Goalserve alternate. |
| NBA | SportsDataIO; Goalserve; Sportradar NBA API; NBA.com/Stats as a possible control endpoint | SportsDataIO documents projected/confirmed starting lineups, depth charts, injuries, box scores and play-by-play. Goalserve advertises NBA live data, 10+ years stats history and broad package coverage. Sportradar documents NBA historical statistics back to 2013, official NBA data from 2017, game summaries/box scores/play-by-play and a daily change log. NBA.com/Stats is the league's official historical statistics destination and publishes box scores back to the 1946-47 season. | SportsDataIO archive lacks prior revisions, as-of queries and historical depth charts. Sportradar's official NBA data lineage may overlap with NBA.com or another primary feed; it is not automatically independent. NBA.com is an excellent official reference for final stats but cannot be called independent from a primary using the same official NBA distribution. Goalserve's field-level upstream and model/betting licence remain unresolved. | SportsDataIO lead candidate pending exact commercial order form; Sportradar/NBA.com conditional QC candidates only after provenance/rights review; Goalserve alternate. |
| KHL | KHL.ru official statistics; Goalserve; Statorium | KHL regulations identify the league Statistics and Analytics Department as responsible for official championship statistics and describe approved club statistic crews/STM System. Publicly documented KHL.ru REST endpoints expose schedules/results, game information, player box scores/career stats and player/team metrics. Goalserve lists KHL live scores, stats/lineups, results, odds and profiles; Statorium documents fixtures/results, player/team stats, lineups and goalie stats on request. | KHL.ru endpoints are documented by community-maintained wrappers, not a stable official API contract; direct commercial/model/QC rights are not established. Official KHL data may be the upstream of Goalserve or Statorium; independence cannot be inferred. Goalserve's field-level upstream and Statorium's collection lineage remain unresolved. Historical pregame goalie/lineup snapshots and correction history need samples. | KHL.ru is the strongest technical official reference candidate; Goalserve broad technical candidate; Statorium conditional QC candidate only after lineage and rights proof. No source approved. |
| Major football | Goalserve; SportsDataIO; Statorium (competition-specific) | Goalserve advertises 500+ football competitions and 90+ detailed; SportsDataIO documents confirmed XIs/bench workflow for supported competitions. | Need exact competition × field matrix: lineups/bench, formation, injuries, player/team stats, cards, corners, xG, odds and point-in-time history. SportsDataIO injury coverage is limited to selected competitions. Goalserve upstreams and rights are unresolved. | Shortlist Goalserve and SportsDataIO per competition; no universal winner. |
| Tennis | Sportradar; Goalserve; SportsDataIO; TennisData.App | Sportradar tier matrix documents ATP Challenger at Tier 2 (standard stats and point-by-point from round 1) and WTA 125 at Tier 6 (point-by-point from semifinals); ITF point-by-point is stated only through 2024. Goalserve advertises ATP/WTA/Grand Slam point-by-point and 10+ years history. SportsDataIO documents a dedicated Tennis API, but detailed coverage is narrower for some lower tours. TennisData.App terms permit commercial model training on lawfully accessed data but prohibit raw-data redistribution and do not grant third-party rights. | Need exact season/event coverage, qualifier depth, point-by-point completeness, retirement/walkover corrections, surface/indoor data, event-level upstream chain, and betting/model rights. Sportradar's commercial order form still needs review. | Sportradar lead for ATP/Challenger and defined WTA tiers; Goalserve/TennisData.App alternatives after provenance and rights review. |
| American football (NFL + NCAA) | SportsDataIO; Goalserve; CollegeFootballData (NCAA); MySportsFeeds (NFL candidate) | SportsDataIO documents NFL depth-chart/injury workflow but its reviewed CFB guide lacks lineup/depth-chart feeds. Goalserve advertises NFL/NCAA live data and 10+ years history. CFBD's 2026-08-12 terms expressly permit commercial use, private caching, backtesting, feature engineering, model training and commercial derived outputs, including post-subscription retention of data collected during access. MySportsFeeds claims its own crowd/staff reconciled play collection. | Distinguish NFL vs NCAA field coverage. Confirm inactive lists and lineup timing, play-by-play correction history, exact historical snapshots, API rights and upstream overlap. CFBD does not guarantee field source/completeness/SLA; MySportsFeeds public terms do not settle API data licence. | SportsDataIO lead candidate for NFL depth/injuries; CFBD strong NCAA rights candidate for results/stats/PBP; Goalserve alternate for both after sample/upstream/rights review. Do not use any feed for lineup-critical features until that exact feed is proven. |
| Volleyball | Goalserve; Statorium; Genius Sports (NCAA-specific); FIVB VIS (rights review) | Goalserve confirms fixtures, live scores, pre/in-play odds and standings for named competitions including CEV Champions League, Italian Serie A1, World Championship, Nations League, Brazil Super Liga and Olympics. | Goalserve public volleyball docs do not establish player/team box scores, lineups, player availability, set/point events or deep history. Statorium/Genius/FIVB require exact competition depth and full commercial/model/QC rights. | Goalserve is only a schedule/result/odds candidate today. Do not admit it to a lineup/player-stat model without proof of those feeds. |
| MLB | SportsDataIO; Goalserve; Retrosheet (historical only); MySportsFeeds | SportsDataIO documents pitch-by-pitch PBP, starting pitchers and projected/confirmed lineups. Goalserve advertises MLB live data and 10+ years stats history. Retrosheet explicitly allows commercial products with required attribution. | Retrosheet is historical, not a current feed, and disclaims accuracy guarantees/corrections. Goalserve needs exact pitch-level and starter fields. SportsDataIO needs historical lineup snapshots and correction history in the order form. | SportsDataIO lead for current deep feed; Retrosheet possible historical QC on covered fields with attribution; Goalserve alternate after sample. |

## Last-20 history and point-in-time limitations

The Match-Factor model requires each participant's 20 most recent completed matches, selected separately and strictly before the prediction cutoff. This is a model-history requirement, not the QC audit's minimum sample size. Each historical match is supplied by the approved primary feed; the independent control resource audits the corresponding primary data within its documented coverage. The control is not automatically a second model feed, and unverified/missing control observations cannot be counted as passes.

### Newly verified SportsDataIO historical limitation

SportsDataIO's official Historical Data Integration Guide states that the historical archive retains the latest recorded revision, not prior versions or a point-in-time snapshot trail; it has no as-of-time query. Historical injury data is retained as a snapshot at game start, while practice-report and between-game status changes are not retained; depth charts are current-state only. Historical betting line movement is a stated exception with recorded price/line changes.

This means SportsDataIO's advertised multi-year history may support 20-match final-stat windows, but does **not** by itself support reconstructing all pre-match lineup/injury/depth-chart states for those 20 games. That limitation must be resolved with a separately documented source or those historical features must be marked unavailable. Never infer past availability from current depth charts or overwritten injury feeds.

Source: https://sportsdata.io/help/historical-data-integration-guide

### KHL official-statistics candidate

The KHL's 2025 sports regulations assign official championship statistics to the KHL Statistics and Analytics Department and describe the league's STM system and trained club statistics crews. Publicly documented KHL.ru REST endpoints include schedule/results, game information, player game/career statistics and team/player statistics. This makes KHL.ru the strongest technical official reference candidate found in this pass. However, the endpoint documentation reviewed is community-maintained rather than a formal KHL developer contract; commercial model use, retention and QC rights remain unproven. Because Goalserve and Statorium have not disclosed field-level upstream lineage, KHL.ru cannot yet be declared an independent control for either.

Sources: https://www.khl.ru/documents/KHL_sports_regulations_2025_eng.pdf ; https://py.sportsdataverse.org/docs/khl/reference/khl_rest ; https://fastrhockey.sportsdataverse.org/reference/khl_game_info.html

### NHL and NBA official-history/control candidates

- **NHL:** NHL.com states that historical player/team/game statistics and box scores are available back to 1917. Sportradar's NHL API documents history back to 2013, detailed game-based feeds, and a daily change log; its collection statement says the NHL is the official source, with on-venue statisticians and Sportradar staff monitoring. This is strong technical coverage evidence, but it does not establish independence from a primary provider that also receives official NHL distribution. NHL.com is a possible final-score/box-score control endpoint only when the primary's field-level upstream is demonstrably separate.
- **NBA:** NBA.com/Stats states that official box scores extend back to the 1946-47 season. Sportradar documents NBA history back to 2013 and says it transitioned to official NBA data in 2017; its historical guide describes game summaries, box scores, play-by-play and a daily change log. NBA.com and Sportradar are not presumed independent from a primary using official NBA distribution. Treat them as conditional control candidates pending upstream-owner and correction-path comparison.
- A daily change log is evidence that updates can be detected; it is not, by itself, an immutable revision archive or proof that the exact pre-event state can be reconstructed.

Sources:
- NHL historical archive: https://www.nhl.com/news/nhl-historical-stats-press-release-291394420
- Sportradar NHL historical guide: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-historical-data
- Sportradar NHL data collection: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-api-basics
- NBA.com official statistics history: https://pr.nba.com/nba-stats-sap/
- Sportradar NBA historical guide: https://developer.sportradar.com/basketball/docs/nba-ig-historical-data

### Goalserve timestamp limitation

Goalserve's public API reference documents feed/event update timestamps such as `updated_ts` and `core.updated_ts`, but the public documentation reviewed does not establish an immutable historical revision archive or a reliable as-of-time query. An update timestamp on the current response is not proof of historical point-in-time reconstruction. Require written confirmation and sample evidence before using it for historical pre-match snapshots.

Source: https://documentation.goalserve.com/

## Rights and independence status

| Provider | Public rights evidence | Independence/provenance status | Decision |
|---|---|---|---|
| SportsDataIO | FAQ says commercial licences can cover storage, model/ML use, betting analytics/decision-support and derived outputs; post-termination retention is contract-specific. | Field-level upstream chain not publicly disclosed. | High-priority rights-capable candidate; require negotiated feed schedule and upstream map. |
| Goalserve | Reviewed public terms are dated 2020 and do not expressly establish Match-Factor's model/betting/QC/retention package. | Provider says its data is aggregated from stadium/TV reporting, collection and data exchange. | Broad technical candidate; legal rights and independence must be established contractually, by field. |
| CollegeFootballData | Current terms expressly permit commercial model/backtest use and post-subscription retention of data collected during access. | Field-level data-source lineage is not guaranteed by the terms. | Strong NCAA candidate for rights; provenance and field coverage still need audit. |
| Sportradar | Tennis tier/coverage documentation is detailed; no blanket Match-Factor rights conclusion is made here. | ATP official-data partnership is documented; source/rights scope differs by competition tier. | Strong tennis technical candidate; negotiate exact licence and field/tier rights. |
| Statorium | Public terms include one-domain/app restriction and no express full model/betting/post-termination grant. | Its collection method must be confirmed for each field; vendor brand alone does not prove independence. | Candidate only. |
| MySportsFeeds | Public website terms are not a clear API licence for the intended uses. | FAQ says own data source, crowd suggestions and staff play entry/reconciliation. | Potential independent control for North American leagues, subject to API contract and field lineage. |
| Retrosheet | Explicit commercial use permission subject to prominent attribution. | Historical event files; corrections may occur and completeness varies by era. | Historical MLB control candidate only for covered fields. |
| TennisData.App | Terms allow commercial processing/model training of lawfully accessed data; prohibit raw dataset redistribution and do not transfer third-party rights. | Third-party provider dependencies and field-level provenance remain unclear. | Tennis alternative, not approved. |

## Required proof package for every candidate

A provider advances from candidate only after all of the following are available:

1. Exact signed or otherwise binding API licence/order form covering the actual contracting entity and Match-Factor use.
2. Competition × season × field matrix with endpoint names, sample payloads, update cadence and historical depth.
3. Field-level provenance: original collector, upstream owner, upstream vendor/exchange, league/rightsholder and correction path.
4. Point-in-time timestamps and immutable revision/correction history sufficient to reconstruct what was knowable before kickoff.
5. Express rights for private storage, backtesting, feature engineering, model training, predictions, betting analytics/decision-support, derived commercial outputs, QC comparisons and audit-evidence retention.
6. Termination/deletion/retention schedule for raw and derived data.
7. For control role, written evidence that the audited fields do not share the primary's upstream owner, source exchange, original collector or correction source.
8. Empirical pilot sample with event identity, field completeness, discrepancy rate, correction lag and unresolved material discrepancies.

## Immediate conclusion

- **No provider is approved.**
- **Goalserve is now a credible broad technical candidate, not a rights-cleared provider.**
- **SportsDataIO remains the strongest public rights-capable commercial candidate for several deep-feed sports.**
- **CFBD is a strong NCAA football rights candidate.**
- **Sportradar is the most precisely tier-documented tennis candidate in the current review.**
- **Volleyball remains the weakest deep-statistics area:** public Goalserve coverage proves only fixtures, scores, odds and standings.
- The verification contract remains **one primary feed + one genuinely independent control resource**. The control resource performs scoped QC; it is not silently merged into model features. Official league endpoints can be excellent reference resources but are not independent if the primary uses the same official distribution or correction path. Do not add a third source to satisfy a gap.

## Public source URLs reviewed

- Goalserve general FAQ and aggregation statement: https://www.goalserve.com/en
- Goalserve full package coverage: https://www.goalserve.com/en/sport-data-feeds/full-package-api/coverage
- Goalserve hockey description: https://www.goalserve.com/en/sport-data-feeds/ice-hockey-api/description
- Goalserve volleyball coverage: https://www.goalserve.com/en/sport-data-feeds/volleyball-api/coverage
- Goalserve terms: https://www.goalserve.com/en/terms-and-conditions
- SportsDataIO data rights: https://sportsdata.io/help/data-rights-and-licensing-questions
- SportsDataIO developer guides: https://sportsdata.io/developers
- CFBD terms: https://collegefootballdata.com/terms
- Sportradar tennis tiers: https://developer.sportradar.com/tennis/docs/tennis-ig-data-coverage-tiers
- Statorium KHL API: https://statorium.com/ice-hockey-api/khl-api
- Statorium terms: https://statorium.com/terms-of-use
- MySportsFeeds FAQ: https://www.mysportsfeeds.com/faq/
- MySportsFeeds terms: https://www.mysportsfeeds.com/terms-use/
- Retrosheet event-file rights: https://www.retrosheet.org/gamenew.htm
- TennisData.App terms: https://tennisdata.app/terms/


## Football and tennis qualification update — 2026-12-05

### Major football: competition-specific comparison

Sportradar is now a serious technical candidate alongside Goalserve and SportsDataIO, but its coverage is explicitly tiered by competition and season. Its Soccer API coverage matrix defines nine tiers. Tier 1 includes live extended player statistics, deeper team statistics, detailed timelines, pre-match lineups and formations, rosters and a missing-players service. Tier 2 includes deeper stats and lineups (formations for most matches); Tier 3 has hard facts and pre-match lineups but formations only for a few matches; Tiers 4–5 add lineups and hard facts only post-match. Tiers 7–9 lack meaningful lineup/player-stat depth. Therefore a league name appearing in the catalogue is not enough: record exact season tier and the Season Info coverage flags before admitting a competition.

Sportradar's historical guide says soccer data can extend to 2007 depending on competition and tier, but the normal rule of thumb is current season plus two previous seasons. Historical match stats are retrieved event by event from season schedules and sport-event feeds. It also says data is primarily collected by Sportradar. This establishes historical result/stat retrieval, not a complete immutable archive of what was knowable before kickoff; historical pre-match lineup, missing-player and injury timestamps still need field-level proof.

SportsDataIO publicly documents projected/confirmed XI and substitute benches, formation/pitch positions, injury fields, and confirmed lineups available 10 minutes to one hour before kickoff. Its public injury list is competition-limited (including Premier League, La Liga, Bundesliga, Serie A, Ligue 1, Eredivisie, Champions League and selected international tournaments). Its soccer odds feed documents opening price, line movements and closing price for supported leagues. The historical guide's general archive limitation remains material: latest revision only, no as-of query or revision trail. Do not assume that current lineup/injury endpoints reconstruct historical pre-match states.

Goalserve publicly claims 500+ live soccer leagues, historical results back to 2006, detailed player/team statistics from 2016, historical lineups/cards/goals/substitutions, and prematch/inplay odds. Its FAQ says live lineups/formations arrive 45–60 seconds before kickoff and player statistics include shots, passes, crosses, assists and goals. These are vendor claims and do not by themselves prove historical point-in-time lineup/injury snapshots, xG, complete competition-specific field coverage, immutable corrections or upstream independence. Its aggregation/data-exchange model and 2020 public terms remain unresolved blockers.

Football disposition: no universal winner. Shortlist by competition/field:
- Sportradar: technically strongest documented coverage taxonomy and deep Tier 1/2 data; verify each competition-season, historical lineup/missing-player snapshots, correction history, contract rights and upstream.
- SportsDataIO: useful lineup/bench/formation/injury and timestamped odds workflow for the expressly covered competitions; historical as-of reconstruction is not established.
- Goalserve: broad historical/competition reach candidate; lineup timing and player stats advertised, but provenance, rights and point-in-time archive remain unresolved.
- xG, advanced event coordinates and any other non-explicit metric remain not-established until the exact competition/season endpoint and sample payload prove them.

### Tennis: tour/tier and official-rights distinction

Sportradar's Tennis coverage matrix gives a precise but non-uniform map: Grand Slams Tier 1 have extended stats, full point-by-point from round 1 and post-match corrections; ATP Tour and Challenger Tier 2 have official data, standard stats, point-by-point from round 1 and corrections; WTA upper tiers have standard stats and point-by-point from round 1; ITF Tier 5 is documented only through 2024, without post-match corrections or court information; WTA 250/125 Tier 6 has point-by-point only from semifinals. Qualification rounds can have lower coverage than main draws. Every candidate match must therefore carry its competition tier and actual per-match coverage flags; do not infer qualifier coverage from the main draw.

The official ATP/Tennis Data Innovations announcement says Sportradar holds global ATP data and betting-streaming rights for ATP Tour and Challenger events for a six-year cycle beginning 2024. Sportradar's API FAQ separately says it independently collects tennis data generally, but supplies official data for ATP tournaments only. Consequently:
- ATP/Challenger: Sportradar is a strong official-data primary candidate, but it is not automatically independent control for another feed that sources the same ATP/TDI distribution.
- WTA: Sportradar says its tennis data is independently collected, not official WTA data. This may make it a control candidate against a different primary, but field-level collection and rights still require proof.
- ITF: the documented Sportradar Tier 5 data stops at 2024; it cannot be assumed to provide current ITF point-by-point coverage.
- Qualifiers and lower-tier events must be checked match by match through the coverage object.

TennisData.App's commercial API docs expose ATP/WTA match identity, stats, point-by-point, bookmaker odds and odds movements as separate endpoints; the docs state no live/in-play odds and that not all data is live. It is an alternative candidate, but endpoint availability is not proof of complete tour/qualifier coverage, independent provenance, pre-event snapshots or licensed rights for every source component. Its terms and third-party rights limitations remain part of the approval gate.

Goalserve advertises ATP/WTA/Grand Slam point-by-point and 10+ years of history, but exact Challenger/ITF/qualifier coverage, match-level completeness, corrections, rights and upstream lineage remain unproven in the public evidence reviewed.

Tennis disposition: Sportradar leads for ATP/Challenger and explicitly documented WTA tiers; TennisData.App and Goalserve remain alternatives pending event-level samples and rights/provenance review. None is approved. A 20-match player history must not be assembled by silently blending tours or filling missing Challenger/ITF records from a different source.

### New public evidence

- Sportradar soccer coverage tiers: https://developer.sportradar.com/soccer/docs/soccer-ig-data-coverage-tiers
- Sportradar soccer historical data: https://developer.sportradar.com/soccer/docs/soccer-ig-historical-data
- Sportradar soccer API basics / extended stats: https://developer.sportradar.com/soccer/docs/soccer-ig-api-basics
- SportsDataIO soccer coverage: https://sportsdata.io/developers/coverages/soccer
- SportsDataIO soccer workflow: https://sportsdata.io/developers/workflow-guide/soccer
- Goalserve football coverage: https://www.goalserve.com/en/sport-data-feeds/football-api/coverage
- Goalserve soccer coverage and lineup timing: https://www.goalserve.com/en/sport-data-feeds/soccer-api/coverage
- Sportradar tennis tiers: https://developer.sportradar.com/tennis/docs/tennis-ig-data-coverage-tiers
- Sportradar tennis API FAQ (official ATP data vs independent collection): https://developer.sportradar.com/tennis/reference/faq
- ATP/TDI announcement of Sportradar ATP and Challenger rights from 2024: https://www.atptour.com/en/news/sportradar-atp-partnership-december-2023
- TennisData.App commercial API docs: https://tennisdata.app/tennis-api/docs/


## Volleyball and MLB qualification update — 2026-12-05

### Volleyball: FIVB VIS is a material technical candidate

FIVB's VIS Web Service documentation says third-party applications can access public data for volleyball, beach volleyball and other events; registered users can access additional data and modify data. The live volleyball export schema is unusually relevant to Match-Factor: it documents match events and identifiers, event time offsets, tournament/match/team/player information, set-start lineups, player/ball positions, score, set statistics, rally-by-rally lineups, rally scores, match statistics and player/team statistic metadata. This is substantially deeper than the publicly documented Goalserve volleyball feed, which confirms fixtures, scores, odds and standings but does not establish player/lineup/set-event depth.

A separate volleyball API documentation site also advertises match-level every-set results, every rally, per-player serve/reception/attack/block figures, starting six by court zone for every set, substitutions and coaches. It is a technical candidate only; the reviewed evidence does not settle the operator's legal identity, source lineage, full competition coverage or commercial model/QC rights.

**Volleyball disposition:** FIVB VIS becomes the leading official technical reference candidate for deep match structure and statistics, with Goalserve remaining a broad schedule/result/odds candidate. VIS public-data access is not equivalent to permission for commercial storage, model training, betting decision-support or QC audit retention. Its upstream may also be the same official competition data distributed to other vendors; no independence is assumed. Require rights confirmation, competition-by-competition coverage, sample payloads, timestamp/history semantics and upstream/correction mapping before approval.

### MLB: stronger multi-candidate evidence, but historical pre-match snapshots remain a gap

SportsDataIO's MLB coverage documentation lists:
- game schedules with probable pitchers and game-day state;
- team/player box scores and player game logs;
- pitch-by-pitch play-by-play, including pitch and at-bat outcomes and involved-player statistics;
- projected and confirmed starting lineups, daily depth charts, injury/IL/suspension information and transactions;
- timestamped opening, movement and closing odds for supported markets.

This is strong technical evidence for a current MLB primary candidate. Its historical archive caveat still applies: no prior revision trail or general as-of-time query; historical injury status is a game-start snapshot and depth charts are current-state only. Therefore the feed can support completed-game statistics but does not, by itself, reconstruct all historical pregame lineup, injury, depth-chart and probable-pitcher states.

Sportradar's MLB API documents historical regular-season, preseason, postseason and All-Star data from 2013; Statcast data from 2020. Its historical documentation says new fields are generally not backfilled to older seasons. Its Global Baseball historical guide says completed games can still be corrected and that updates are exposed through a rolling 24-hour Sport Events Updated feed. This is useful for correction monitoring, but it is not an immutable multi-year revision archive. Official MLB distribution lineage and correction path must be compared with the selected primary before Sportradar can be considered an independent control.

Retrosheet remains a rights-favorable historical candidate for commercial products with required attribution, but coverage varies by era and it is not a live feed. Its historical lineups/batting orders/starting pitchers can help validate selected historical fields where the exact season and event are covered.

**MLB disposition:** SportsDataIO is the strongest current deep-feed technical candidate; Sportradar is a substantial alternate/control candidate subject to official-source overlap and contract review; Retrosheet is a possible historical QC resource on covered fields. No provider is approved.

### New public evidence

- FIVB VIS Web Service introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- FIVB volleyball live export fields: https://www.fivb.org/VisSDK/VisWebService/VolleyLiveExportOption.html
- FIVB live data object model: https://docs.api.fivb.com/dotNetSDK/api/Fivb.Vis.Events.Live.html
- Volleyball API endpoint documentation: https://volleyballapi.com/documentation
- SportsDataIO MLB coverage: https://sportsdata.io/developers/coverages/mlb
- SportsDataIO MLB workflow: https://sportsdata.io/developers/workflow-guide/mlb
- Sportradar MLB historical data: https://developer.sportradar.com/baseball/docs/mlb-ig-historical-data
- Sportradar Global Baseball historical retrieval and correction monitoring: https://developer.sportradar.com/baseball/docs/global-baseball-ig-retrieving-historical-data
- Retrosheet commercial-use notice: https://www.retrosheet.org/gamenew.htm


## Rights and upstream-lineage audit — 2026-12-05

### SportsDataIO: strongest public rights language, still contract-gated

The current SportsDataIO Data Rights and Licensing FAQ expressly says commercial licenses may permit API ingestion/storage, use in statistical and machine-learning models, derived analytics, and betting analytics/modeling/decision-support. It also says post-termination retention of raw or derived data is possible but governed by the individual agreement, and attribution is standard. This is materially stronger public evidence than the Goalserve website terms. It is not a blanket grant: the exact leagues, feeds, commercial use, QC comparisons, audit retention, derived outputs and post-termination retention must appear in the signed license. Its Discovery Lab is explicitly personal/non-commercial and is not an acceptable production substitute.

### Sportradar / ATP-TDI: specific contract restrictions may conflict with independent QC

The publicly posted Official ATP Addendum (version 02 December 2024) says TDI has the right to license Official ATP Data and that Sportradar supplies it under a sublicense. For all licensees under that addendum:
- the licensed materials remain TDI/licensor intellectual property;
- data relating to matches may not be provided to parties other than Sportradar, TDI and ITIA without written permission, subject to legal/regulatory exceptions;
- on licence expiry/termination, licensed materials must be removed from the permitted betting service and returned or destroyed;
- the licensee must enter into and comply with the ITIA Data Sharing Agreement, including prohibited-bet/activity rules.

For customers purchasing **Official ATP Live Odds or Official ATP Live Data**, the additional section 3 restrictions say not to acquire/use unofficial TDI feeds, collate data, trade on information from TV/internet/attendance/other sources, acquire odds feeds for match markets from unauthorised third parties, or create markets using unauthorised third-party data.

These are not necessarily universal terms for every Sportradar tennis API product: the addendum is expressly tied to licensed Official ATP materials, and section 3 is limited to purchasers of Official ATP Live Odds/Data. However, if Match-Factor's contemplated feed/license falls within these scopes, a separate external QC control, cross-source comparison, historical retention, or combining third-party odds/data could be restricted. **Do not approve Sportradar ATP as primary or control until the actual product schedule and written permissions expressly resolve QC sharing, independent audit, model/backtest use, odds sourcing, retention and termination.** This is a material new contractual blocker, not a mere administrative item.

### FIVB VIS: public endpoint access is not a data licence

FIVB's VIS documentation says third-party applications can access public volleyball/beach-volleyball/event data, while registered users may access additional data and modify data. The documentation does not itself grant commercial storage, model training, betting decision-support, redistribution, QC sharing, or post-termination retention rights. It also does not publish an upstream lineage/correction contract for each field. FIVB VIS remains a strong official technical reference candidate, but no rights approval follows from public endpoint availability.

### Goalserve: public website terms are not an API data-rights schedule

The public Goalserve Terms and Conditions remain dated 30 November 2020 and are framed around website/service subscriptions. They include auto-renewal and trial billing provisions, but do not affirmatively grant Match-Factor's required API rights for raw-data retention, model training/backtesting, commercial derived outputs, betting decision-support, independent QC comparisons or post-termination retention. The API reference separately says API access requires registration and a private key. Neither page is a substitute for a signed API feed schedule with field-level upstream owners, third-party rights, permitted uses and retention terms. No trial/account was opened.

### Upstream-independence rule strengthened

- ATP official scoring distributed by TDI through multiple sublicensees is one underlying source lineage, not independent observations merely because it arrives through different vendors or feeds. A secondary feed and official fast feed can be distinct distribution paths but share the same umpire/scoring origin.
- FIVB VIS and any vendor ingesting the same official FIVB/competition event feed must be treated as potentially common lineage until field-level evidence shows otherwise.
- SportsDataIO's public statements about its own data operations do not prove independent upstream ownership for every sport/field. Obtain source-owner and correction-path mapping per field.
- Where the only available control shares the primary's authoritative event/scoring lineage, mark the control unavailable for that field; do not lower the independence standard or count the second vendor as independent.

### New rights/provenance evidence

- SportsDataIO Data Rights and Licensing FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- Sportradar Official ATP Addendum, version 02 December 2024: https://sportradar.com/official-atp-addendum/?lang=en-us
- FIVB VIS Web Service introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- Goalserve public Terms and Conditions (last updated 30 November 2020): https://goalserve.com/ru/terms-and-conditions
- Goalserve API Reference (registration and private API key required): https://documentation.goalserve.com/v1/


## Additional candidate rights review — 2026-12-05

### NCAA Football — CollegeFootballData (CFBD): strongest explicit public rights candidate

CFBD Terms effective 12 August 2026 expressly permit commercial use, private caching/storage/normalization, historical analysis, backtesting, feature engineering, model training and commercial exploitation of derived outputs. They also allow retaining API data obtained while access was active after subscription/access ends, subject to continuing terms. Raw-data redistribution, bulk mirrors and substitute APIs are prohibited; API keys are non-transferable and third parties may not receive direct/programmatic access to the key or stored raw responses. Attribution is recommended, not required. No SLA or guarantee of a particular field, correction schedule, identifier or availability is promised. CFBD also expressly says the data should not be represented as official NCAA/conference/school data and grants no third-party trademark/name/likeness rights.

This is strong public permission for the planned NCAA model/backtest use, but not a full provider approval: source collection/upstream provenance, field completeness, correction history, point-in-time snapshots and permission for our internal QC comparison/audit retention still need technical verification. Use must remain server-side; never expose or transfer the API key.

### TennisData.App: unusually broad permitted analytical use, but third-party rights remain a blocker

The Terms of Service last updated 15 November 2026 expressly permit lawful data obtained through the service to be downloaded, stored, processed, combined, transformed and analyzed for commercial purposes, including third-party AI/LLM use and training/testing/evaluation of statistical or ML models. Original derived analyses/models/outputs may be commercially exploited and lawfully downloaded files retained after subscription expiry. Raw CSV/database redistribution, substantial reproduction and substitute data services are prohibited.

Important limitations:
- The Terms explicitly say nothing transfers third-party IP rights that TennisData.App does not own or license to sublicense.
- The service relies on external sports-data providers and may be interrupted or discontinued if a provider restricts access.
- Data may be missing, delayed, incomplete or corrected; it is not a live-scoring provider and no complete coverage guarantee is given.
- API access is separate from the website membership; API calls are rate-limited and some data is not live.
- The public terms do not explicitly settle whether raw API records may be disclosed to an independent QC contractor/provider, or the exact third-party source rights for every tour/event/field.

Status: a serious rights-capable tennis candidate for internal model/backtest use, subject to a written field-level upstream and third-party rights schedule, and explicit QC comparison/audit permission. No account or free credits were activated.

### Retrosheet: permissive historical MLB use with attribution

Retrosheet expressly permits any desired use of its information, including commercial products and transfers, provided a specified prominent attribution statement is included. It disclaims accuracy guarantees and notes data may be corrected as additional information is received. This is a strong public-use permission for historical MLB QC, but historical/season/field coverage and source provenance must still be mapped. It is not a live feed and cannot substitute for current MLB lineup, injury or odds snapshots.

### Statorium: narrow public terms; API/model rights not established

Statorium's Terms of Use say purchased data/news feeds are licensed to one domain/mobile app unless otherwise agreed; API tokens cannot be shared; data cannot be resold or redistributed without approval. The terms do not expressly grant Match-Factor's model training, backtesting, betting decision-support, QC comparison/audit retention or post-termination raw-data retention rights. KHL remains a technical candidate only until the specific API contract clarifies these rights and its upstream/correction lineage.

### MySportsFeeds: technically interesting independent collection, but current public legal terms are not enough

MySportsFeeds' FAQ describes itself as its own data source, using subscriber crowdsourced suggestions reviewed by moderators and its own data-entry staff; it says live stats are derived from play-by-play entered by staff and subscribers and reconciled. This is evidence of a distinct collection workflow and makes it a plausible technical QC candidate for NHL/NBA/NFL/MLB, subject to per-sport field provenance.

However, its public Terms of Website Use are not a clear API commercial licence. They limit printed/downloaded site material to personal use, prohibit using site content in direct competition with MySportsFeeds, and provide for return/destruction of copies following breach. Its registration page describes free current-season access as non-commercial. A separate written API agreement is required to establish commercial model use, storage, QC comparisons, retention and whether Match-Factor is permitted as a competing analytics product. Do not approve it based only on the FAQ's independent collection claim.

### Updated candidate rights disposition

- **CFBD / NCAA:** strongest explicit public commercial/model/backtest and post-termination retention terms; source provenance and QC details remain to be verified.
- **TennisData.App / tennis:** broad explicit analytical/model-training and derived-output rights; third-party source rights and QC disclosure remain unresolved.
- **Retrosheet / historical MLB:** explicit commercial-use permission with mandatory attribution; historical scope and field lineage still need mapping.
- **SportsDataIO / multiple sports:** strong rights-capable commercial license path; exact contract must cover feed/competition, QC, retention and upstream mapping.
- **MySportsFeeds / NHL-NBA-NFL-MLB:** possible independently collected control; current public website terms do not establish commercial API rights.
- **Statorium / KHL:** one-domain license and no redistribution without approval; model/QC/retention rights unresolved.
- **Sportradar ATP / tennis:** official-data addendum may restrict cross-source collation, QC sharing and post-termination retention for the covered products.
- **FIVB VIS / volleyball:** public technical access only; no commercial/model/QC licence established.
- **Goalserve / multi-sport:** current public terms do not establish the required API/model/QC/retention rights.

No candidate is approved solely by these public terms. All roles remain conditional pending source lineage and the actual API/product licence.
