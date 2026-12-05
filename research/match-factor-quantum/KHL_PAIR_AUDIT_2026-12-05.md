# KHL independent-owner and rights audit — 2026-12-05

## Decision

**No KHL source pair is admitted to verified research, backtests, or predictions in this pass.** Statorium is the strongest independent-collection candidate identified: it says it uses its own scouting team and software and does not buy third-party stats. However, its public terms do not explicitly grant the full rights needed for internal retention, model training, betting prediction generation and commercial derived outputs. Goalserve confirms that its feeds are aggregated from multiple channels, including data exchange with other providers, but does not publish KHL field-level source provenance. Other providers either do not disclose the source chain or prohibit database replication / do not expressly authorize model training.

No API keys, free trials, subscriptions, sales enquiries, or imports were initiated. No Supabase migration or source-rights decision was made.

## Required gate

For every factual input, Match-Factor requires two genuinely independent upstream owner groups. Different brands, resellers, mirrors, or feeds derived from the same upstream are not independent. Rights are evaluated separately from ownership and exact event-level reconciliation. No KHL facts may enter verified samples until both gates pass.

## Provider findings

### KHL official website and Webcaster

The official KHL site states that automated extraction of site information by services is prohibited without official permission. The site's intellectual-property notice also reserves rights in site content, marks, images, articles and related materials. A community-maintained SportsDataverse wrapper documents endpoints on www.khl.ru/rest and khl.api.webcaster.pro; it explicitly maps both to the KHL / Webcaster owner group. These are two interfaces, not two independent owners.

- KHL official notice: https://www.khl.ru/official/covid/
- KHL REST / Webcaster endpoint documentation: https://py.sportsdataverse.org/docs/0.2.0/khl/
- Decision: **one owner group only; automated collection prohibited absent permission.** No scraping or API calls were performed.

### Statorium

Statorium (JB SOFT LLC) offers a dedicated KHL API. Its KHL page lists fixtures/results, standings, player points/goals/assists/PIM, goalie statistics on request, team/player game stats, lineups, period scores and live scores. Its general API description says data is collected by its own scouting team using its own software; it says it does not buy stats from third parties and that live scores are manually collected by scouts from video and web sources. It also says historical data varies by selected league and that most of its data begins in 2019.

The terms identify JB SOFT LLC as the service operator. Data subscriptions are licensed to one domain/mobile app; the customer may not resell or redistribute Statorium data without approval. The terms do not explicitly address internal model training, statistical model development, betting prediction generation, commercial derived outputs, or retention after termination. A paid subscription and a KHL prediction-game integration are not proof that those separate rights are granted.

- KHL API coverage: https://statorium.com/ice-hockey-api/khl-api
- Data collection and history statements: https://statorium.com/
- Terms of use: https://statorium.com/terms-of-use
- KHL pricing: https://statorium.com/pricing
- API documentation: https://statorium.com/stats-api-documentation
- Owner group: JB SOFT LLC / Statorium.
- Decision: **best independent-collection candidate, but not rights-cleared**. Do not acquire or import until written terms expressly cover storage/retention, model training, betting prediction generation, public derived outputs and commercial use for the KHL feed.

### Goalserve

Goalserve confirms KHL coverage and advertises fixtures, live scores, results, in-game player statistics, profiles, injuries, head-to-head, historical data since 2010 and pre-match/in-play odds. Its FAQ explicitly says its sports feeds are aggregated through several methods: live stadium/TV reporting, statistics collection and data exchange with other providers.

That disclosure is important: Goalserve may collect some facts directly, but may also relay third-party facts. The public materials do not map KHL fields or events to their upstream owners. Therefore Goalserve cannot currently be counted as an independent owner relative to KHL/Webcaster, Statorium, Outlier or another aggregator. The public website terms reviewed are generic website/service terms and do not establish the six Match-Factor rights scopes for API data.

- Coverage: https://www.goalserve.com/en/sport-data-feeds/ice-hockey-api/coverage
- Collection methodology FAQ: https://www.goalserve.com/en/
- Terms: https://goalserve.com/ru/terms-and-conditions
- Owner group: Goalserve; upstream source mix not disclosed.
- Decision: **candidate only; provenance and API-specific rights unresolved**. No free trial was started.

### Outlier AS

Outlier's ice hockey API advertises KHL schedules, results, event timelines, team/player statistics, head-to-head and historical results across 86 competitions. Its published terms allow automated access through official APIs, but prohibit resale, redistribution or sublicensing without prior written consent. The reviewed public terms do not expressly grant the complete Match-Factor rights package for storing historical snapshots, training models, generating betting predictions and publishing derived commercial outputs. Its public coverage page does not disclose KHL field-level upstream provenance or collection operations.

- Ice hockey coverage: https://outliertech.io/coverage/ice-hockey
- Terms (last updated 2026-02-25): https://outliertech.io/terms
- Owner group: Outlier AS.
- Decision: **candidate only; rights and KHL upstream provenance unresolved**. No account or trial was opened.

### Ice Hockey API (DeveloperData.net)

Ice Hockey API lists KHL coverage from 2008-09 through 2026-27 and reports 15,584 games, final scores for all finished games, box-score coverage, lineups and odds on paid plans. Its terms identify DeveloperData.net as operator. They allow use in a customer's own app/site and showing results to users, but prohibit bulk redistribution, republishing the data itself, downloading in bulk to rebuild the provider database, or building a competing product. No explicit right to use the feed as model-training data or to retain it as an internal historical training corpus is stated. The reviewed public documentation does not identify field-level upstream sources.

- KHL coverage: https://icehockeyapi.com/leagues/lg_r92era2x
- Terms (last updated 2026-10-09): https://icehockeyapi.com/terms
- Support / permitted display use: https://icehockeyapi.com/support
- Owner group: DeveloperData.net.
- Decision: **not eligible for current Match-Factor training/backtest pipeline on public terms**; provenance also remains unresolved.

### Sportradar Global Ice Hockey

Sportradar's Global Ice Hockey API says its data is collected by its own on-venue scouts and in-house operators and documents 80+ leagues. However, the public league examples include SHL, Liiga, Czech Extraliga and Ekstraliga, and its FAQ directs customers to a coverage matrix to verify specific leagues and match-level depth. The public materials reviewed did not confirm KHL coverage. The existence of a Global Ice Hockey product must not be interpreted as KHL coverage.

- Global Ice Hockey overview: https://developer.sportradar.com/ice-hockey/reference/global-ice-hockey-overview
- Global Ice Hockey FAQ: https://developer.sportradar.com/ice-hockey/reference/global-ice-hockey-faqs
- Decision: **not counted as a KHL provider** until the current coverage matrix or a written provider response confirms the KHL competition and required match-level fields. Even then, exact model-use rights must be reviewed.

## Pair assessment

| Candidate pair | Independent upstream evidence | Rights for Match-Factor | Result |
|---|---|---|---|
| KHL official site + Webcaster | Same KHL owner group | KHL automated extraction prohibited absent permission | Reject |
| Statorium + Goalserve | Statorium claims own scouts; Goalserve mixes direct collection and data exchange, with no field-level map | Statorium model-use scope unresolved; Goalserve API scopes unresolved | Not proven |
| Statorium + Outlier | Separate operator identities, but Outlier KHL upstream origin not published | Statorium and Outlier full model-use scopes unresolved | Not proven |
| Statorium + Ice Hockey API | Separate operator identities, but Ice Hockey API KHL upstream origin not published | Statorium model-use scope unresolved; Ice Hockey API prohibits bulk rebuild and does not expressly grant model-training corpus rights | Reject for current pipeline |
| Goalserve + Outlier | Two provider brands, but upstream origins are not disclosed; Goalserve explicitly exchanges data with other providers | API data rights not fully established | Not proven |
| Sportradar + any candidate | KHL coverage not confirmed in public Global Ice Hockey materials reviewed | Provider-specific commercial/model-use rights still need review | Not established |

## Coverage and data-quality requirements

Before any future admission, require KHL-specific proof of:
- regular-season and playoff coverage by season, including 2026-27;
- canonical game IDs and stable club/player IDs;
- final score, period scores, overtime/shootout status;
- shots, blocked shots, hits, faceoffs, penalties and special-teams events;
- player box scores and goalie starts / saves / shots against;
- starting-goalie confirmation time, not merely probable status;
- lineups, scratches, injuries and timestamped changes where licensed;
- historical corrections, point-in-time snapshots and immutable capture timestamps;
- missingness by season, match and field.

Do not infer missing values as zero. Distinguish regulation result, overtime and shootout outcomes. Preserve source-specific IDs, raw payload hashes, timestamps and correction history. For the required last-20-match team/player feature windows, opponent strength and availability must be evaluated as of each historical match date.

## Required next evidence

1. Ask Statorium for a written KHL-specific order form that explicitly grants collection, storage/retention, model training, prediction generation, public derived output and commercial use; request historical completeness, point-in-time correction history, goalie-start and event-level field coverage.
2. Ask Goalserve for a field-by-field KHL source map identifying direct stadium/TV collection versus third-party exchange, named upstream owner groups, and the API contract/licence covering the six Match-Factor scopes.
3. Ask Outlier for KHL field-level provenance, historical correction semantics and written confirmation of storage, model training, betting predictions and commercial derived-output rights.
4. Ask DeveloperData.net for KHL upstream provenance and explicit written permission for internal historical model-training/backtesting retention, beyond display in an app.
5. Confirm KHL competition coverage and exact rights with Sportradar before considering it at all.
6. Only after written evidence, reconcile exact match/fact/value observations between two proven independent owner groups. Do not seek a third source.
7. Keep all current KHL sources excluded from verified research, backtests and predictions pending an authorized human rights review.

## Final status

**KHL: no approved pair. No data admitted. No imports run. No rights decision entered.** This is a research assessment of published materials, not legal advice or a formal rights approval.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
