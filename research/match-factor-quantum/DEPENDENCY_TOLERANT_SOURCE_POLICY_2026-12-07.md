# Match-Factor — dependency-tolerant source policy (2026-12-07)

## Decision

This document is superseded by the global 1+1 evidence rule approved on 2026-12-07 and applies to all eight Match-Factor directions.

## Mandatory verification rule

For every fact admitted to a verified historical view, model-training sample, backtest, settlement or odds archive, use **exactly one primary source plus exactly one independent control source**.

- The primary source supplies the record or quote.
- One independent control source checks the same canonical event/fact, market and required fields.
- The pair must map to exactly two distinct `upstream_owner_id` values and agree on the required identity, date, participants and field values.
- A third source is neither required nor counted. The verified pair is exactly 1+1.
- Multiple URLs, brands, APIs, mirrors or wrappers from one upstream owner count as one source and cannot fill both roles.
- If the control source is missing, dependent, or disagrees, retain the primary record only in raw research with status `single_source` / `unverified`; exclude it from verified views, model training and backtests until reconciled.
- Preserve source ID, upstream owner/family, URL, licence/rights review, capture timestamp, event timestamp and field-level lineage.

One source may therefore be stored for research, but it is never treated as verified. Rights, freshness, canonical identity, exact agreement and point-in-time cutoffs remain mandatory. Per-sport source lists are candidate pools only: choose one primary and one independent control for each fact; do not fetch or require every listed candidate.

## Fixed eight-direction source stack

| Direction | Primary working source families | Secondary / context sources | Known dependency or limitation |
|---|---|---|---|
| NHL | SportsDataverse adapters and available NHL feeds; official NHL game centre for reference; Hockey Summary Project for historical 1917-18–2008-09 game records | Daily Faceoff for goalie/line status; MoneyPuck and Natural Stat Trick for analytics; ESPN and major hockey reporting | SportsDataverse NHL wrappers may resolve to NHL/ESPN-origin data. HSP is a volunteer archive with mandatory prominent attribution and no accuracy warranty. HSP and Hockey Databank are not independent because HDB lists HSP as a consulted source. NHL commercial-use restrictions remain a separate rights gate. |
| NBA | ESPN game centre/scoreboard and available third-party historical datasets such as BoxScore Lab | PBP Stats, Land of Basketball, established injury/news reporting | NBA.com-origin statistics remain excluded from gambling/commercial model use absent express consent. A wrapper or third-party export does not erase upstream terms. |
| KHL | KHL REST and Webcaster as one official KHL source family | IceStat, Sports.ru, Championat, AllHockey | REST and Webcaster share KHL IDs and are one lineage. Public access does not establish hosted redistribution rights; preserve the existing KHL owner/sanctions review. |
| Major football | UEFA and domestic competition sources; FotMob match centre; WFD v1.0.0 and OpenFootball for historical results | Understat, xG.Football, OpenLigaDB, established sports desks | WFD rows retain per-row upstream provenance; OpenFootball-derived WFD rows are dependent on OpenFootball. Football-data.co.uk remains excluded from automated model ingestion absent suitable rights. |
| Tennis | Valuebetennis open ATP/WTA singles dataset since 2021; ATP/WTA/ITF official event records | Tennis Abstract for Elo/surface analytics; Tennis API only within free quota and terms | Valuebetennis dataset is CC BY 4.0 with attribution. Methodology lists tennis-data.co.uk, Jeff Sackmann, ATP/WTA rankings and Pinnacle among broader source categories. Treat it as one source family; retain timestamp and field lineage. Do not treat its upstreams as independent confirmation. |
| American football (NFL + NCAA Football) | nflverse exact CC BY 4.0 release assets excluding FTN unless share-alike is accepted; CollegeFootballData.com within its free quota and terms | ESPN, official NFL/NCAA gamebooks and conference sources, Fathomytics | NFL and NCAA remain one of the eight directions but must keep separate competition/league labels and histories. CFBD upstream provenance is not fully disclosed; use as a practical source and record that uncertainty. |
| Volleyball | FIVB VIS and Volleyball World for international events; domestic federation/league sources | 365Scores, ScoreBuster and PropickAI for broad scoreboard/standings context | FIVB commercial-use restrictions remain applicable. Aggregators are acceptable as dependent sources but must not be presented as independent. Do not use free API tiers to bulk rebuild a database where terms prohibit it. |
| MLB | MLB Stats API and Baseball Savant/Statcast for current and advanced metrics; Retrosheet for historical game/event records | ESPN scoreboard and established baseball statistics sites | MLB Stats API and Baseball Savant are MLB-origin related feeds, not independent. Retrosheet permits commercial reuse subject to its prominent attribution notice; historical coverage gaps and corrections must be tracked. |

## Storage and confidence semantics

- `confirmed`: the source is authoritative for the field and the record passed deterministic validation; this does not imply a second independent source.
- `single_source`: one suitable source supplied the raw fact; research-only and unverified until the independent control agrees.
- `dependent_cross_check`: another feed agrees but shares an upstream owner, dataset, feed, or known lineage; it does not satisfy the control-source requirement.
- `corroborated`: the one independent control source agrees with the primary on the required fields; this is the only two-source verified state.
- `provisional` / `unverified`: retain when the field is incomplete, stale, ambiguous, or not yet reconciled.

Do not convert missing values to zero. Do not treat probable lineups or goalies as confirmed. Preserve original and corrected versions separately. For pre-match modelling, enforce event-time cutoffs and prevent future-information leakage.

## Zero-budget and rights boundary

This policy does not authorise paid APIs, subscriptions, trials, paid data packs, account creation, quota bypass, paywall/CAPTCHA bypass, or rate-limit evasion. Public accessibility and a free tier do not automatically grant bulk ingestion, redistribution, or commercial/betting rights. Continue to apply source-specific terms and licences. Where intended use is not permitted, retain the source as reference/discovery only and do not ingest restricted fields.

## Database implementation

On 2026-12-07 the Supabase `mfq.model_policies` rows were updated to:
- set `minimum_result_sources = 2` (one primary + one independent control);
- set `sources_must_be_independent = true` for verification and `dependent_sources_allowed = true` only for raw/context retention;
- require dependency/upstream-family tracking;
- require exactly one independent control source for verified status; same-upstream agreement remains dependent and cannot qualify;
- preserve the existing eight-direction quality framework, last-20 form windows, opponent pregame context, and no-future-leakage requirements.

The Supabase `mfq.research_sources` catalogue was extended with:
- Hockey Summary Project historical NHL archive;
- WFD Open Football Match Results Dataset v1.0.0;
- Valuebetennis Open Tennis Results and Odds Dataset.

These are registered source candidates, not a claim that raw datasets were downloaded or historical rows ingested. Their coverage and caveats are recorded in the source registry.

## Next operational sequence

1. Reconcile all existing source records to the fixed eight direction codes and preserve NFL/NCAA as subscopes.
2. Build one source/field matrix for all eight directions: schedules, results, team/player game logs, injuries/availability, confirmed starters, advanced metrics, odds and line movement.
3. Select the best free source per field; record dependency family rather than rejecting dependent sources.
4. Validate historical datasets and source timestamps before bulk collection.
5. Begin controlled collection in the existing staging/observation tables, with source IDs, event keys, hashes, timestamps and correction history.
6. Keep the existing no-paid-services rule and source-specific legal restrictions in force.

No PR merge, Render deployment, paid service, external API request, bulk data download, or Production change is part of this addendum.
