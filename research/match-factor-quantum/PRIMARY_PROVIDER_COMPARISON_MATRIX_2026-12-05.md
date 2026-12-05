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
