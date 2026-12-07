# MFQ source rights and provenance audit — 2026-12-07

## Decision rule

A source is eligible for automated ingestion only when all of the following are true:

1. Commercial use for the intended betting-analysis workflow is documented.
2. Automated access and private storage/caching are permitted.
3. Required attribution and share-alike conditions can be met.
4. The upstream data owner is mapped and its identity is verifiable.
5. The source is independent of the other owners used to corroborate the same fact.
6. The source is explicitly enabled in `mfq.research_sources`.

A provider's API terms do not automatically grant rights to third-party logos, images, player likenesses, trademarks, broadcast material, or other embedded content. These assets remain excluded unless separately cleared.

## Production registry state

- Total source records: 108.
- Enabled records: 4.
- Enabled records without documented rights clearance: 0.
- The four enabled records represent only three distinct upstream owners:
  - OpenFootball Project (two records, one owner).
  - OpenLigaDB Project (one owner).
  - Retrosheet, Inc. (one owner).
- 104 source records are disabled pending documented rights clearance or credentials/lineage review.
- Raw records previously collected from disabled sources are retained for audit only. The read-only research RPC filters them out; they are not eligible for model features or verification.

## Enabled sources

### OpenFootball

- License: CC0 1.0 public-domain dedication.
- Permitted use: commercial use is allowed.
- Attribution: not required by CC0; retain internal provenance.
- Owner key: `openfootball_project`.
- Coverage limitation: current registry data is selective; only the records actually collected are available.
- Source: https://github.com/openfootball/football.json
- License: https://github.com/openfootball/football.json/blob/master/LICENSE.md

### OpenLigaDB

- License: Open Database License (ODbL) 1.0.
- Permitted use: commercial use is allowed with attribution.
- Share-alike: applies when distributing a modified database; internal storage and independently derived forecasts do not by themselves require publishing the database under ODbL.
- Operational requirements: central caching, low polling frequency, a meaningful User-Agent, and backoff on 429/5xx responses.
- Data-quality limitation: records are entered by registered users, have no editorial review, and are not guaranteed complete or accurate. There is no public change history or immutable snapshot history.
- Owner key: `openligadb_project`.
- License: https://openligadb.de/en/license
- API terms: https://openligadb.de/en/terms-of-use
- API docs: https://api.openligadb.de/index.html

### Retrosheet

- Permitted use: commercial products and redistribution are permitted when the required prominent attribution statement is included.
- Attribution requirement: include Retrosheet's prescribed notice in any transferred data/product using its data.
- Data quality: Retrosheet provides no guarantee of accuracy; pin each release/version and retain file hashes.
- Coverage: historical MLB records; current-season coverage and release date must be checked before using it as a current source.
- Owner key: `retrosheet_archive`.
- Commercial-use notice: https://www.retrosheet.org/gamenew.htm
- CSV downloads: https://www.retrosheet.org/downloads/csvdownloads.html

## Rights-cleared candidates — disabled pending credentials or lineage

### CollegeFootballData.com (CFBD)

- Terms effective 2026-08-12 permit commercial use, private caching/storage, historical analysis, backtesting, model training, and commercial derived predictions.
- Raw API data may not be redistributed as a standalone dataset, bulk feed, database mirror, or substitute API.
- API keys are tied to a verified email and must remain server-side.
- Third-party logos, player likenesses, trademarks, and broadcast material are not granted by the API terms.
- A free key is available without a credit card; quotas apply.
- Current state: `rights_cleared=true`, `enabled=false`; enable only after a server-side key and adapter are configured.
- Owner: Rad Sports Analytics LLC (`rad_sports_analytics`).
- Terms: https://collegefootballdata.com/terms
- Free key: https://collegefootballdata.com/key
- API access: https://api.collegefootballdata.com/usage-and-access

### AcesAPI

- Provider terms permit commercial use on the free plan, including private storage, backtesting, model training, and derived forecasts.
- Free tier: 500 credits/month; a verified-email API key is required.
- Raw-feed resale/redistribution is prohibited.
- The provider says results are sourced from public data, but the underlying source identities are not disclosed. Until source-level lineage is documented, do not count AcesAPI as an independent corroborating owner.
- Current state: `rights_cleared=true`, `enabled=false`; no API key or owner mapping is configured.
- Terms: https://acesapi.com/docs/usage-rights
- Pricing: https://acesapi.com/pricing

## Disabled pending permission or further review

### NBA.com

NBA.com terms restrict use of statistics to legitimate news reporting/private non-commercial use and prohibit gambling-related or commercial use without permission. NBA.com Stats, official injury reports, and related NBA.com content remain disabled pending written permission.

- Terms: https://www.nba.com/termsofuse

### NHL.com

NHL terms restrict use of NHL content to personal/non-commercial purposes and prohibit unauthorized automated scraping/harvesting. NHL.com and NHL EDGE sources remain disabled pending written permission.

- Terms: https://www.nhl.com/info/terms-of-service

### FIVB / Volleyball World

Official FIVB content remains disabled pending written permission for copying, automated collection, and commercial exploitation.

- Terms: https://www.fivb.com/terms-of-use/

### KHL

KHL Webcaster, KHL.ru, and related sources remain disabled until automated access and commercial-use rights are documented for the specific provider/API. No permission is inferred from public accessibility.

### Tennis Abstract / public tennis datasets

Non-commercial dataset licences are not suitable for a monetized Match-Factor workflow. The Jeff Sackmann Tennis Abstract datasets, where covered by CC BY-NC-SA, are excluded from commercial use. AcesAPI remains a disabled candidate pending credentials and source lineage.

### SportAPI.ai

The code-integrated read-only adapter is registered as `SportAPI.ai Read-only Sports API`, with no upstream owner mapping and `enabled=false`. Provider terms, commercial/automated-use permission, caching rights, and underlying source lineage have not been verified. The adapter now requires both `MFQ_ENABLE_SPORTAPI=true` and `MFQ_SPORTAPI_RIGHTS_CLEARED=true` before making any upstream request. It remains disabled.

### TheSportsDB

The free API is for development/testing. Its terms require a Small Business subscription for commercial apps/services; the free tier is not used in production.

- Terms: https://api.thesportsdb.com/docs_terms_of_use.php

### nflverse

Most non-FTN nflverse data is CC BY 4.0; FTN data is CC BY-SA 4.0. Commercial use of CC BY 4.0 data is permitted with attribution, but the current MFQ registry maps the nflverse row to the NFL upstream owner. It therefore cannot count as an independent owner from NFL official data. Dataset-level provenance and FTN exclusions must be resolved before enabling.

- License: https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md
- Licensing notes: https://github.com/nflverse

## Exact 1+1 coverage outcome

A verified fact requires exactly one primary source and exactly one independent control source, with two distinct registered upstream owners and exact agreement. A third source is neither required nor counted.

| Direction | Current rights-cleared owner position | Verified 1+1 status |
|---|---|---|
| Major football | OpenFootball + OpenLigaDB | 294 verified event-fact groups; protected team-history bridge still pending |
| MLB | Retrosheet only | Not eligible: no independent control |
| NFL/NCAA | CFBD rights-cleared but disabled; no independent control enabled | Not eligible |
| Tennis | AcesAPI rights-cleared but disabled; no independent control enabled | Not eligible |
| NHL | No enabled rights-cleared pair | Not eligible |
| NBA | No enabled rights-cleared pair | Not eligible |
| KHL | No enabled rights-cleared pair | Not eligible |
| Volleyball | No enabled rights-cleared pair | Not eligible |

This is intentional. The system must return no verified sample rather than lower the evidence threshold, treat mirrors as independent, or substitute unlicensed sources.

## Operational controls

- `research_sources.enabled=false` for all sources without documented rights clearance.
- The research RPC requires enabled sources, rights clearance, reviewed rights notes, a mapped owner, and registered source-host matching.
- Verified-fact, entity-history, archive and protected-reader gates require exactly two distinct upstream owner IDs and exact agreement on event/entity identity and required factual fields.
- The obsolete three-owner view has been dropped; the protected reader uses `verified_entity_match_history_1plus1`.
- Odds snapshots retain both records in the exact 1+1 pair, and the bookmaker quote must belong to that pair; factual verification and settlements require exactly two owners.
- Prediction archival is disabled until calibration is independently audited and approved.
