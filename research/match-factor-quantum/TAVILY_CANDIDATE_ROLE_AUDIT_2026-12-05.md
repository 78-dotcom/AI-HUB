# Tavily discovery candidate audit — Primary vs QC Control

Date: 2026-12-05
Database table: `mfq.tavily_discovery_candidates`
Decision basis: binding one-Primary + independent QC Control policy.

## Scope and result

The initial Tavily discovery run produced **38 candidate rows across 8 directions and 34 distinct domain strings**. Domain count is not an independence count: duplicate pages, separate subdomains, mirrors, API wrappers and shared upstream feeds must be resolved to their actual publisher and correction lineage.

**No candidate is promoted, approved, assigned as Primary or assigned as Control by this audit.** All rows remain discovery candidates. The current source-role assignment ledger is empty by design. A provider can be considered for a role only after exact dataset/field scope, rights and upstream provenance have been reviewed.

A domain-only join against `mfq.research_sources` is unsafe. It produced false matches for generic domains:
- `en.wikipedia.org` matched the unrelated disabled Borussia Mönchengladbach Wikipedia source for KHL, MLB and volleyball results.
- `github.com` matched unrelated registry records (OpenFootball, SportsDataverse, Sportsleader and nflverse) for the NBA repository result.
- `www.nhl.com` and `www.mlb.com` matched official league records, but those are not independent of their own league data lineage.
Exact product URL, publisher identity and dataset lineage are required; never map candidates by hostname alone.

## Candidate dispositions by direction

| Direction | Tavily candidates | Initial disposition |
|---|---:|---|
| American football | 5 | SportsDataIO is a commercial-contract candidate, but its NFL/NCAA field-level upstream lineage must be disclosed. NCAA.org is an official reference candidate, not automatically licensed for retained commercial model use. College-Football-Results is an archive lead requiring rights and provenance review. NCSU visualization and the Sports-Reference article are derivative/reference material, not established QC feeds. No Primary-Control assignment. |
| Football | 5 | Goalserve and SportsAPIPro are provider candidates only; exact commercial rights, retained history, field lineage and QC-use rights are unresolved. IFKDB and SportsDataLinks are directories; Quora is discussion content. OpenFootball/OpenLigaDB remain separate pre-existing score-source candidates, but OpenLigaDB's betting-risk clause and OpenFootball row-level provenance still block approval. No Primary-Control assignment. |
| KHL | 5 | Two EliteProspects URLs are one publisher, not two controls. fastRhockey/SportsDataverse wrappers trace to official KHL sources and cannot be treated as independent of KHL for overlapping fields. Sofascore is currently disabled in the source registry; Wikipedia is not a suitable detailed historical feed. No independent Control established. |
| MLB | 5 | Retrosheet appears twice and is one publisher. Its historical coverage is useful but the reviewed archive ends at 2025 for the relevant game dataset, so current 2026 coverage is not demonstrated. MLB.com is a league reference and not an independent Control for MLB official stats. Wikipedia and owiki are not independent providers. No current Primary-Control assignment. |
| NBA | 4 | The choucisan GitHub repository and its GitHub Pages presentation are one project; the dataset documents official NBA statistics/PBP annotations and is not an independent QC feed for NBA-origin fields. ESPN's article is not a data feed. Kaggle is a distribution page whose underlying dataset lineage and licence need exact review. NBA.com sources remain disabled for betting/model use pending express rights. No Primary-Control assignment. |
| NHL | 5 | Two NHL.com results are the same official publisher. SportsDataIO is a contract candidate, but its use of league-corrected data means NHL.com/Sportradar cannot automatically be its independent Control. Hockey-History needs row-level provenance and commercial-use review. infoDOCKET is an article, not a feed. No independent Control established. |
| Tennis | 4 | Two tennis-api.com URLs are the same vendor. RapidAPI is a marketplace wrapper; the actual upstream provider must be identified. Cito API (discovered under lolesportsapi.com) is a candidate but its upstream data lineage and QC independence are not established. No Primary-Control assignment. |
| Volleyball | 5 | NCAA and university archives (LSU, Pitt, UCLA) can be useful for their own team/competition scope, but do not constitute a complete global volleyball history feed. Wikipedia's box-score template is not a source feed. FIVB VIS/Volleyball World share an owner group in the current registry and cannot serve as independent Primary and Control for overlapping fields. No global Primary-Control assignment. |

## Registry and rights checks

- The registry contains 93 source records, but many have no upstream-owner mapping and most have no formal append-only rights approval.
- A registered source, an enabled flag, a free endpoint or a separate domain does not establish a role assignment or rights clearance.
- Primary requires explicit rights for collection, storage, model training, prediction generation, public output and commercial use.
- Control requires explicit rights for collection and quality validation only. Control records are QC evidence and must not be ingested as model features.
- The same upstream owner, common correction source, mirror, reseller or derivative API cannot be used as an independent Control for the affected fields.
- A QC role can be scoped to a sample, competition, field group and time window. It does not imply a second feature feed or require every model row to be duplicated.

## Next qualification gates

1. Select the exact competition and field groups before evaluating a provider as Primary or Control.
2. Obtain the provider's binding terms/licence for the intended role.
3. Preserve upstream publisher, event/field origin, correction lineage and as-of behavior.
4. Demonstrate historical depth and the required 20 completed matches per participant for the relevant sport engine.
5. For Control, run a documented sample audit with field-specific minimum sample size and discrepancy thresholds; unresolved material discrepancies block the scope.
6. Only after these gates pass may an authorized reviewer record rights and scoped role assignments.

No source role, rights review, QC audit or feature-ingestion permission was created by this candidate audit.
