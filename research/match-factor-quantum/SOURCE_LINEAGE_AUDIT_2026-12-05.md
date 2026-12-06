# Source lineage and historical provenance audit — 2026-12-05

## Purpose and decision rule

This note records what public technical documentation establishes about collection lineage, corrections, and historical provenance for current Match-Factor source candidates. It does not approve any provider.

A different API vendor, endpoint, or delivery channel is not sufficient evidence of an independent control. Independence must be established for the exact field, event, competition, date range, and correction state. Keep collection lineage separate from the later correction lineage.

The control remains an audit resource only. It is not automatically a second model feature feed.

## NCAA Football — CollegeFootballData (CFBD)

### Established
- CFBD's public Terms effective 2026-08-12 permit commercial use, private caching/storage, historical analysis, backtesting, feature engineering, model training, derived commercial outputs, and retention of data collected during active access after access ends, subject to continuing terms.
- The API exposes historical games and play-by-play. The data-availability page explicitly warns that a season range does not guarantee every team, game, or field is complete.
- CFBD says historical source data can be corrected after publication and directs users to report missing/incomplete responses with operation, season, team and identifiers.
- The terms do not guarantee a particular field, correction schedule, stable identifier, completeness, timeliness, or SLA.

### Not established
- Original collector, upstream owner, subcontractor, or distribution partner for each endpoint/field.
- Whether CFBD directly collects each play, receives official conference/venue feeds, or combines other sources.
- A public immutable revision log, prior-response retrieval, or guaranteed point-in-time snapshot semantics.
- Express, explicit permission for raw response disclosure to a separate independent QC provider. The terms prohibit giving third parties direct/programmatic access to the key or stored raw API responses.

### Disposition
**Rights-capable NCAA primary candidate; source lineage and point-in-time reproducibility unverified.** Do not call CFBD independent of SportsDataIO, Goalserve, or another candidate until endpoint/field-level acquisition and correction lineage is documented. QC design must respect the no-third-party-access restriction; obtain written clarification before any raw-data sharing.

Sources:
- https://collegefootballdata.com/terms
- https://api.collegefootballdata.com/data-availability
- https://api.collegefootballdata.com/api/plays
- https://api.collegefootballdata.com/api/games

## MySportsFeeds — NHL / NBA / NFL / MLB candidate

### Established
- MySportsFeeds publicly describes itself as its own data source, combining crowdsourced suggestions with its own data-entry staff and moderator review.
- It says live play-by-play is entered by staff and subscribers and reconciled; team/player statistics are derived from those plays.
- It also says many discrepancies arise from leagues making corrections overnight or several days after games finish.

### Consequence for independence
This supports a distinct **initial collection workflow**, but not full independence of the final corrected record. If a league correction is incorporated into the feed, that field's post-correction value may share the league's correction lineage with an official-source primary.

For QC, distinguish:
1. pre-correction / first-observed play record;
2. MySportsFeeds staff/subscriber reconciliation;
3. later league-originated correction;
4. current final value.

A control audit must capture which state and timestamp it compared. If the API does not expose immutable snapshots or correction provenance, do not claim historical point-in-time independence from current values.

### Not established
- A public API-specific commercial licence permitting Match-Factor model training, betting decision-support, QC comparison, audit retention and post-termination storage.
- Field-by-field upstream and correction ownership for each sport/league.
- Whether API responses preserve the initial value and each subsequent revision.

### Disposition
**Technically promising independent-collection candidate, not an approved control.** The website FAQ is not a substitute for an API contract. Require written API rights and a field-level collection/correction map. Do not treat final values that incorporate league corrections as automatically independent.

Sources:
- https://www.mysportsfeeds.com/faq/
- https://www.mysportsfeeds.com/terms-use/
- https://www.mysportsfeeds.com/data-feeds

## MLB — Retrosheet historical control candidate

### Established coverage
- Retrosheet's current collection summary reports complete play-by-play for AL and NL seasons 1908–2025, plus 1914–1915 Federal League; it also states that some accounts are deduced from newspaper stories and box scores.
- Its box-score compilation covers selected National Association/National League seasons beginning in 1871/1897, AL 1901–2025 and Federal League 1914–1915; Negro League data covers 1933–1949 plus selected earlier notable games.
- The downloadable CSV collection includes game information, team statistics and lineups, batting, pitching, fielding, and play-by-play for games where play-by-play has been compiled.
- Event-file records explicitly encode starting lineups ('start'), substitutions ('sub'), and plays ('play'). Administrative records may include how the account was scored, scorer, inputter, translator, input time and edit time.
- Retrosheet's own format documentation notes uncertainty markers and historical rule/scoring differences. Some older pitch/count details are absent; for example, many pre-1988 plays have unknown count information.
- Retrosheet permits commercial use subject to its required prominent attribution, but disclaims accuracy guarantees and notes corrections may occur.

### QC handling
- Preserve the source's game/account metadata and uncertainty markers.
- Tag each game/account as 'directly_scored', 'deduced', or 'provenance_unknown' only where the underlying metadata supports that classification. Do not infer direct scoring merely because an event file exists.
- Do not silently mix deduced accounts with directly scored records in the same validation stratum.
- Compare only overlapping seasons, competitions and fields. Retrosheet is historical, not a live source for current lineups, injuries, odds or pitcher confirmations.
- A 20-game participant history can use Retrosheet only when all required fields and games for that participant's window are present and acceptable; no silent substitution or shortening.

### Disposition
**Strong rights-capable historical MLB QC candidate with attribution; independence is field/account-specific and must be checked against the primary's source and correction path.** It is not a universal control for every MLB season or field.

Sources:
- https://www.retrosheet.org/
- https://www.retrosheet.org/game.htm
- https://www.retrosheet.org/eventfile.htm
- https://www.retrosheet.org/downloads/csvdownloads.html
- https://www.retrosheet.org/gamenew.htm

## TennisData.App — tennis candidate

### Established
- Public Terms permit commercial analysis, storage, combining/transforming data, third-party AI/LLM use, model training/testing/evaluation, and commercial use of original derived outputs.
- The terms explicitly do not transfer third-party rights that TennisData.App does not own or have sublicensing rights to grant.
- The service relies on external sports-data providers; data may be missing, delayed, incomplete, or corrected; the API is separate from website membership and not all data is live.

### Not established
- The legal identity of upstream licensors and their rights for each tour, event, field and season.
- Whether the upstream licensors permit commercial model training, historical retention and independent QC disclosure.
- Whether API snapshots/revisions and correction timestamps are preserved.

### Disposition
**Conditional rights-capable analytical candidate, not approved as primary or control.** Obtain a written upstream schedule by ATP, WTA, Challenger, WTA 125, ITF and event tier, plus explicit QC/retention permission. Do not infer ATP rights from generic tennis coverage or assume that multiple distributors are independent if they share official scoring.

Source:
- https://tennisdata.app/terms/

## Cross-provider controls required before any approval

For every proposed primary/control pair, create a field-level provenance row with:
- sport, competition, season, event and field;
- provider legal entity and actual product/API;
- original collector and data-rights owner;
- direct collection, official league feed, subcontractor or data-exchange path;
- correction source and correction timestamp semantics;
- whether initial values and revisions can be reproduced as of a historical cutoff;
- commercial/model/backtest/betting use rights;
- permission to compare with a control and retain QC evidence;
- permitted raw-data retention, deletion and post-termination handling;
- attribution, SLA, API cadence, evidence URL/document, verification date, reviewer and status.

Use these fail-closed statuses:
- 'verified_independent': lineage and rights are evidenced for the exact field/scope;
- 'shared_upstream': same original collector, rights owner, official event/scoring path, or correction source;
- 'lineage_unknown': evidence insufficient;
- 'rights_blocked': terms do not permit the planned use;
- 'not_checked': no QC audit has been performed.

Only 'verified_independent' can satisfy the independent-control gate. A missing control remains 'not_checked', not a pass. A material mismatch blocks the affected field/record until resolved.

## Current decision snapshot

| Candidate | Potential role | Current blocker |
|---|---|---|
| CFBD | NCAA Football primary | Endpoint/field lineage, correction history, point-in-time semantics, raw-data QC disclosure |
| MySportsFeeds | NHL/NBA/NFL/MLB control candidate | API commercial rights; field-level collection and league-correction lineage; immutable revisions |
| Retrosheet | Historical MLB control | Per-account direct vs deduced provenance; field/season overlap; attribution |
| TennisData.App | Tennis primary candidate | Third-party licensors/rights by event and field; QC disclosure; correction history |
| SportsDataIO | Deep-feed primary candidate | Exact upstream owner and correction path; contract must authorize QC and retention |
| Goalserve | Broad primary candidate | Aggregator upstream mapping; API licence/retention/model/QC rights |
| Sportradar ATP | ATP data candidate | TDI/ATP scope-specific sharing, collation, retention and termination restrictions |
| FIVB VIS | Volleyball technical reference | Commercial/model/QC licence and field-level lineage |
| Statorium | KHL candidate | Model/betting/QC/retention rights and exact source lineage |

No provider is approved. No account, trial, key, subscription, vendor contact, import, production migration, deployment or merge was initiated.
