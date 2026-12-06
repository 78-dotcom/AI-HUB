# Commercial data acquisition audit — 2026-12-05

## Scope and decision

This is a metadata, coverage, license and provenance audit for newly identified commercial-use candidates. It does **not** approve any source for ingestion. No datasets were downloaded, no API keys/accounts were created, and no paid plan or trial was started.

The Match-Factor commercial-use policy remains unchanged:
- one qualified primary source for model features;
- one independent control resource for scoped QC, not a second feature feed;
- independence must be established at field/event/correction-lineage level, not inferred from different vendor or product names;
- no ingest until rights, source lineage, required field coverage, point-in-time behavior and QC path are accepted.

## SportsDataHQ season packs — high-priority candidate, not approved

SportsDataHQ's public page offers free last-completed-season CSV packs and expressly says the files may be used in models and commercial products with attribution, but the files themselves may not be republished. Dataset-specific license files on Hugging Face repeat permission for commercial use and model training/testing.

| Direction | Pack | Advertised contents | Size |
|---|---|---|---:|
| NHL / hockey | PuckAPI 2025-26 | NHL, AHL, ECHL, PWHL and junior hockey; games, goalies, skaters, standings | 32 files; 13,591 rows |
| NFL + NCAA football | EndzoneAPI 2025 | games, players, QB EPA, ratings, standings, team EPA | 9 files; 15,628 rows |
| NBA | DunkAPI 2025-26 | NBA, WNBA, NBL, men's and women's college basketball; games, players, standings, teams, xpts | 22 files; 35,819 rows |
| MLB | FastballAPI 2026 | MLB and college baseball; batting, games, pitching, standings, teams | 10 files; 18,337 rows |
| Major football | StrikerAPI 2025 / 2025-26 | 17 leagues/cups; games, players, standings, teams | 72 files; 18,755 rows |
| Tennis | AcesAPI 2025 | ATP/WTA matches, players, rankings, tournaments | 8 files; 11,075 rows |

### License findings

The pack-specific licenses permit:
- use in personal, research **or commercial** projects;
- training and testing models;
- publishing charts, findings and products built on the data, with the named API attribution.

They prohibit:
- sharing, selling or publishing the files themselves;
- publishing a dataset/feed/API containing a copy of most of the pack's contents.

The packs are provided as-is, with no warranty; provider says it corrects records when source data changes, but each sample pack is not updated.

### Provenance and technical caveats

- All six API brands are products of SportsDataHQ / OWSH Unlimited LLC. They are **one provider family**, not six independent sources and cannot serve as mutual QC controls.
- The EndzoneAPI license explicitly says parts of its sample are adapted from nflverse under CC BY 4.0. Those fields share nflverse lineage and cannot be treated as independent QC against nflverse.
- The PuckAPI landing page groups coverage as NHL, AHL, ECHL, PWHL and junior hockey; the Hugging Face dataset card resolves this as eight competition filesets: NHL, AHL, ECHL, PWHL, OHL, QMJHL, USHL and WHL. It contains four table types: `games` (date, teams, score, venue), `goalies` (season aggregates), `skaters` (season aggregates) and `standings`. The dataset viewer shows game dates from 17 Sep 2025 to 19 Jun 2026. There are no per-match goalie/skater stat lines in the pack's documented tables, so it cannot supply the required last-20 individual game logs.
- PuckAPI pack is NHL/other hockey, not KHL. No KHL pack is advertised.
- The free season packs contain games with scores, standings, player season totals and provider ratings. They are **not per-game player-stat logs**: by themselves they cannot satisfy our requirement to build each participant's last 20 individual matches with game-level player/team performance. They are useful only as season-level context/baseline until API-level game logs and per-match stats are separately qualified.
- Packs are season-level result/stat snapshots, not demonstrated historical pregame snapshots. They do not establish lineup/injury/goalie availability as-of a prior forecast time, nor immutable prior revisions. Do not use them to reconstruct historical pre-match state.
- SportsDataHQ's currently documented one-key API covers nine sports: hockey, American football, basketball, baseball, soccer, tennis, golf, UFC and cricket. It does not list volleyball, and the advertised PuckAPI pack's competitions do not include KHL. Therefore it is not an eight-direction single-provider solution for Match-Factor.
- The sample-pack pages advertise current/older seasons, play-by-play, lineups and odds through their APIs, but this requires separate field-level review and exact API terms. Odds are described as information only.
- Public materials reviewed do not identify upstream owner/collector/correction authority for each sport and field. A generic statement that the provider is independent of leagues is not an upstream source map.

### Disposition

**Rights-capable sample candidate** for NHL, NBA, MLB, NFL/CFB, major football and ATP/WTA baseline data, subject to attribution and no raw-pack redistribution. **Not yet approved** for ingestion or model training until upstream rights/lineage, point-in-time limitations, field schemas and permitted retention are verified. Not an independent control source.

References:
- https://sportsdatahq.com/data
- https://sportsdatahq.com/data/puckapi
- https://sportsdatahq.com/data/endzoneapi
- https://sportsdatahq.com/data/dunkapi
- https://sportsdatahq.com/data/fastballapi
- https://sportsdatahq.com/data/strikerapi
- https://sportsdatahq.com/data/acesapi
- https://huggingface.co/datasets/sportsdatahq/hockey-nhl-ahl-junior-2025-26/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/football-nfl-ncaaf-2025/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/basketball-nba-wnba-ncaa-2025-26/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/baseball-mlb-ncaa-2026/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/soccer-football-leagues-2025/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/tennis-atp-wta-2025/blob/main/DATA-LICENSE.md
- https://sportsdatahq.com/docs

## VolleyballAPI — strong technical coverage, material contractual restriction

Public documentation advertises:
- 525,000+ indoor and beach matches;
- indoor history since 2001, beach internationals since 2005;
- 13.5M+ rally records since 2019;
- player figures since 2009;
- stable match/team/player/competition IDs;
- set scores, rally-by-rally points, lineups, player statistics and bulk export.

The public pricing page says commercial use is available on paid plans (Archive $39/month; Complete $79/month). The free plan is not commercially licensed and only exposes today/yesterday.

The Terms of Service (10 October 2026) materially limit use:
- API data may be used in one's own work, apps and sites and shown to users;
- raw data may not be resold, redistributed or republished;
- bulk downloading to rebuild the provider's database or to build a competing product is prohibited, including bulk export on Complete;
- terms do not expressly settle long-term raw-data retention for a model corpus, predictive model training/evaluation, betting decision-support, or sharing data with a separate QC provider;
- provider states it is not affiliated with any federation or tour; source lineage and upstream rights by field/event are not publicly documented.

### Disposition

**High-priority volleyball API candidate for a narrowly scoped paid evaluation**, not approved for corpus ingestion or bulk export. Before any purchase, obtain written clarification that Match-Factor's specific commercial prediction/analytics use, model training/backtesting, permitted internal caching/retention, and independent QC comparisons are allowed and do not constitute a competing product or prohibited database rebuild. No account, key, trial or payment initiated.

References:
- https://volleyballapi.com/
- https://volleyballapi.com/coverage
- https://volleyballapi.com/documentation
- https://volleyballapi.com/terms

## SportStatsAPI — cross-sport commercial candidate, not approved

### Contract and rights gate

The public terms state that paid-plan customers may display data in commercial products, build predictions/statistical models/AI-assisted applications, and keep historical factual records without a fixed deletion deadline, subject to law and third-party rights. Raw API feeds/answers may not be resold or redistributed; building a substantially equivalent sports-data API/database product is prohibited.

Material caveat: the terms page says “Published 11 November 2026” but also says that this is a “version of 11 December 2026” and that it applies to new accounts at signup. 11 December is future relative to this audit date (5 December 2026). The applicable contract version is therefore unresolved and must be confirmed before account creation or use.

More importantly, SportStatsAPI says it aggregates public sources, openly licensed datasets and commercial providers; commercial supplier identities and agreements are confidential; a standard plan does not include supplier agreements or sublicence certificates; and the provider grants only rights it actually has. Its terms do not establish that every league/field is commercially sublicensed. The API does, however, document a useful per-answer source mechanism:
- box-score/event responses expose `source_name`;
- `meta.sources` lists source name, licence and required attribution;
- a `licensed_only` plan is documented to reject a box score from a source not licensed for commercial use (`403 SOURCE_NOT_LICENSED`).

This is a valuable technical safeguard, but it does not replace a field-level upstream owner/collector/correction map or a written confirmation that the selected paid plan covers Match-Factor's model training, backtesting, betting decision-support and QC comparison/retention. The terms also do not clearly settle disclosure of raw records to a separate independent QC provider.

### Sport-by-sport coverage from current public documentation

| Match-Factor direction | Advertised technical coverage | Important limitations / point-in-time findings |
|---|---|---|
| NHL | Box scores with skater/goalie lines; shots, hits, blocks, faceoffs, time on ice; event/play-by-play; injury reports with change history; odds add-on. | Coverage table says NHL box scores and play-by-play since Jan 2025, while the general API describes rich NHL play events. Event snapshots are read about every 2 minutes, but revision history starts only with release of the events endpoint; no pre-release history. `supplier_change` does not say whether a change is an official correction. Injury snapshots are read twice daily, but the public docs do not establish historical as-of reconstruction before collection. |
| NBA | Box scores, player/team stats and play-by-play; injury endpoint; historical match lists and odds add-on. | The event/revision history endpoint is documented for basketball, but only from its release; no historical pre-release snapshots. Need confirm exact NBA history depth, injury change retention and upstream feed/correction path. |
| KHL | Match history and paid box scores are advertised. Hockey coverage table lists KHL history from 22 Aug 2016 and box scores since Apr 2026. | The same provider's KHL landing page says history begins 5 Sep 2026 and its general hockey page describes plays, while the per-league coverage table says KHL has **no play-by-play**. Treat the per-league table as the conservative specification until provider resolves the contradictions. No KHL injury feed documented. |
| Major football | Fixtures/results, league tables, player/team season and match stats, lineups/squads, suspensions, and odds add-on across supported competitions. | Need competition-by-competition coverage and source/licence checks. Current team/squad/coach fields are refreshed feeds, not proof of historical pre-match snapshots. The public docs do not establish a universal point-in-time history for lineups/injuries. |
| Tennis | ATP/WTA/Challenger/ITF competitions; singles/doubles scores, draws, rankings, surface; match stats and point-by-point for top matches. | The tennis matches page lists history from 2016 for ATP/WTA/Challenger/ITF, but box scores and point-by-point only since Oct 2026. Most Challenger/ITF matches have scores only; stats/PBP are for top matches. Thus not a full historical 20-match deep-stat feed for every player/tour. Some coverage pages differ on live status; Challenger live has been marked “expected, not seen live yet” in the coverage table. |
| NFL + NCAA football | Team/player box-score statistics and play-by-play for NFL and NCAA FBS; source metadata includes nflverse (CC BY 4.0) for NFL boxes and NCAA gap fills / official league sources. | NFLverse is an explicit upstream lineage and cannot be treated as independent QC against nflverse. NCAA source/licence may vary; docs explicitly identify NCAA.com terms as non-commercial for some rankings and say `licensed_only` blocks unlicensed source records. Each competition/field must be checked via `meta.sources`. |
| Volleyball | 373–374 leagues listed, 291 with live scores. Paid box-score stats for a subset of 27 leagues; player and team DataVolley statistics include serve, reception, attack, block, libero, coach and set-by-set court positions. | No play-by-play/rally-by-rally feed is documented. Box scores are only for listed top leagues, finished matches, generally about 3 hours after start, and appear in the coverage table only since Oct 2026. The documentation identifies federation official DataVolley statistics, so this is not automatically independent from FIVB/federation/official scorer pipelines. |
| MLB | Box scores, batting/pitching and play-by-play; historical past-game play records from Retrosheet are explicitly identified; current licensed feed for other matches. | Retrosheet past MLB play records must be tagged as Retrosheet lineage and retain its required notice; they cannot be treated as independent QC against Retrosheet. Event revision history for those imported historical plays is absent, and first-seen time is import time, not match time. |

### Point-in-time and correction model

The API OpenAPI description provides unusually useful technical detail:
- NBA, NHL, MLB and NFL/NCAA FBS event snapshots are read about every two minutes while the league has a game on.
- Event history is ordered by change time and records inserts, revisions, removals and returns. But history starts only with the release of that endpoint; it cannot recreate pre-release snapshots.
- Match state history records changes to status, score and period scores. `supplier_change` means the data source changed a value; it does not establish that the change was an official league correction.
- Historical MLB 2025 plays imported from Retrosheet have import-time `first_seen_at`, not event-time snapshots, and no event revisions/state changes.
- Odds history is available as observed price changes, with both bookmaker change time and provider observation time; after 30 days only main markets/main lines are retained. Odds are a separate add-on.
- Volleyball box scores are collected after matches and are not a pre-match snapshot. Tennis match stats/PBP coverage is restricted to top matches and began in Oct 2026.

### Disposition

**Advance to written provider qualification and a controlled, no-cost technical sample only if the user later authorizes account creation. Do not approve or ingest now.** For any evaluation, require:
1. confirmation of the applicable terms version and a paid-plan schedule expressly covering commercial model training/backtesting, betting analytics/decision-support, internal historical retention, QC comparison and audit retention;
2. a `licensed_only` plan and per-record `meta.sources` / `source_name` capture, preserving licence and attribution exactly;
3. a source/collector/upstream-owner/correction map by sport, competition and field, including whether final values converge on official league correction feeds;
4. written confirmation of what may be shared with an independent QC provider and whether QC results/raw comparison records may be retained;
5. exact KHL box-score/play coverage clarification, tennis event coverage and volleyball league-by-league player-stat coverage;
6. an observed sample test of 20 completed matches per participant, field completeness, player identity linking, missing/null semantics, revisions and timestamps before any provider is qualified.

Do not treat SportStatsAPI as independent from Goalserve, Statorium, official league/federation feeds, nflverse or Retrosheet until field-level lineage is demonstrated. No account, key, trial, payment or provider contact has been initiated.

References:
- https://sportstatsapi.com/legal/terms/
- https://sportstatsapi.com/hockey-api/
- https://sportstatsapi.com/docs/coverage/hockey/
- https://sportstatsapi.com/docs/openapi.json
- https://sportstatsapi.com/coverage/hockey/russia/khl/
- https://sportstatsapi.com/tennis-api/
- https://sportstatsapi.com/docs/coverage/tennis/
- https://sportstatsapi.com/docs/api/tennis-matches/
- https://sportstatsapi.com/docs/api/tennis-matches-id-play-by-play/
- https://sportstatsapi.com/docs/coverage/volleyball/
- https://sportstatsapi.com/docs/api/volleyball-matches-id-stats/
- https://sportstatsapi.com/docs/api/volleyball-matches/
- https://sportstatsapi.com/developers/compare-sports-data-apis/
- https://www.khl.ru/documents/KHL_legal_regulations_2021_eng.pdf
- https://video.khl.ru/page/agreement/

## Current acquisition status

- Research and metadata audit only.
- No sample pack downloaded or imported.
- No API account/key/trial/subscription/payment/vendor contact.
- No source approved as primary or control.
- No Supabase migration, production ingest, deployment or merge.
- PR #52 remains Draft and unmerged.


## Follow-up: match-level data and rights gate (5 December 2026)

### VolleyballAPI — technically strong, legally not qualified

Public coverage and endpoint documentation materially improve the technical assessment:
- The player-match endpoint exposes per-player points, break points, serve, reception, attack and block from the official match sheet. Archive/Complete plans advertise access to every season since 2001.
- The public coverage dashboard reports 525,603 indoor/beach matches across 16,986 competitions, with 13.4 million rallies across 84,117 matches since 2019. Player figures and rally coverage are materially sparser than the overall match index and must be tested by league and season.
- This could support the volleyball last-20-match feature set for selected leagues, but the aggregate database totals do not establish that any particular participant has 20 complete, stat-rich matches.

Rights gate:
- Terms (last updated 10 Oct 2026) permit use in one's own work/apps/sites and display to own users, but prohibit bulk downloading to rebuild the provider database and building a competing product.
- The terms do not expressly grant the specific rights Match-Factor requires for bulk historical corpus construction, model training/backtesting, betting decision-support, independent QC sharing and audit retention.
- No field-level upstream collector/official-scorer map or correction/revision history has been established.
- Disposition: **not approved for primary or control; do not download/archive bulk data or create an account.** Seek written clarification and a narrowly scoped lawful sample only if the user later authorizes provider contact/account creation.

References:
- https://volleyballapi.com/coverage
- https://volleyballapi.com/documentation/match-players
- https://volleyballapi.com/terms

### Live Tennis API — strong historical depth, commercial contract unresolved

Technical findings:
- The public coverage index lists completed-match records from 1 Jan 2023 to 13 Nov 2026 across ATP, WTA, Challenger, WTA 125, ITF men/women and doubles. It explicitly warns that match counts do not measure point-data coverage.
- The API reference describes historical point-by-point tapes from Jan 2023 and a reconstructed 2013–2022 archive; plans differ by individual reads vs bulk archive access. Reconstructed rows must remain distinct from observed live rows because reconstructed rows have no original event timestamp.
- Its academic dataset (173,571 completed matches in the published snapshot, 98.2% with point-level score sequence) is explicitly free for non-commercial academic research only. It is not usable for this commercial project under that grant.
- Public API pages direct commercial users to confirm field/date-range and commercial-use requirements with the provider before selecting a paid plan. No sufficiently explicit public commercial licence was found for Match-Factor's internal bulk retention, model training/backtesting, betting decision-support, independent QC sharing and audit retention.

Disposition: **advance as a high-priority tennis technical candidate, but not approved and no academic dataset may be used.** Before any account/key or paid plan, require written commercial schedule, source/collector and correction lineage by tour/field, retention rights, QC-sharing permission, and observed-vs-reconstructed semantics. Do not treat reconstructed historical tapes as point-in-time pre-match evidence.

References:
- https://livetennisapi.com/tennis-api-coverage
- https://docs.livetennisapi.com/reference.html
- https://livetennisapi.com/data/academic
- https://livetennisapi.com/tennis-live-data-api

### SportsDataIO — remains the leading North American match-level primary candidate, with a decisive PIT limitation

- Its public commercial licensing FAQ explicitly says a commercial agreement can permit ingestion/storage and use in statistical/ML models, projections, ratings and derived analytics; betting analytics/decision-support must be specified in the exact use case/feed schedule. Pricing is quote-based.
- Historical coverage is not retroactively reconstructed: the archive is what the provider captured live. It retains the latest corrected version, not prior revisions, correction trails or arbitrary as-of snapshots. League-driven stat corrections can occur after a game is closed.
- Historical injury status is only a game-start snapshot; between-game practice/status changes are not preserved. Depth charts are current-state only.
- Consequently, SportsDataIO may support final-stat last-20 match features, but its archive alone cannot support leakage-safe reconstruction of all pre-match injury/lineup/depth information for old matches. Those features need our own prospective timestamped snapshots or a separately qualified historical source.
- Its final stats follow league scorer decisions and league revisions. A second vendor that also adopts the same final league corrections is not independent QC for those corrected fields merely because the vendor brand differs.

Disposition: **keep as first commercial lead for NHL/NBA/NFL/MLB, not approved.** Contract must explicitly cover model/backtest and betting decision-support, internal retention, derived commercial outputs, QC comparison/audit retention and post-termination handling. Require feed-by-feed lineage, correction metadata, exact historical field coverage and a prospective snapshot plan. No sales contact or account was initiated.

References:
- https://sportsdata.io/help/data-rights-and-licensing-questions
- https://sportsdata.io/help/historical-data-integration-guide
- https://sportsdata.io/help/stat-corrections-faq
- https://sportsdata.io/pricing

### Updated decision matrix

| Direction | Technical lead at this stage | Main blocker | Status |
|---|---|---|---|
| NHL / NBA / NFL / MLB | SportsDataIO; compare with Sportradar only after field-level lineage | Commercial schedule + archive has no historical PIT revisions; official final corrections may converge | Candidate only |
| KHL | Goalserve / SportStatsAPI / Statorium remain under comparison | rights and field-level upstream lineage unresolved; SportStatsAPI public KHL depth conflicts across pages | Candidate only |
| Major football | Continue league-by-league vendor qualification | Need match-level player stats, historical lineup/injury snapshots and exact rights | Open |
| Tennis | Live Tennis API; Sportradar tier schedule; TennisData.App | Live Tennis commercial rights/source lineage unresolved; academic dataset is non-commercial; coverage varies by match | Candidate only |
| Volleyball | VolleyballAPI | bulk database reconstruction/competing-product restriction; no express Match-Factor model/QC grant | Not approved |
| NCAA football | CollegeFootballData | rights-capable public terms, but upstream lineage/PIT and separate QC raw-data sharing unresolved | Candidate only |

### Operational rule reinforced

No provider has been promoted to primary/control. Do not download bulk packs, activate free academic/non-commercial grants, create accounts or API keys, start trials, pay, contact vendors, import data, or alter Supabase until explicitly authorized. Public documentation research only. For every candidate, preserve a strict separation between:
1. technical coverage (what fields and how many matches exist);
2. contractual rights (what Match-Factor may store, train, commercialize and share for QC);
3. lineage (who first collected each field and who can correct it);
4. point-in-time reproducibility (what was knowable at the prediction cutoff).

A source passes only when all four are demonstrated for the specific sport/competition/field.


## Follow-up: football and American-football feed depth (5 December 2026)

### FootballAPI.net — useful historical match-level technical candidate, rights not cleared

The public API documentation describes individual match statistics including player minutes, ratings, goals/assists, shots, passing, tackles, interceptions, clearances, duels, dribbles, fouls/cards and goalkeeper fields; match lineups, bench and substitutions; team statistics; and injury/suspension endpoints. A historical-statistics endpoint returns player/team statistics for completed matches by competition and date.

Important constraints:
- The provider says archive depth varies by competition and is not certified; examples do not establish coverage for a given league, season or account.
- Field documentation is not a guarantee that every competition/match has every field; null/missing must not be interpreted as zero.
- Historical endpoint guidance recommends building and retaining our own archive, but that is a technical instruction, not a licence grant.
- The reviewed docs do not establish a commercial licence for Match-Factor's model training/backtesting, betting decision-support, long-term retention, or independent QC sharing; upstream collectors and correction lineage by field are also not mapped.

Disposition: **technical candidate only, not approved.** Require the actual subscription schedule and written rights confirmation plus league/season/field coverage matrix, lineage, corrections and QC-sharing permission before account/key or sample access.

References:
- https://footballapi.net/docs
- https://footballapi.net/services/football-historical-statistics-api

### NFLMeta — exclude for Match-Factor's historical model corpus absent separate written permission

The current commercial-use guide expressly distinguishes inference from training:
- Paid plans permit commercial product use and selected API responses as inference-time context.
- Standard terms do not permit model training/fine-tuning, large-scale ingestion that reconstructs its database, or creation of a competing dataset/model; those require separate written permission.
- Its documented sources include nflverse for historical data and ESPN for live scores/schedules. These are source-specific lineages, not an independent control against nflverse or ESPN.
- The terms do not grant rights beyond those the provider holds in third-party material.

Disposition: **not a primary or control candidate for the current model-training corpus under standard terms.** Reconsider only if written permission explicitly grants the prohibited uses and source-specific rights.

References:
- https://nflmeta.org/api-docs/commercial-use
- https://openpigskinapi.com/terms

### Sportradar NFL — technically mature historical feed, official-lineage caveat remains

Sportradar's NFL historical documentation states that regular season and postseason coverage reaches 2000, with preseason from 2015. Game statistics, box scores, rosters and play-by-play are accessible by historical game IDs; weekly depth charts and injury reports are also available. The provider documents that 2000–2020 seasons were sourced partly directly from the NFL, while data from 2021 onward is collected by Sportradar operators. Past-season statistics can change, and a Daily Change Log lists entities updated on past league days.

This is a strong technical lead for NFL game-level history, but:
- historical changes are not necessarily full immutable prior-value snapshots; the documented change log identifies changed entities, and the precise as-of reconstruction capability must be tested;
- pre-2021 source lineage differs from post-2021 and must be preserved by season;
- official NFL-source overlap means an alternative feed sharing NFL official corrections cannot automatically be called independent QC;
- no exact Match-Factor commercial schedule was qualified in this pass.

Disposition: **technical candidate only; no trial/account.** Require feed-level commercial rights, model/backtest and betting use, QC-sharing/audit retention, source lineage by season/field, and correction/as-of semantics.

Reference:
- https://developer.sportradar.com/football/docs/nfl-ig-historical-data


## Follow-up: unified sports APIs and independent collection candidates (5 December 2026)

### SportsAPI (sportsapi.app; 456MEDYA LTD) — broad technical candidate, rights/lineage not qualified

This is a distinct company/product from SportAPI.ai and sportapidata.com; do not merge their terms or source lineage.

Technical findings from its public API docs:
- The catalog advertises 24–25 sports and 9,662 leagues; coverage is calculated from indexed data, not a guarantee of statistical depth. Public coverage docs explicitly warn that scores/tables extend further back than lineups and statistics.
- Endpoints include match fixtures, lineups, statistics, events, play-by-play, team/player fixtures, player statistics, tennis point-by-point, volleyball point sequence, and American-football drives.
- Its player last-12-month endpoint (Pro+) returns match-by-match player rating, minutes, goals, assists, xG, bench/missed/injury/transfer events for football and ice hockey where source data exists. The endpoint is not universal across all sports.
- The API schema documents many sport-specific event and statistic types. This is a credible technical lead for selected football/hockey/tennis/volleyball match features, but actual field depth must be sampled by league and participant; headline league/fixture totals do not prove 20 complete participant matches.

Terms dated 3 Dec 2026:
- Free plan is explicitly non-commercial; paid plan required for commercial/production use.
- Customer may use data in its own website/app/service and store fetched data in its own database to run that product.
- Raw data may not be redistributed, resold, sublicensed or provided to others as a feed, API, dataset or bulk export.
- Data is third-party sourced, can be late/incomplete/wrong and corrected afterwards.
- After account termination, customer may retain fetched data in its own product, subject to continuing redistribution restrictions.
- The terms do not expressly mention model training/backtesting, betting decision-support, independent QC sharing or retention of raw comparison evidence. No per-field upstream owner/collector/correction map was found in the reviewed public docs.

Disposition: **advance to candidate list only; not approved.** Require written confirmation that commercial predictive analytics/model training/backtesting and betting decision-support are within paid-plan rights; determine whether independent QC can receive the necessary records or only derived comparison outcomes; obtain source/collector/official correction lineage by sport, competition and field; verify historical revision/as-of behavior and per-participant last-20 coverage. Do not create an account/key or download data.

References:
- https://sportsapi.app/terms
- https://sportsapi.app/docs/catalog/sports-coverage
- https://sportsapi.app/docs/reference
- https://sportsapi.app/docs/players/last-year

### SportAPI (sportapidata.com) — multi-sport enterprise aggregator, not an independent control

This is a separate product from SportsAPI (sportsapi.app). Public compliance documentation identifies upstream sources as official league feeds (where licensed), Sportradar, Genius Sports, IMG, Second Spectrum and a licensed-publisher news pipeline.

The public licensing model distinguishes:
- Standard tier: scores, stats, schedules and news for editorial/fantasy/analytics/consumer apps.
- Betting tier: odds, props and settlement-grade data, requiring compliance review and jurisdiction/use-case details; public docs say it is intended for regulated operators and require sportsbook licence evidence or a B2B-only use case.
- Tracking tier: Second Spectrum / Next Gen Stats style feeds under bespoke enterprise terms; per-game tracking requires review and has redistribution/competitive-product restrictions.

Technical endpoint index includes NBA box scores/PBP/injuries/odds; NFL drives/PBP/depth charts/injuries/props; MLB pitch-by-pitch/box scores/lineups/Statcast; NHL shift charts/PBP/advanced stats/lines; and soccer events/lineups. This is broad technical coverage, but a product endpoint index is not proof of historical completeness or exact last-20 per-participant fields.

Disposition: **not an independent QC candidate against Sportradar, Genius Sports or official league feeds for overlapping fields.** It may be a commercial primary candidate for selected leagues only after the actual contract identifies the upstream source per field, permitted model/backtest and betting use, retention, correction lineage and independent-QC rights. The public betting-tier requirements may be a material mismatch for a commercial analytics/picks product that is not itself a licensed sportsbook or B2B sportsbook supplier; obtain written applicability before considering it further.

References:
- https://www.sportapidata.com/docs/concepts/compliance
- https://www.sportapidata.com/docs
- https://www.sportapidata.com/coverage

### SportsLeader Data (WalrusQuant) — ESPN-derived open archive, useful for engineering only

Public repository publishes Parquet game, player, team and roster datasets for MLB, NBA, NFL, NHL, college football and men's college basketball, rebuilt nightly for current seasons. Its coverage notes:
- NFL from 1999;
- NBA from 1993–94;
- NHL from 1993–94 (excluding the 2004–05 lockout season);
- MLB from 2003;
- CFB from 2021;
- CBB from 2020–21.
The README identifies ESPN event/team/player IDs and describes the data as ESPN player-box-derived.

Disposition:
- Technically useful for schema prototyping, player/team identity reconciliation and pipeline tests.
- Not independent QC against ESPN-derived data or vendors using ESPN as an upstream source.
- Public repository metadata reviewed here does not establish a sufficiently clear commercial licence for the compiled dataset, model-training permission, immutable point-in-time versions, or rights to retain and share raw records for QC.
- **Do not ingest into the commercial corpus or use in backtests until licence and source rights are cleared.** It is not a production source.

Reference:
- https://github.com/WalrusQuant/sportsleader-data

### Opta / Stats Perform — premium football primary candidate; potential independent collection path, contract needed

Stats Perform describes Opta as a proprietary collection system using expert analysts, computer vision and automation; its public materials advertise live and deep historical match/player data, play-by-play and detailed metrics across hundreds of thousands of games and 20+ sports. It markets data to sportsbooks and prediction products. This makes Opta a serious football technical/primary candidate and a potentially distinct collection path from generic league API aggregators.

However:
- Public marketing and FAQs do not constitute a Match-Factor licence schedule.
- Exact league/season/field availability, model training/backtesting, commercial derived outputs, betting decision-support, internal raw retention, independent QC sharing, post-termination retention and correction history require written contractual confirmation.
- Do not assume Opta is independent for every field: official competition feeds, event correction and licensed source overlaps must be mapped at field/event/correction-state level.
- High-end enterprise pricing and product-specific licensing are likely material; no quote or contact requested.

Disposition: **high-priority football primary candidate for a future contract qualification, not approved.** Ask for a written matrix of competitions and fields for last-20 player/team match logs, historic lineup/availability snapshots, data capture and correction lineage, and explicit Match-Factor rights.

References:
- https://www.statsperform.com/products/opta-data/
- https://www.statsperform.com/faqs/stats-perform-faqs-opta-brand-data-products/
- https://www.statsperform.com/insights/how-much-does-sport-data-cost/

### Revised candidate roles

| Candidate | Possible role | Cannot be treated as independent from | Current gate |
|---|---|---|---|
| SportsAPI (sportsapi.app) | Selected-sport primary candidate | Unknown until upstream field map is disclosed | Paid-plan rights, model/QC scope, provenance, PIT and 20-match completeness |
| SportAPI (sportapidata.com) | Selected-league primary candidate | Sportradar, Genius Sports, official leagues, Second Spectrum on overlapping fields | Betting-tier eligibility, upstream field map, contract and PIT |
| SportsLeader Data | Engineering fixture only | ESPN and ESPN-derived feeds | Commercial rights and immutable revision evidence absent |
| Opta / Stats Perform | Premium football primary candidate | Any shared official/league feed or licensed source at field level | Exact licence, coverage, provenance, correction and retention schedule |
| SportsDataIO | North American primary candidate | Official league correction path for final stats; exact overlap to map | Historical PIT limitation remains |

### QC rule for aggregated APIs

An aggregator's internal source list is useful but not sufficient. For a control audit, the candidate must identify the actual upstream owner/collector for the specific audited field and event, including correction authority and whether the same official correction later overwrote both feeds. If the aggregator cannot disclose this at a level sufficient to establish independence, mark the field `lineage_unknown`; do not count it as an independent control. Different brands, separate API keys, different endpoint names, or different polling intervals are not evidence of independence.

### Acquisition state

No account/key/trial/payment, provider contact, bulk export, data download/import, source promotion, Supabase migration or deployment occurred during this follow-up.
