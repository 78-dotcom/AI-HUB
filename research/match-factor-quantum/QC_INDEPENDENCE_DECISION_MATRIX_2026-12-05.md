# QC Independence Decision Matrix — 2026-12-05

Status: research decision record. No provider is approved for ingestion. Commercial strategy remains unchanged.

## Executive decision

The research has identified one concrete, technically credible independent-collection candidate for North American hockey/basketball QC: **MySportsFeeds (MSF)**. MSF states that it builds its own data from crowd-submitted play reports reconciled by its own data-entry staff, and derives statistics from those plays. Its published commercial pricing starts at USD 25/month for NHL and USD 29/month for NBA CORE/non-live access; detailed boxscores/play-by-play require the relevant STATS/DETAILS add-ons. This is a real candidate to qualify, not yet an approved source.

The blocker is contractual: the publicly available Terms of Use govern website content and personal copying, not a clear API commercial licence for Match-Factor's model training, historical storage, betting decision-support, and independent QC/audit retention. Therefore MSF must remain **technical QC candidate / legal gate blocked** until the applicable API licence is obtained and reviewed. No account, contact, trial, key, purchase, or download has been initiated.

No fully qualified independent QC source has yet been established for NHL, NBA, KHL, or major football. This is a bounded finding, not a reason to keep adding speculative vendors.

## Sport-by-sport result

| Direction | Primary path with strongest current evidence | Concrete QC candidate | Independence assessment | Decision |
|---|---|---|---|---|
| NHL | SportsDataIO commercial feed candidate; NHL official game data is a technical reference | MySportsFeeds | MSF describes its own play collection and staff reconciliation. It is plausibly a distinct capture path. League overnight corrections can converge later; compare first-observed and final states separately. | Advance MSF to contract qualification only; no approval yet. |
| NBA | SportsDataIO commercial feed candidate; NBA official data/Sportradar path | MySportsFeeds | Same independent-collection evidence as NHL. Need field-level mapping and separation of MSF initial observations from later league corrections. | Advance MSF to contract qualification only; no approval yet. |
| KHL | Goalserve remains a technical primary candidate; official KHL REST/Webcaster is a reference path | No independent QC provider established | SportsDataverse fastRhockey/sdv-py are wrappers around KHL REST/Webcaster endpoints, not independent collection. Goalserve/Statorium lineage remains unknown. Official KHL crews/STM and Statistics Commission are the correction authority. | Keep QC gap open. Do not count wrappers or aggregators as independent. |
| Major football | Opta/Stats Perform is the strongest premium primary candidate | No universal independent QC provider established | Opta describes its own human-analyst, optical-tracking and proprietary-AI collection. Independence must be proven per competition/field against official competition feeds and correction paths. | Qualify Opta as a primary candidate; control remains competition-specific and unresolved. |
| MLB | Retrosheet for eligible historical seasons | Retrosheet / official MLB records depending on target field | Retrosheet permits commercial use with attribution and carries direct/deduced provenance distinctions. It is suitable for selected historical QC, not current live coverage. | Usable for historical QC after field/season provenance stratification. |
| NFL | SportsDataIO or Sportradar as primary candidates, subject to licence and PIT limits | Sportradar for selected post-2021 collection fields | Sportradar says 2000–2020 seasons were partly directly sourced from NFL; 2021+ collection by Sportradar operators. NFL official corrections can converge. | Conditional field/era-specific QC only; not a universal independent control. |
| Tennis | TennisData.App / Sportradar / Live Tennis API remain conditional primary candidates | No independent control approved | Public commercial rights, source lineage, reconstructed-vs-observed rows and QC-sharing permission remain unresolved across candidates. | No approved independent QC pair yet. |
| Volleyball | FIVB VIS / VolleyballAPI are technical references/candidates | No independent control approved | Official DataVolley/federation scorer pipelines can be shared upstream; public technical access is not a commercial licence. | No approved independent QC pair yet. |

## MySportsFeeds: exact next qualification gate

Evidence:
- MSF FAQ says it is its own data source, accepts crowd suggestions, reviews them with moderators, and uses its own staff to enter live plays and reconcile subscriber-submitted plays. It derives statistics from in-game plays.
- MSF FAQ also acknowledges discrepancies caused by league updates made overnight or days after games finish. This requires preserving the first observed MSF value and subsequent correction states where available.
- Published commercial pricing starts at USD 25/month NHL and USD 29/month NBA for CORE/non-live access. STATS and DETAILS are separate add-ons; DETAILS includes boxscores, lineups and play-by-play.
- Published website Terms of Use restrict website content to personal use and prohibit competitive use. They do not establish the necessary API commercial licence.

Required before approval:
1. Obtain the actual API commercial agreement and exact feed schedule; no website-terms inference.
2. Written grant for internal historical storage, model training/backtesting, derived commercial predictions, betting analytics/decision-support, and retention of QC comparison evidence.
3. Written permission to provide the minimum necessary raw records to a separate independent QC process/provider, or a provider-approved controlled comparison mechanism.
4. Per-sport/per-field collection and correction lineage: crowd report, MSF staff observation, league feed/correction, and timing of each state.
5. API feed inventory and actual historical depth for NHL/NBA boxscores, player game logs, lineups, play-by-play and injuries.
6. Only after written clearance and explicit user authorization: a limited sample test against the primary source. No full ingest before the test passes.

## Non-independent paths explicitly rejected as QC

- SportsDataverse KHL wrappers call KHL REST/Webcaster endpoints; wrappers do not create an independent source.
- Sportradar and SportsDataIO final NHL/NBA statistics may converge on official league corrections. Different vendors are not automatically independent for final corrected values.
- Aggregators that conceal upstream owners at field level remain `lineage_unknown`.
- A provider's own secondary endpoint, another brand under the same owner, or a second API key is not an independent control.

## Current operational status

- No source promoted to approved primary or control.
- No account/key/trial/payment/provider contact.
- No dataset downloaded or imported.
- No Supabase migration, production ingest, deploy, or merge.
- PR #52 remains Draft.
- CI for prior head `a3d8b4da3a5158c38b8485c941332440c18cc59b` completed successfully (run 47523939581). This document is a subsequent documentation-only change and requires its own CI result.

## Sources

- MySportsFeeds data collection FAQ: https://www.mysportsfeeds.com/faq/
- MySportsFeeds published terms: https://www.mysportsfeeds.com/terms-use/
- MySportsFeeds commercial pricing and feed add-ons: https://www.mysportsfeeds.com/feed-pricing/
- Sportradar NHL collection: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-api-basics
- Sportradar NBA collection: https://developer.sportradar.com/basketball/docs/nba-ig-api-basics
- SportsDataverse KHL wrapper documentation: https://fastrhockey.sportsdataverse.org/reference/khl_player_stats.html
- SportsDataverse source inventory: https://sportsdataverse-py.sportsdataverse.org/docs/intro
- Opta collection methodology: https://www.statsperform.com/faqs/stats-perform-faqs-opta-brand-data-products/
- Retrosheet: https://www.retrosheet.org/
