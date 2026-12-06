# KHL and Volleyball: provenance and commercial-rights qualification — 2026-12-06

## Scope and disposition

This is a research-only qualification note for two of Match-Factor's fixed eight directions: KHL and volleyball. It does not approve a Primary or Control source, authorize ingestion, or authorize any paid subscription.

**Current disposition**
- KHL: no commercially cleared Primary/independent-Control pair.
- Volleyball: promising provider-level provenance metadata has been identified, but no commercially cleared Primary/independent-Control pair.
- All candidate records remain blocked from verified/model-eligible status until field-level lineage, rights, coverage, freshness, and independence are evidenced.

## 1. KHL

### Official statistical provenance clue

The KHL Sports Regulations (2025, Chapter 14, Articles 92–93) state that the KHL Statistics and Analytics Department is responsible for official championship statistics; game statistics are kept through the STM system and trained/approved club statistics crews. The listed roles include a statistics commissioner, text-stream operator, scorekeeper assistant, and statisticians for shots/blocked shots, face-offs, and hits.

This is useful evidence of the official statistical production process. It is **not** a commercial licence to collect, copy, store, derive, or redistribute KHL statistics. The public regulation does not by itself settle API/feed access rights or rights for commercial betting-related derived forecasts.

### SportStatsAPI KHL

Public coverage currently advertises:
- KHL 2026/27 season, 22 teams, season start 5 September 2026.
- Fixtures, results, live scores, tables, team and match box-score data at the advertised full-data level.
- Live scores usually within about two minutes.
- The provider's public page describes the free plan as non-commercial and limited to 100 requests/day, with data up to 15 minutes old.
- Paid hockey access is advertised from $79/month. The public KHL page currently describes the current season; older seasons require a provider enquiry.

Unresolved:
- Exact upstream source for each KHL field and whether it is the KHL STM/club statistics stream.
- Written rights chain covering commercial use in a public-facing sports forecasting/betting-analysis service, storage, derived metrics, historical backtesting, and continued use after cancellation.
- Exact historical season availability and corrections/versioning.
- Whether a separate provider can serve as genuinely independent Control rather than republishing the same KHL feed.

**Decision:** conditional vendor lead only; not Primary, not Control, no ingestion.

## 2. Volleyball

### FIVB VIS

The FIVB VIS Web Service documentation says third-party applications can access public volleyball, beach-volleyball, and event data. However, the FIVB Terms of Service grant permission to view/store/print/reproduce/distribute proprietary material for personal non-commercial use only, and restrict modification, sale, distribution, and derivative works absent express authorization. The terms also say access should be through the interface provided by FIVB.

The public VIS technical interface is therefore a lineage/coverage research lead, not an approved commercial Match-Factor source. Written permission or a distinct applicable licence is required before commercial use.

### Volleyball API

Public documentation and terms currently indicate:
- Paid Archive plan advertised at $39/month, with match history since 2001; paid Live plan also $39/month for recent/live data; Complete $79/month.
- Paid plans are marked for commercial use. Public product material explicitly mentions betting/fantasy products.
- Stable match identifiers are advertised; export documentation supports date ranges up to 184 days per request.
- Terms permit use in one's own work/apps/sites and display to one's own users, but prohibit resale/redistribution/republishing of the data itself, bulk replication to rebuild the provider database, and use to build a competing product.
- The provider gives no accuracy/completeness/timeliness warranty.

This is materially more promising than a non-commercial free API, but the terms' "competing product" restriction must be clarified against Match-Factor's intended product: internal model research and a public-facing forecasting channel/service. The provider must also identify upstream sources by field/competition and warrant the necessary rights for commercial betting-derived forecasts.

**Decision:** conditional commercial candidate only; not Primary, not Control, no account/subscription or ingestion.

### SportStatsAPI volleyball field-level source metadata

The current API reference for volleyball match box scores exposes `source_name` and `meta.sources`, with source name, licence, and attribution. Its public documentation describes federation DataVolley statistics for selected leagues in Central/Northern/Eastern Europe, with finished-match box scores and team/player statistics; it lists 27 of 375 volleyball leagues with this enhanced box-score coverage.

This is a useful provenance mechanism: source lineage can potentially be checked match by match rather than inferred from the aggregator brand. It does **not** prove independence from another provider, completeness across all target leagues, or sufficient rights for commercial betting-derived modelling. Each returned source/licence/attribution record must be captured and reviewed. No data has been fetched.

**Decision:** conditional Control/field-source research lead only; not approved until actual source metadata and licence chain are inspected.

## 3. Independence and qualification rules

1. Different API brands do not establish independent sources.
2. A provider's own commercial terms do not prove that it holds upstream rights for every underlying field.
3. For each metric/field, retain source identity, upstream lineage, licence/permission, attribution obligations, event timestamp, retrieval timestamp, correction/version metadata, and coverage.
4. A candidate may be Primary or Control only after the rights chain and independence from the other source are documented for the relevant fields.
5. Where a source's rights or lineage are unresolved, block the record from verified facts, historical backtests, and model-eligible datasets.
6. No source may be treated as commercially cleared merely because its endpoint is publicly reachable.

## 4. Written questions before any paid account or data use

Ask each vendor to answer in writing:
- What is the upstream origin for each endpoint and each statistical field, by league/competition?
- Are KHL official STM/club statistics or federation DataVolley feeds among the upstream sources?
- What rights or sublicences permit commercial use in a public-facing forecasting product, including betting-related derived probabilities/forecasts, in the intended jurisdictions?
- May Match-Factor retain raw records, normalized records, and derived metrics for historical backtesting? For how long, and what happens after cancellation?
- May Match-Factor display selected facts and derived statistics to channel/app users? Which redistribution, caching, bulk export, or competing-product limits apply?
- Are stable event IDs, source timestamps, correction histories, and completeness indicators available?
- Can the vendor provide a sample response showing source metadata and licence/attribution for each field or match, without requiring us to ingest production data?

No vendor contact, account creation, paid subscription, API key, data download, ingestion, database write, Production/Render change, or source promotion is authorized by this research note.

## Sources reviewed

- KHL Sports Regulations 2025, Chapter 14, Articles 92–93: https://www.khl.ru/documents/KHL_sports_regulations_2025_eng.pdf
- SportStatsAPI KHL coverage and pricing: https://sportstatsapi.com/coverage/hockey/russia/khl/
- FIVB VIS Web Service introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- FIVB Terms of Service, Section 13 (Proprietary Rights): https://www.fivb.com/terms-of-service/
- Volleyball API pricing and coverage: https://volleyballapi.com/
- Volleyball API Terms of Service (last updated 10 October 2026): https://volleyballapi.com/terms
- Volleyball API match export documentation: https://volleyballapi.com/documentation/export-matches
- SportStatsAPI volleyball box-score API reference and source metadata: https://sportstatsapi.com/docs/api/volleyball-matches-id-stats/

## Safety boundary

Research/documentation only. No credentials, account creation, API calls, data ingestion, database writes, merges, deployments, or Production/Render changes.
