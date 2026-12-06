# NHL independent-owner and rights audit — 2026-12-05

## Decision

**No NHL source pair is admitted to verified research, backtests, or predictions in this pass.** The audit found distinct operators and some technically attractive feeds, but no pair for which both (1) independent upstream ownership/provenance and (2) all required rights for collection, storage, model training, prediction generation, public derived outputs, and commercial use are demonstrated by current public evidence.

No API keys, free trials, subscriptions, sales enquiries, or imports were initiated. No Supabase migration or source-rights decision was made.

## Required gate

For every factual input, Match-Factor requires two genuinely independent upstream owner groups. Separate brands, resellers, mirrors, or feeds derived from the same upstream are not independent. Rights are evaluated separately from ownership and data agreement. An unproven dimension keeps the source out of verified samples.

## Provider findings

### NHL.com / NHL Web API

The NHL Terms of Service (last updated 2025-10-29) prohibit unauthorized automated spidering, scraping, harvesting, and automated compilation. NHL Content and Services are limited to non-commercial, informational, personal use unless written authorization or applicable law permits otherwise; the terms also restrict copying, database entry, derivative works, and commercial exploitation.

- Official terms: https://www.nhl.com/info/terms-of-service
- Ownership group: NHL entities / member clubs.
- Decision: **not eligible on current public terms** for this project's automated commercial pipeline. No permission inferred from public endpoint availability.

### Sportradar NHL API

Sportradar describes itself as NHL's official data partner. Its NHL API documentation states that NHL data collection is supported by the league, with on-venue statisticians and Sportradar's in-house data-entry team. Historical coverage is available back to the 2013 season, with official NHL data transition in 2015.

The published NHL Addendum grants a limited right to use NHL Data on consumer-facing sports-content websites/apps and internal use supporting those properties. It restricts derivative works, combinations, compilations, and other processing except as expressly permitted. The general terms also constrain uses and require an order-form scope for official media data.

- NHL API overview: https://developer.sportradar.com/ice-hockey/reference/nhl-overview
- Data collection and API basics: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-api-basics
- Historical coverage: https://developer.sportradar.com/ice-hockey/docs/nhl-ig-historical-data
- NHL Addendum: https://developer.sportradar.com/sportradar-updates/page/nhl-addendum
- General terms: https://developer.sportradar.com/sportradar-updates/page/terms-and-conditions
- Ownership group: Sportradar, with official NHL data rights/relationship.
- Decision: **not admitted**. Public standard terms do not establish the full Match-Factor model-training and commercial prediction scope. A custom written agreement would need to expressly authorize each required use. This is not a formal legal determination.

### SportsDataIO

SportsDataIO offers NHL scores, schedules, box scores, player/team stats, play-by-play, injuries and historical data. Its public licensing FAQ says commercial agreements can cover storage, statistical/ML models, derived analytics, betting analytics and commercial display, subject to the exact feeds and use case. The Discovery Lab is explicitly personal/non-commercial.

Its public documentation does not establish field-level upstream provenance for the NHL feeds or show whether particular fields are sourced from NHL/Sportradar or another provider. Therefore the provider's separate corporate identity is not sufficient proof of independent upstream facts.

- Rights FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- NHL API docs: https://sportsdata.io/developers/api-documentation/nhl
- Commercial API overview: https://sportsdata.io/developers
- Ownership group: SportsDataIO.
- Decision: **commercial rights are a promising candidate, but upstream independence is unverified**. Do not count as a second owner until SportsDataIO confirms source-by-source provenance in writing and the exact commercial order form covers our intended use.

### MySportsFeeds

MySportsFeeds (operated by Be A Contender Software Services Inc.) says it is its own data source. Its published FAQ describes a crowd-sourced model in which subscriber suggestions are reviewed by moderators, while its own staff enter and reconcile in-game plays. This is affirmative evidence of a separate collection operation rather than a simple mirror of NHL/Sportradar.

Its pricing page offers commercial NHL feeds, while its public website terms mainly govern use of the website. The reviewed public materials do **not** explicitly grant the full rights needed for Match-Factor to persist API records, train models, generate betting predictions, and publish derived commercial outputs. API-specific contract terms and feed-level provenance need to be obtained and reviewed before any use.

- FAQ / collection model: https://www.mysportsfeeds.com/faq/
- Feed overview: https://www.mysportsfeeds.com/data-feeds/
- Commercial pricing: https://www.mysportsfeeds.com/feed-pricing/
- Website terms: https://www.mysportsfeeds.com/terms-use/
- Ownership group: Be A Contender Software Services Inc.
- Decision: **independent-owner candidate; rights and API-specific terms unresolved**. No account or trial was opened.

### Elite Prospects

Elite Prospects is operated by Everysport AB / Everysport Group. Its API agreement says API content includes both EP-collected material and third-party content; individual records and fields are not labelled by source. The agreement prohibits AI/ML training and betting/gambling use unless a separate written agreement specifically authorizes it. It also limits caching and retention.

The site's December 2026 policy similarly requires a licence for automated collection, AI training and commercial betting/analytics use.

- API agreement: https://developer.eliteprospects.com/legal/terms
- Data, Scraping and AI Policy: https://www.eliteprospects.com/page/data-scraping-and-ai-policy-latest
- API coverage/pricing: https://developer.eliteprospects.com/pricing
- Decision: **exclude absent a specific written AI/betting licence**. Its API's undisclosed third-party origins also prevent it from being assumed independent for every NHL fact.

### onice

onice describes itself as an independent analytics project and states that its Corsi, Fenwick, xG and related values are calculated from public NHL play-by-play, shift and box-score data. Its API therefore supplies useful independently calculated metrics, but the underlying NHL factual event stream is not a second independent event source. Its published terms say the statistics are informational/entertainment only and advise against betting or other decisions; API plan rights require separate inspection.

- About / independence: https://onice.dev/about/
- API methodology and source: https://onice.dev/docs/api/
- Terms: https://onice.dev/terms/
- Decision: **not a second independent factual source for NHL game events**. Derived analytics may be separately assessed later only if the applicable API plan explicitly permits the intended commercial use.

### PuckAPI

PuckAPI permits storage, research, backtesting, training of own models, and commercial use of derived outputs while the account is open. It says it combines public sources and archives with its own models, but does not publish a source list per dataset. It also does not grant league rights.

- Data timing and rights: https://puckapi.com/docs/timing-and-rights
- Usage rights: https://puckapi.com/docs/usage-rights
- Decision: **rights look comparatively permissive, but NHL field-level provenance and independent upstream ownership are unverified**. Cannot serve as the independent second owner on current evidence.

### Other aggregators

SportStatsAPI says its NHL data comes from a licensed data provider but does not identify that provider in the reviewed public page. Goalserve publishes NHL feeds and pricing, but the reviewed material does not establish field-level upstream origin or all required model-use rights. Neither can currently be counted as an independent owner.

- SportStatsAPI: https://sportstatsapi.com/nhl-api/
- Goalserve: https://www.goalserve.com/en/sport-data-feeds/ice-hockey-api/prices

## Pair assessment

| Candidate pair | Independent upstream evidence | Rights for Match-Factor | Result |
|---|---|---|---|
| NHL Web API + Sportradar | Same NHL official data owner/partner relationship | NHL automated/commercial restrictions; Sportradar public scope too narrow | Reject |
| Sportradar + SportsDataIO | SportsDataIO feed-level origins not published | SportsDataIO can license use; Sportradar scope unresolved | Not proven |
| MySportsFeeds + SportsDataIO | MySportsFeeds own collection is documented; SportsDataIO origin unknown | MySportsFeeds API rights unresolved; SportsDataIO order-form needed | Not proven |
| MySportsFeeds + PuckAPI | PuckAPI source list per dataset unavailable | MySportsFeeds rights unresolved; PuckAPI rights comparatively permissive | Not proven |
| NHL Web API + onice | onice calculations derive from NHL public event/shift data | NHL terms and onice betting-use caveat | Not independent |
| Elite Prospects + any candidate | EP API fields may contain third-party data | Explicit AI/betting prohibition absent separate written agreement | Exclude EP |

## Data-quality and historical considerations

- Sportradar's NHL API historical coverage starts in 2013; official NHL data was adopted in 2015. Earlier seasons and newly introduced metrics may have gaps.
- MySportsFeeds documents its own event-entry/reconciliation process, but no point-in-time revision export or immutable event-level provenance guarantee was established in this public audit.
- SportsDataIO warns that historical coverage and individual fields vary by season and may be incomplete.
- PuckAPI states that it overwrites corrected records and does not retain prior record versions or per-record revision IDs. This is a material limitation for point-in-time backtesting.
- onice's advanced metrics are model-derived from public NHL play-by-play and shift data; they are analytically distinct outputs, not independent confirmation that the underlying NHL event happened as recorded.

## Required next evidence

1. Obtain written MySportsFeeds API terms or a proposed order form expressly covering storage/retention, model training, betting prediction generation, public derived outputs, and commercial use; request NHL feed-level provenance and correction/history semantics.
2. Obtain SportsDataIO written feed-level NHL provenance and a commercial order form specifying all six Match-Factor scopes, including retention after termination and historical snapshots.
3. If either provider relies on NHL/Sportradar data for a material field, mark that field as the same upstream owner and do not count it as independent corroboration.
4. Only after written evidence is available, reconcile exact event-level schedules, results, player/team box scores and goalie facts between two proven independent owner groups. Preserve source-specific IDs, raw payload hashes, capture timestamps, correction/version information and disagreements.
5. Keep all current NHL records out of verified research/backtests/predictions until these gates pass.

## Final status

**NHL: no approved pair. No data admitted. No imports run. No rights decision entered.** This audit is a research assessment of published materials, not legal advice or a formal rights approval.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
