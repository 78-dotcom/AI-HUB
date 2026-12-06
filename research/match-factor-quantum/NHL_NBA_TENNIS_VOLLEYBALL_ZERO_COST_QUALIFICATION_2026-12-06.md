# NHL, NBA, tennis and volleyball — zero-cost source qualification addendum (2026-12-06)

## Scope

This addendum covers the four remaining directions in the fixed Match-Factor scope. It is a research-only qualification. No feeds were queried, no datasets downloaded, and no records ingested.

## Executive matrix

| Direction | Free technical candidates | Rights / lineage decision | Current MFQ status |
|---|---|---|---|
| NHL | SportsDataverse/fastRhockey; NHL public services; open historical hockey repositories | NHL Terms Section 7 restrict NHL Content to personal, non-commercial informational use and prohibit copying/database entry/derivatives absent written permission. Wrappers do not change this. | **No commercial betting-cleared broad source qualified.** Search for independently licensed historical datasets continues. |
| NBA | SportsDataverse/hoopR; NBA Stats endpoints; ESPN-derived loaders; public research datasets | NBA Terms Section 9 expressly prohibit using NBA Statistics in connection with gambling, including legal gambling, and commercial products absent express prior consent. | **NBA.com-origin statistics blocked.** Need independently licensed, traceable datasets not derived from NBA Statistics. |
| Tennis | Live Tennis API ATP 2015 first-party sample; Sackmann ATP/WTA/Grand Slam archives; Live Tennis API point-by-point public sample; TennisMyLife | ATP 2015 sample claims CC BY 4.0, but only one men's tour season and results-level. Other large datasets located are CC BY-NC or personal/non-commercial. | **One narrow historical results test fixture candidate; no broad live commercial source qualified.** |
| Volleyball | FIVB VIS public technical service; Volleyball API free tier; SportStatsAPI; national federation/league result pages | FIVB terms previously reviewed restrict commercial exploitation/copying/derivatives absent written permission. Free API tiers found are non-commercial or limited; technical access is not a commercial licence. | **No broad commercial-use source qualified.** Continue searching for federation datasets with explicit open licences. |

## NHL

### Official NHL services and wrappers

NHL public API endpoints and SportsDataverse loaders are technically useful for schedules, box scores, play-by-play, player/team stats and tracking-adjacent fields. However, the current NHL Terms of Service Section 7 state that NHL Content and Services may be accessed/used/displayed only for non-commercial, informational, personal use. Without written authorization, the terms prohibit copying, reproduction, distribution, publication, database entry, display, modification, derivative works, transmission or other exploitation of NHL Content.

This creates a direct rights blocker for a commercial betting model using NHL-origin content. A public endpoint, no-key JSON response, open-source wrapper or cached copy does not grant rights. Do not ingest NHL-origin fields into the commercial MFQ database absent a documented permission or other valid rights basis.

### Independent alternatives

Open hockey datasets and research repositories are potential leads only. Before promotion, each needs:
- explicit dataset licence covering the actual data, not just code;
- commercial and betting-use permission;
- field-level upstream source lineage;
- season coverage and known missing games;
- timestamps and correction semantics;
- a demonstrably independent source family from the proposed Control.

No broad NHL dataset meeting all these conditions was confirmed in this pass. Do not treat ESPN, NHL API, SportsDataverse, fastRhockey, mirrors or wrappers as independent from one another without field-level upstream evidence.

## NBA

### Official NBA statistics

NBA Terms of Use Section 9 says NBA Statistics may be used only for legitimate news reporting or private, non-commercial purposes; it expressly prohibits use in connection with any gambling activity (including legal gambling activity), commercial products/services, or comprehensive regularly updated statistical databases absent express prior consent.

Therefore:
- NBA.com / NBA Stats-origin statistics are excluded from the commercial betting model absent express prior consent.
- NBA Stats endpoints remain excluded even if technically public.
- SportsDataverse/hoopR or another SDK does not remove upstream NBA restrictions.
- ESPN-derived or third-party copies must be traced to their actual upstream provider; do not call them independent if they merely republish NBA-origin statistics.

### Independent alternatives

BALLDONTLIE's public statement has been identified in prior research as allowing commercial/AI/betting use in principle, but the free tier previously reviewed did not expose the broad game/player statistics and injury fields needed for MFQ, and the underlying rights chain still needs field-level confirmation. It is not promoted here.

Any future NBA candidate must establish:
1. exact free tier fields and historical depth;
2. express commercial/betting rights for the data, not merely the API software;
3. upstream league/provider lineage and any restrictions;
4. independent Control source for the same metric;
5. reliable timestamps, corrections and stable IDs.

No qualified broad NBA Primary/Control pair is currently available.

## Tennis

### Narrow CC BY 4.0 candidate: ATP 2015 results sample

First-party dataset repository:
- https://github.com/livetennisapi/tennis-archive-sample
- Dataset card: https://huggingface.co/datasets/livetennisapi/atp-2015-results

The public repository describes a first-party export of 4,479 ATP men's singles matches in calendar year 2015, across 66 tournaments, in CSV and Parquet, licensed CC BY 4.0 with commercial adaptation permitted subject to attribution. Fields include tournament, round, surface, date, winner/loser, score and player rank/seed/age/height attributes as described by its data dictionary.

Limitations:
- one historical season only;
- men's ATP singles only;
- no WTA, Challenger, ITF or current-season coverage in this sample;
- no point-by-point, live scores, injuries, confirmed fitness, odds or line movement;
- sample is described as exported from the provider's historical archive, so a separate archive from the same provider is not an independent Control.

This is a plausible bounded historical schema/test fixture after exact repository commit, licence file and checksum are pinned. It is not enough for a production tennis model.

### Larger datasets found but blocked

- Live Tennis API point-by-point sample (173,571 matches indexed; ATP/WTA/Challenger/ITF; 2023–2026) is labelled CC BY-NC 4.0. Non-commercial restriction blocks commercial betting use.
- Jeff Sackmann ATP/WTA and Grand Slam point-by-point archives are CC BY-NC-SA 4.0. Non-commercial restriction blocks commercial use; share-alike does not cure the non-commercial condition.
- TennisMyLife 1967–2026 free CSV terms expressly limit use to personal, educational and non-commercial research and prohibit commercial model training/validation absent written permission.

### Tennis source decision

The 2015 sample can support a narrow historical parsing/feature test only after licence and provenance pinning. It cannot be used to claim full tennis coverage or current-form capability. Continue looking for official tournament/federation data released under CC BY 4.0, CC0 or equivalent commercial-use terms. A scoreboard or scraped tour page is not an open licence.

## Volleyball

### FIVB VIS

The FIVB VIS Web Service publishes a technical schema for volleyball and beach-volleyball entities, including tournaments, matches, teams, players, results, rankings, live scores and statistics. The API's public technical documentation does not itself grant commercial reuse rights.

FIVB Terms previously reviewed in the source audit restrict commercial exploitation, copying and derivative use absent prior written permission. Accordingly, FIVB-origin VIS content is not approved for the commercial betting model without a documented rights basis. A public WSDL/API, SDK or community wrapper does not change this decision.

### Free API plans

- Volleyball API: the free tier previously reviewed was limited to a narrow current-day/yesterday window and did not grant commercial use; historical and richer statistical fields were not available on the free tier.
- SportStatsAPI: free volleyball tier previously reviewed was non-commercial and did not provide the historical/player-stat depth needed.
- SportsDataverse does not document a volleyball module in the current Python package docs. Its presence in a sports data ecosystem must not be inferred.

### Alternative search direction

Continue searching for:
- national federation match sheets and official competition results with explicit open licences;
- university/research volleyball datasets with CC BY 4.0 or CC0 and documented upstream rights;
- open CSV/JSON match-result repositories with season-level coverage;
- independently maintained scorekeeping datasets that expose stable match/team/player identifiers.

For each, separate match results from rally-level data, lineups, rotations, player stats, injuries and odds. Do not use a synthetic volleyball dataset as observed match evidence or for real-world backtests.

## Primary / Control policy

For all four directions:
- a wrapper, SDK, mirror, repackaged CSV or second endpoint backed by the same upstream is not independent;
- assign source-family IDs at the field level;
- retain source timestamps, retrieval timestamps, original IDs, correction/version metadata and transformation lineage;
- where lineage is unknown, block the record;
- do not create Primary/Control pairs by counting different hosts or API routes.

## Cross-direction conclusion

The zero-cost research has identified narrow technical candidates, but **no new broad production-ready Primary/Control pair** for NHL, NBA, tennis or volleyball. This is a rights and independent-lineage gate, not a claim that no data exists online.

Current strongest bounded candidates across the full eight-direction audit remain:
- historical major-football results: WFD CC BY 4.0 subset, with row-level upstream provenance, subject to file validation;
- NFL: exact nflverse-data CC BY 4.0 releases excluding FTN;
- MLB: Retrosheet historical data under its stated commercial-use notice and required attribution;
- tennis: ATP 2015 first-party CC BY 4.0 sample, only as a narrow historical test fixture.

KHL and volleyball remain particularly constrained by upstream rights; NHL and NBA official-origin statistics are blocked for commercial betting use absent permission. These candidates are not yet production-approved.

## References

- NHL Terms of Service, Section 7: https://www.nhl.com/info/terms-of-service
- NBA Terms of Use, Section 9: https://www.nba.com/termsofuse
- Live Tennis API ATP 2015 sample: https://github.com/livetennisapi/tennis-archive-sample
- Live Tennis API ATP 2015 dataset card: https://huggingface.co/datasets/livetennisapi/atp-2015-results
- Live Tennis API point-by-point sample and CC BY-NC 4.0: https://doi.org/10.5281/zenodo.23018680
- Sackmann archive and CC BY-NC-SA 4.0: https://github.com/Aneeshers/tennis-sackmann-archive
- TennisMyLife data terms: https://stats.tennismylife.org/tennis-match-database
- FIVB VIS Web Service: https://www.fivb.org/VisSDK/VisWebService/webindex.html
- Volleyball API: https://volleyballapi.com/
- SportStatsAPI: https://sportstatsapi.com/developers/free-volleyball-api/

## Audit boundary

Research/documentation only. No API requests, account/key creation, data downloads, database writes, ingestion, source promotions, Render changes, deployments or merges were performed.
