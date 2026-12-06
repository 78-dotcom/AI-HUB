# Tavily discovery candidate triage — 2026-12-06

## Scope and decision

This is a triage of the first one-shot Tavily discovery batch already stored in `mfq.tavily_discovery_candidates`. It is not a source-rights approval, an independent-owner finding, or a data-quality verification.

The table contains 38 discovery candidates across 30 domains and eight discovery directions. For the five priority directions, this read-only inventory returned 23 candidate rows:

| Direction | Rows | Distinct domains | Immediate observation |
|---|---:|---:|---|
| NHL | 5 | 4 | Two NHL.com rows are the same rights-holder group; other rows include one commercial vendor, one historical dataset site and one secondary article. |
| NBA | 4 | 4 | Several results describe or redistribute NBA.com-origin data; separate domains do not establish independent collection. |
| KHL | 5 | 4 | One domain is duplicated; results include an official/secondary page, an aggregator wrapper, a restricted commercial site and a score aggregator. |
| Major football | 5 | 5 | Two results are directories/forums, one is a commercial aggregator and one is a commercial API with no verified lineage. |
| Tennis | 4 | 3 | Tennis API domain is duplicated; other results are API directories/providers without established event-level provenance. |

## Candidate-by-candidate disposition

### NHL

| Candidate | Triage | Reason |
|---|---|---|
| NHL.com historical statistics announcement | Rights-holder reference only; not an ingestion approval | Official NHL material. Public NHL terms restrict automated collection and commercial/database use absent permission. |
| SportsDataIO NHL data dictionary | Conditional commercial-provider lead | Product depth is documented, but feed-level upstream provenance and the exact commercial order-form scope remain unresolved. Do not count as an independent Control without field-level lineage. |
| Hockey-History historical results | Research lead only | The page describes an NHL historical-results workbook. Dataset licence, original collector, revision history and commercial model-use rights were not established by this discovery record. |
| infoDOCKET article about NHL historical stats | Secondary pointer only | It reports on the NHL historical database; it is not an independent event/statistics owner. |
| Second NHL.com historical-stats result | Duplicate owner group | Same NHL rights-holder group as the first NHL.com result; not a second source. |

### NBA

| Candidate | Triage | Reason |
|---|---|---|
| choucsan GitHub NBA Games dataset | Exclude from independent-source count; rights review required | Its own description identifies NBA.com as the official statistics source. A GitHub-hosted copy is not independent of NBA.com. |
| choucisan.github.io collection page | Same dataset / same upstream as the GitHub project | Separate host/domain does not create independent ownership or collection. |
| ESPN historical statistics article | Secondary context only | A news article about NBA statistics is not a structured independent event-level feed. |
| Kaggle historical NBA dataset | Exclude from independent-source count pending separate rights proof | Dataset description attributes underlying data to NBA.com. A third-party upload does not grant NBA rights or independent provenance. |

### KHL

| Candidate | Triage | Reason |
|---|---|---|
| Wikipedia KHL page | Context only | Secondary encyclopedic source; not a structured event-level source or independent Control. |
| fastRhockey / SportsDataverse package index | Wrapper/tooling lead only | The package documents access to KHL REST/Webcaster sources. It must not be counted independently from those upstream sources; package licence does not settle underlying data rights. |
| Elite Prospects KHL page | Exclude absent written permission | Existing KHL audit records restrictions on AI/ML and betting use absent a separate written licence; third-party field origins also need review. |
| Elite Prospects team statistics page | Same owner and policy as Elite Prospects KHL page | Duplicate owner group, not an independent second source. |
| SofaScore KHL page | Aggregator lead only | Upstream collection and correction lineage are not established by this discovery record; terms and exact permitted model use require review. |

### Major football

| Candidate | Triage | Reason |
|---|---|---|
| IFKDB links directory | Discovery directory only | Useful for finding archives, but it is not itself a match-data owner. Each linked dataset requires its own provenance and licence review. |
| SportsDataLinks football directory | Discovery directory only | Directory of statistical sites; not an independent data feed or licence. |
| Goalserve football API | Conditional commercial-provider lead | Broad coverage is advertised, but the provider describes mixed collection and data exchange. Require competition/field-level upstream maps, correction lineage and an API agreement covering all Match-Factor uses. |
| Quora discussion | Exclude as data source | User discussion, not structured factual data or a reliable independent owner. |
| SportsAPIPro football API | Conditional provider lead | Marketing claims and league counts do not establish upstream ownership, point-in-time snapshots, completeness, or model-training/betting rights. Obtain exact API terms and field-level provenance before any consideration. |

### Tennis

| Candidate | Triage | Reason |
|---|---|---|
| Cito historical tennis API page | Conditional provider lead only | The discovery result advertises historical results/Elo/odds, but legal operator, upstream provenance, correction history and intended-use rights are not established here. |
| RapidAPI Tennis API listing | Directory/marketplace lead only | Marketplace listing does not identify the upstream data owner or grant the required rights. Need provider identity, source map and API terms. |
| tennis-api.com historical API page | Conditional provider lead only | Product claims do not establish field-level upstream lineage, immutable as-of snapshots or the full commercial model-use scope. |
| Second tennis-api.com result | Duplicate domain/provider | Same provider domain; not an independent source. |

## Cross-cutting conclusions

1. **Discovery is not verification.** The 23 rows above are leads, not accepted sports facts.
2. **Domain count is not owner count.** Duplicated domains, directories, news articles, wrappers, mirrors and aggregators must not be counted as independent owners.
3. **A third-party dataset does not inherit rights from its host.** GitHub, Kaggle, RapidAPI and documentation sites do not create a licence to the upstream sports data.
4. **No candidate in this triage is approved as a Primary or Control.** This is consistent with the sport-specific audits and the Primary + independent QC architecture.
5. **Do not ingest from these rows.** No download, API account, trial, key, subscription, source-role assignment, rights review decision or production write was made.
6. **Keep the 3-source historical verification requirement.** Any historical fact that cannot be checked against at least three genuinely independent sources remains unverified and is excluded from verified history/backtests. The eventual Primary + Control architecture is a separate live source-role gate; it does not waive historical fact verification.
7. **Next useful discovery work:** expand the candidate pool only toward named source owners with structured event-level records, explicit commercial/model-use terms, field-level upstream lineage and point-in-time revision semantics. Do not spend further effort on directories or secondary articles as prospective data feeds.

## Source-of-record pointers

- Production candidate inventory: `mfq.tavily_discovery_candidates` (read-only query on 2026-12-06).
- Rights/provenance audits: `NHL_PAIR_AUDIT_2026-12-05.md`, `NBA_PAIR_AUDIT_2026-12-05.md`, `KHL_PAIR_AUDIT_2026-12-05.md`, `TENNIS_PAIR_AUDIT_2026-12-05.md`, `SOURCE_LINEAGE_AUDIT_2026-12-05.md`, `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md`, and `OPEN_DATASET_INVENTORY_2026-12-05.md`.

**Status: discovery batch triaged; zero sources approved; zero sports facts ingested.**
