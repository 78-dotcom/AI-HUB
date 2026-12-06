# KHL and volleyball source-gap triage — 2026-12-06

## Executive finding

A single potential commercial API vendor, SportsAPI (sportsapi.app, operated by 456MEDYA LTD), advertises coverage for both missing Match-Factor directions:
- KHL within Ice Hockey: 110+ leagues, KHL seasons since 2008.
- Volleyball: 420+ competitions in 42 countries/regions/tours, headline seasons back to 2008.

Its Free plan is explicitly non-commercial and limited to the last 7 days. Commercial/public production use requires a paid plan. The currently advertised Starter plan is $29/month, but the vendor's public pages contain inconsistent quota and sport-count figures. This is a **conditional lead**, not an approved source.

Crucially, SportsAPI says its sports data comes from third-party sources but does not publish a field-level source schedule or rights chain on the pages reviewed. Its commercial customer licence therefore does not, by itself, prove the provider has sublicensing authority for every underlying league/database field or that its data is independent from our other sources.

## Candidate 1: SportsAPI (sportsapi.app) — covers both KHL and volleyball

Operator identity:
- 456MEDYA LTD, company number 16409231, England and Wales.
- Terms last updated 3 December 2026.
- Terms: https://sportsapi.app/terms
- Company/about: https://sportsapi.app/about

Coverage evidence:
- Ice hockey: https://sportsapi.app/sports/ice-hockey
  - KHL explicitly listed, season history since 2008.
  - 110+ ice-hockey leagues/competitions in 22 countries/regions.
  - Core match data includes fixtures/results, live scores, standings, match events, statistics, lineups, head-to-head and form. Shot maps are Pro+; tracked timeline is Enterprise.
- Volleyball: https://sportsapi.app/sports/volleyball
  - 420+ competitions in 42 countries/regions/tours.
  - Headline competitions include Nations League, Champions League, Superliga, SuperLega, TAURON Liga and Olympic tournaments.
  - Core data includes fixtures/results, live scores, standings, match events, statistics, lineups, head-to-head and form. Point-by-point is Pro+.
- The provider's sports catalogue also lists both ice hockey and volleyball: https://sportsapi.app/sports

Plan and use restrictions:
- Terms section 1: Free is evaluation/testing/development only, expressly not commercial. Serving data to a live/public website, app or service, or to customers/users, is commercial use.
- Terms section 4: data fetched may be used in the customer's own websites/apps/services and stored in their database; raw data may not be redistributed/resold/sublicensed or exposed as a data feed/API/dataset/bulk export. Showing data to users of the customer's own product is allowed.
- Terms section 7: where odds are served, they are informational; user is responsible for applicable gambling/advertising rules.
- Terms section 8: data comes from third-party sources, may be late/incomplete/wrong, and is supplied without warranty. Do not rely on it alone for betting or settlement decisions.
- Pricing page currently advertises Free ($0) and Starter ($29/month), with Pro $99/month and Business $999/month: https://sportsapi.app/pricing
- Free is non-commercial. Starter is a paid plan and terms allow commercial customer products, but current plan history/quota and exact included data need confirmation.

Public-page inconsistencies requiring vendor clarification:
1. Terms (3 Dec 2026) say Free plan 100 requests/day and last 7 days; the pricing page indexed during this review also shows 100/day, but other older page captures show different figures.
2. Pricing page snippets and homepage have shown different Starter monthly request quotas (500,000 vs 100,000) and different total sport counts (20 vs 25). The current sports directory and sport-specific pages show the individual KHL/volleyball coverage, but exact current commercial-plan entitlements must be confirmed from the signed-up dashboard or vendor in writing.
3. Free plan data history is only seven days; this is insufficient for the required rolling last-10-match analysis where fixtures span outside that window, and is insufficient for meaningful historical backtesting. Starter history is advertised as 30 days, still limited for long-term model training/backtesting.
4. The paid plans are card subscriptions; do not create an account or start a subscription without explicit project-owner approval.

## Candidate 2: SportStatsAPI — KHL

- KHL coverage page: https://sportstatsapi.com/coverage/hockey/russia/khl/
- KHL current-season coverage and history from 2016 are described; current-season data includes fixtures/results/live scores/standings and paid-plan box scores.
- Free plan: 100 requests/day, current season only, data up to 15 minutes old, explicitly non-commercial with attribution.
- Commercial use is on paid plans; hockey plan advertised at $79/month. Box scores, player stats, play-by-play and injuries are paid features.
- Terms: https://sportstatsapi.com/terms (previously reviewed; free plan is non-commercial; paid commercial use).
- Candidate only. Its field-level upstream provenance and rights chain still require written clarification. Do not use the free plan for Match-Factor's public/revenue-generating betting product.

## Candidate 3: Volleyball API — volleyball

- Coverage: https://volleyballapi.com/
- Advertises 525,752 matches, 13.5 million rallies, indoor and beach volleyball, 318 leagues/cups, history since 2001 (indoor) and 2005 (beach).
- Terms: https://volleyballapi.com/terms
- Pricing: https://volleyballapi.com/pricing
- Free key: 50 calls/day, today/yesterday only; terms permit use in own work/apps/sites and showing results to users, but pricing table explicitly marks commercial products as **not included** on Free.
- Live/Archive plans are $39/month; commercial use is included. Archive is the relevant plan for historical models (since 2001); Live is recent 30-day coverage. Complete is $79/month for live + history.
- No bulk redistribution, reselling or use to build a competing data product; the provider gives no accuracy warranty.
- Candidate only. Upstream provenance, rights chain, field definitions, independent ownership and actual coverage by target competition still need validation.

## Candidate 4: SportAPI.ai — not a KHL solution

SportAPI.ai's terms allow use in customer websites/apps/analysis/products and its Free plan is 1,000 requests/day (7,000/month), but its published hockey coverage lists NHL, SHL, Liiga, SDHL, PWHL, NCAA and Olympic competitions — **not KHL**. It therefore does not close the KHL source gap. It should not be misidentified as SportsAPI (sportsapi.app); these are different operators and services.
- Terms: https://sportapi.ai/terms
- Coverage: https://sportapi.ai/coverage
- Pricing: https://sportapi.ai/pricing

## KHL direct endpoints / community wrappers — lineage caution

The fastRhockey package documents:
- KHL game data from `https://www.khl.ru/rest/game/text/`, with khl.ru game IDs and official league confirmation fields.
- A keyless Webcaster JSON endpoint at `https://khl.api.webcaster.pro/api/khl_mobile/data.json`.
- Its own documentation explicitly tells users to check the provider's terms before redistributing.
Sources:
- https://fastrhockey.sportsdataverse.org/reference/khl_game_info.html
- https://fastrhockey.sportsdataverse.org/reference/khl_webcaster_stages.html

These are useful technical lineage clues, not a licence. The KHL and Webcaster endpoints are not independent Control sources relative to KHL-origin data. A community R package/wrapper does not create independent ownership or commercial rights. Do not scrape, ingest, retain, or use these feeds for Match-Factor commercial betting outputs without a documented rights basis.

## Required written questions before qualification

Send to each provider separately; do not assume one provider's answer applies to another:
1. Identify the upstream source/provider for every endpoint and field used for KHL/volleyball: official league/federation feed, scorekeeper, broadcaster, data vendor, public endpoint, or manual entry.
2. Confirm the provider has the rights needed to license those fields for commercial analytics and betting-related derived forecasts in the intended jurisdictions, including Netherlands/EU and the public channel's audience locations.
3. Confirm rights for collection, caching, database retention after subscription ends, historical model training/backtesting, derived probability/EV outputs, and public display of derived facts.
4. Identify any fields sourced from KHL, FIVB/CEV, Volleyball World, official federation, or another registered Match-Factor provider, and provide field-level lineage/version history.
5. Supply schema/data dictionaries, stable event IDs, timestamp/timezone rules, correction policy, coverage by competition/season, and known gaps.
6. Confirm the exact paid-plan quota, historical window, endpoint entitlements, attribution requirements, and cancellation/retention terms in writing.

## Match-Factor disposition

- SportsAPI (sportsapi.app): **conditional dual-direction lead**, not approved. Free tier is non-commercial and too short for the full historical workflow; paid tier requires approval and rights/provenance clarification.
- SportStatsAPI: **conditional KHL paid lead** only; no free commercial plan.
- Volleyball API: **conditional volleyball paid archive/live lead**; free tier is not commercially qualified.
- SportAPI.ai: **exclude for KHL** based on published competition list; it may remain a separate NHL/other-sport candidate subject to existing rights gates.
- KHL official/webcaster endpoints and fastRhockey: technical reference only, not a commercial source approval or independent control.
- No Primary or Control assignment; no verified facts, backtest rows, or model-eligible records created.
- Do not create accounts, request API keys, download packs, or call live APIs as part of this triage. No DB writes, Production/Render changes or deployment.
- Preserve exactly eight Match-Factor directions: NHL, NBA, KHL, major football, tennis, American football (NFL and NCAA Football competitions), volleyball, MLB.

Research only. All candidates remain quarantined pending field-level lineage, rights, independence, coverage and quality review.
