# API-Sports KHL and volleyball source triage — 2026-12-06

## Executive disposition

API-Sports is a newly identified technical coverage lead for KHL/hockey and volleyball, but it is **not approved for Match-Factor's commercial betting/model use** under its currently published terms.

The provider's own Terms of Service say:
- data is obtained from partners;
- API-Sports does not provide a licence for use/publication of the data in customer applications, websites or products;
- users must obtain necessary rights from the competent authorities;
- it grants no commercial rights for competitions where third-party restrictions apply;
- betting platforms, fantasy, broadcasting and mass-media distribution may require additional rights-holder licences.

A paid API plan does not cure this rights gap. Do not count API-Sports as a commercially licensed Primary or Control without written, competition-specific permission and a documented upstream rights chain.

## 1. Coverage and pricing leads

Official API-Sports pages advertise:
- Hockey API and Volleyball API as separate products.
- Free plan: 100 requests/day per API.
- Paid PRO plan on the current hockey and volleyball pages: 7,500 requests/day, all endpoints and all competitions, listed at 15 (currency/term should be confirmed at checkout; no purchase made).
- The general site advertises 2,000+ competitions and 15+ years of historical data across its API portfolio, but that is not proof of 15-year coverage for KHL or any specific volleyball competition.

A third-party API directory lists API-Hockey as including NHL, KHL and 100+ competitions, but the provider's own documentation does not expose a readable KHL coverage record in this research pass. KHL inclusion must be verified directly against the provider's current leagues/coverage endpoint before any data evaluation. Volleyball is confirmed as a distinct API product by the provider's own site.

No API key or account was created, and no coverage endpoint was called.

## 2. Rights and provenance blockers

API-Sports states that its data comes from partners but does not publish an upstream source schedule in the reviewed Terms of Service. It disclaims responsibility for third-party commercial restrictions and places the burden on the customer to obtain required permissions.

For KHL, the League's Marketing and Communications Regulations (2024) state that KHL disposes of rights to statistical databases regarding games, created from game statistics and player performance parameters collected by any method/technique. This means a generic aggregator subscription is not evidence that the KHL database rights have been cleared for our use.

For volleyball, the relevant rights may vary by federation, competition, and underlying source. API-Sports' general statement that it obtains data from partners does not prove that the partner has sublicensing rights for public-facing betting forecasts, model training, historical storage, or backtesting.

The API-Sports terms also say the provider may suspend access following a formal complaint or legal notice from a recognized rights holder.

## 3. Independence

API-Sports and SportsAPI (sportsapi.app) are separate vendor brands, but that alone does not establish independent upstream sources. API-Sports says it obtains data from partners; SportsAPI's own upstream field lineage remains unpublished in the current qualification file. Until the actual upstream provider(s) are identified for each metric, neither can be counted as independent Control against the other.

## 4. Decision matrix

| Direction | API-Sports product | Coverage evidence | Rights decision |
|---|---|---|---|
| KHL | API-Hockey | Third-party directory lists KHL; provider's own current league response not checked | Unverified coverage; not commercially cleared |
| Volleyball | API-Volleyball | Official provider page confirms product and all-competition paid tiers | Not commercially cleared for betting/model use |
| NHL | API-Hockey | Hockey product exists; specific NHL field/season coverage not verified here | Not commercially cleared |
| NBA | API-Basketball / API-NBA | Products exist; exact endpoint coverage not evaluated | Not commercially cleared |
| MLB | API-Baseball | Product exists | Not commercially cleared |
| American football | API-NFL & NCAA | Product exists | Not commercially cleared |
| Major football | API-Football | Product exists | Not commercially cleared |
| Tennis | No tennis product listed | Not covered by listed APIs | Not covered |

## 5. Questions required before reconsideration

Request written answers from API-Sports:
1. Exact upstream provider for every KHL and volleyball endpoint/field, including event IDs, schedules, results, box scores, player/team stats, injuries, lineups, and odds.
2. Proof that the upstream partner has rights to sublicense those fields for commercial sports analysis and betting-related derived forecasts.
3. Explicit permission for internal model training, historical backtesting, retention after subscription cancellation, and publication of derived probabilities/analysis in a public channel/app.
4. Competition-by-competition coverage, seasons, point-in-time update timestamps, correction history, and missing-field semantics.
5. Whether the upstream source is shared with SportsAPI, SportsStatsAPI, or other aggregators already in our source registry.

No vendor contact was made. No subscription, account, API key, data request, ingestion, database write, source promotion, Production/Render change, or merge was performed.

## Sources reviewed

- API-Sports Terms of Service: https://api-sports.io/terms
- API-Sports general coverage and free-tier page: https://api-sports.io/
- API-Sports Hockey product and pricing: https://api-sports.io/sports/hockey
- API-Sports Volleyball product and pricing: https://api-sports.io/sports/volleyball
- API-Hockey documentation: https://api-sports.io/documentation/hockey/v1
- KHL Marketing and Communications Regulations 2024, Article 1(1), including statistical-database rights: https://www.khl.ru/documents/KHL_marketing_and_media_regulations_2024_eng.pdf
- Secondary coverage lead only: https://apis.io/providers/api-sports/
