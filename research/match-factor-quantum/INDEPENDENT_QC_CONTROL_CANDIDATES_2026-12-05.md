# Independent QC control candidates — 2026-12-05

## Purpose

This matrix follows the new Primary Source + Independent Control architecture. A control provider is used for scoped, periodic QC audits, not automatically as a model feature source. It must still be genuinely independent of the primary feed's upstream for the audited fields, and its own terms must permit the QC comparison and retention of audit evidence.

No provider in this matrix is approved. Candidate status is not permission to collect data. The separate SportsDataIO qualification memo records its feed-depth gaps; do not treat it as a complete eight-sport deep-feed provider.

## Candidate matrix

| Direction | Control candidates from current evidence | Useful QC scope | Main unresolved gate |
|---|---|---|---|
| NHL | MySportsFeeds; potentially official NHL/partner feeds only under an appropriate licence | Game identity, final score, lineup/injury status, selected box-score fields | MySportsFeeds says it is its own source, crowd-sourced and staff-reconciled, but API-specific commercial/model/QC rights are not established by its public website terms. Need exact API agreement and feed provenance. |
| NBA | MySportsFeeds; Goalserve only if its NBA upstream map proves distinct | Game identity, final score, starters, box score and player stats | MySportsFeeds ownership claim is promising but API rights are unresolved; Goalserve is an aggregator with mixed upstreams. SportsDataIO's NBA upstream must be disclosed before independence can be evaluated. |
| KHL | Statorium | Fixtures, final/period scores, lineups, player/team stats, goalie fields where available | Statorium describes its own scouting collection, but terms do not expressly grant Match-Factor model training, betting predictions, derived commercial outputs or post-termination retention. One-domain/app licence and redistribution restrictions require review. |
| Major football | OpenFootball; potentially Statorium for named competitions | Historical fixtures/results and final scores; competition-specific player/team facts only if field coverage exists | OpenFootball's CC0 declaration is a promising reuse basis, but row-level source lineage and point-in-time snapshots are limited. SportsDataIO upstream must be mapped. OpenLigaDB must not be used for betting-oriented automated collection absent explicit permission; its API terms raise a material-use restriction. |
| Tennis | Sportradar ATP; TennisData.App as an alternative candidate | ATP event identity/results/statistics; event-specific scope only | Sportradar's ATP collection evidence is useful but public terms do not clear all Match-Factor model/betting uses. TennisData.App permits commercial model use in its terms, but event/field-level upstream sources and third-party rights are not transparent. Do not infer ATP terms cover WTA/Challenger/ITF. |
| NFL | MySportsFeeds; nflverse feed-by-feed | Game identity, final score, play-by-play/selected stat groups | MySportsFeeds says it independently collects/reconciles plays but API rights need confirmation. nflverse data licences and upstream lineage vary by feed; each dataset's own README/license/source map controls. |
| NCAA Football | CollegeFootballData (CFBD) | Schedule/results, play-by-play, team/player stats and game facts where coverage is present | CFBD's terms effective 2026-08-12 expressly permit commercial use, private caching/storage, backtesting, feature engineering, model training and commercial derived outputs, and retention of collected API data after termination. But CFBD does not guarantee any field's source, completeness, correction cadence or SLA; source independence from SportsDataIO must be demonstrated. |
| Volleyball | Statorium; Genius Sports for NCAA competitions; FIVB VIS only with rights review | Competition-specific match identity, set/point results, lineups and player/team stats | Statorium's collection model is promising but exact model/betting rights and competition depth are unresolved. Genius NCAA coverage cannot be extrapolated to all international/pro club events. FIVB public API documentation is not a full commercial model-use licence. |
| MLB | Retrosheet (historical); MySportsFeeds as a current-feed candidate | Historical event/results and play-by-play; selected game/player facts | Retrosheet explicitly allows commercial use of its event files/products subject to prominent attribution, but it is historical and does not provide a current live feed. MySportsFeeds claims own collection, but API-specific commercial/model/QC rights are unresolved. |

## Newly verified public evidence

### MySportsFeeds

Its FAQ says it is its own data source, uses crowd-sourced suggestions reviewed by moderators, and has staff entering and reconciling live plays. It identifies NHL, NFL, NBA and MLB as its primary major-league coverage focus:
- https://www.mysportsfeeds.com/faq/

This supports a separate collection-operation candidate for North American leagues. It does **not** by itself establish the rights to retain API payloads, use them for QC audits, train models, generate betting predictions, or publish derived commercial outputs. The reviewed Terms of Use are website terms and do not supply a clear API data licence for these uses:
- https://www.mysportsfeeds.com/terms-use/

Status: **independent-collection candidate; API rights and exact field provenance unresolved.**

### CollegeFootballData

Terms effective 2026-08-12 expressly permit commercial applications, private caching/storage, historical analysis, backtesting, feature engineering, model training, and commercialization of independently created derived outputs. They also allow retention of API data retrieved while access was active after the subscription ends. Third-party IP such as logos/player likenesses is not granted; no SLA or accuracy/completeness guarantee is made:
- https://collegefootballdata.com/terms

Status: **strong NCAA commercial-use candidate; still requires source lineage and feed-level QC-independence review.** It is not an NFL source.

### Retrosheet

Retrosheet's event-file and CSV download notices allow any desired use, including selling data or producing a commercial product, provided the required prominent attribution statement is included. Retrosheet disclaims accuracy guarantees and notes that corrections can occur as new information is received:
- https://www.retrosheet.org/gamenew.htm
- https://www.retrosheet.org/downloads/csvdownloads.html

Status: **strong historical MLB control candidate for covered historical fields, subject to attribution and data-scope review; not a current/live MLB control feed.**

## Critical independence test

The primary provider's corporate identity is not enough. For each primary/control pairing, require a field-level source map and compare:
- original event collector and data-rights owner;
- direct collection vs league license vs third-party exchange;
- named subcontractors and upstream data vendors;
- common upstreams, common correction feeds and common event identifiers;
- which exact fields and date ranges the control provider independently observes.

A control audit must record its own source, owner, scope, sample size, discrepancy rate, threshold policy, timestamp, expiry and unresolved discrepancy references. It must not be converted into a model feature source merely because it was used for QC.

## Priority order for next qualification work

1. **Goalserve** — newly elevated broad-coverage primary candidate. Public matrices list NHL, NBA, KHL, major football, tennis, NFL/NCAA and MLB; dedicated volleyball product confirms fixtures, scores, odds and standings. Its own FAQ says sourcing includes stadium/TV reporting, collection and data exchange, so field-level upstream maps are mandatory. The public 2020 terms do not establish Match-Factor's full model/betting/retention/QC rights. See `GOALSERVE_PROVIDER_QUALIFICATION_2026-12-05.md`.
2. **SportsDataIO** — strong commercial primary candidate where deep feeds are documented (NHL/NBA/MLB and selected NFL/CFB/football/tennis products). KHL and volleyball depth remain unproven in its detailed feed docs; CFB has no lineup/depth-chart feed. Confirm exact feeds, field-level upstream and post-termination retention in the order form.
3. **CFBD** — map NCAA football feed lineage and determine whether its event facts are independent from the proposed SportsDataIO/Goalserve NCAA feed. Its current terms are commercially useful but do not guarantee field-level provenance or completeness.
4. **Retrosheet** — define exact MLB historical event fields and attribution implementation for a possible historical QC sample; not a current/live feed.
5. **MySportsFeeds** — obtain the API data licence and field-level collection/provenance schedule for NHL/NBA/NFL/MLB. Its own-collection claim is promising but does not settle API rights.
6. **Statorium** — obtain written model/betting/retention rights and exact KHL/volleyball/football competition coverage.
7. **Tennis** — obtain event/field provenance and rights schedules for SportsDataIO, Sportradar and TennisData.App; separate ATP, WTA, Challenger, WTA 125 and ITF coverage. Sportradar's current tier matrix documents ATP Challenger at Tier 2, while ITF point-by-point is explicitly only through 2024 and WTA 125 is lower-depth Tier 6.

## Safety / decision record

- No source is approved or promoted to primary/control.
- No rights review is automatically inserted.
- No API key, free trial, subscription, sales enquiry or data import was initiated.
- No live Supabase migration or source-ingestion enablement occurred.
- All candidates remain fail-closed until rights, exact feed coverage, source lineage and QC methodology are reviewed by an authorized human.


## Official-lineage reassessment — 2026-12-05

The following clarifications supersede any reading of the candidate rows above as proof of independent final-stat QC:

- **NHL:** Sportradar documents official NHL data collected by on-venue statisticians and monitored in-house. SportsDataIO says official league scorers determine final stats and its feed follows league revisions. Do not treat Sportradar vs SportsDataIO as independent final-stat QC absent field-level proof of separate correction lineage. MySportsFeeds' own initial collection is a possible early-observation audit path, but later league corrections can converge; its API rights remain unresolved.
- **NBA:** Sportradar states its historical data is ingested from the NBA. SportsDataIO follows league corrections. Do not treat them as independent final-stat QC. MySportsFeeds may be examined for independently collected first-observed play records only, subject to API rights and revision capture.
- **KHL:** KHL's official statistics are recorded by approved club crews and STM, and the league Statistics Commission can correct official reports using STM/video. Goalserve/Statorium lineage is unknown; neither is an approved independent control. Statorium's technical coverage and public terms do not establish sufficient rights.
- **NFL:** NFL GSIS captures game data at stadiums; Genius is the official real-time distribution partner. MySportsFeeds and SportsDataIO remain unknown by field as to whether they independently collect or consume this official chain. Do not label either independent without source and correction maps.
- **Volleyball:** FIVB VIS live scoring can be powered by the primary Data Volley computer used to collect serve/reception/attack/block statistics. VIS is not automatically independent from any provider sharing that scorer, scoresheet or official event feed. Its public API is not a commercial model/QC licence.
- **Tennis:** TennisData.App current API responses do not establish arbitrary historical as-of snapshots. Sportradar ATP/TDI official data may be subject to scope-specific sharing, collation and retention restrictions; do not nominate it as a control for ATP without reviewing the exact product addendum and written QC permission.
- **MLB:** Retrosheet remains a historical candidate only. Some play-by-play accounts are deduced from newspapers and box scores; stratify and preserve source/uncertainty metadata. It is not a universal control for every season or field.

The controlling provenance reference is `OFFICIAL_COLLECTION_CORRECTION_LINEAGE_2026-12-05.md`. A candidate can be promoted only after the exact field/competition/date scope has `verified_independent` lineage and rights. Separate vendor names, API hosts, or data formats do not satisfy that gate.
