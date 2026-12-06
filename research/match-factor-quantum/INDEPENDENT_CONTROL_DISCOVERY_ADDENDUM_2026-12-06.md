# Match-Factor — independent Control discovery addendum (2026-12-06)

## Scope and decision

This addendum records a further zero-cost public-source search across all eight fixed directions. It is a research note only. No datasets were downloaded, no API endpoints were called, no accounts or keys were created, no database or Render changes were made, and no source was promoted.

**Result: no new source qualifies as an independent, commercially/betting-cleared Control for any of the eight directions.** Several useful leads were found, but each fails on source independence, upstream rights, field coverage, or provenance.

## Eight-direction findings

| Direction | New lead / evidence | Why it does not qualify as independent Control | Current disposition |
|---|---|---|---|
| NHL | Puck Nightly publishes original xG/goalie analytics under CC BY 4.0; YesterScore documents historical Hockey Summary Project records and cross-checks recent scores against NHL schedules. | Puck Nightly expressly excludes underlying NHL feed rights from its licence; its model inputs include NHL public feeds. YesterScore uses NHL summaries/schedules for current-era games and does not publish a clear commercial reuse licence for HSP material. Neither is a field-matched, rights-cleared independent Control. | NHL remains **BLOCKED** pending written NHL rights or a separately sourced and licensed dataset. |
| NBA | Every Game Ever publishes a reproducible historical archive; Putting Up Numbers documents ESPN/hoopR and Eoin Moore sources; a CC0-labelled 2021–27 player-log dataset documents its lineage. | Every Game Ever says its internal source encyclopedia is internal-use/non-commercial. Putting Up Numbers uses ESPN via hoopR and Eoin Moore's Kaggle dataset; its CC BY 4.0 applies to its own calculations, not source data. The CC0-labelled player-log dataset explicitly says both its historical and daily sources derive from NBA.com and its use is non-commercial. NBA Terms §9 restrict gambling-related use of NBA Statistics absent express consent. | NBA remains **BLOCKED**. No alternative rights-cleared, independent broad source pair found. |
| KHL | KHL Sports Regulations describe an Official Game Report signed by the chief referee and scorekeeper, with scanned copies sent to each participating club and the League. | This establishes a distinct official recordkeeping artifact, not public availability or a licence to collect, publish, host or use the data commercially. KHL REST and Webcaster remain the same KHL source family. Club copies are a research lead only if a club independently publishes them under reusable terms. | KHL remains **BLOCKED** pending written rights and an independent public Control. |
| Major football | WFD historical results subset (CC BY 4.0) remains the strongest bounded open historical lead; openfootball is CC0. | WFD row-level lineage shows many rows derive from openfootball; those cannot be paired as independent sources. A genuinely separate federation/competition match-sheet source with explicit commercial reuse rights has not yet been qualified. | **CONDITIONAL historical results only**; no independent Control. |
| Tennis | New archival mirrors of ATP/WTA and Grand Slam point-by-point data document broad coverage through 2026. | Mirrors preserve Jeff Sackmann's CC BY-NC-SA 4.0 licence; they add no rights and are non-commercial. Live Tennis API point-by-point public sample is CC BY-NC 4.0. ATP 2015 CC BY 4.0 remains a narrow test fixture, not a second source. | **CONDITIONAL ATP 2015 test fixture only**; broad/live tennis remains blocked. |
| American football (NFL + NCAA Football) | Official NCAA/NFL gamebooks and box-score archives remain plausible independent record candidates; nflverse provides exact CC BY 4.0 release families (excluding separately licensed FTN assets). | Official gamebooks are competition-origin records, and a public PDF does not by itself establish commercial/betting reuse rights or machine-readable completeness. NCAA Football/CFBD rights must be audited separately from NFL. No second independently sourced field-matched dataset has passed rights and lineage checks. | **CONDITIONAL NFL historical data candidate**; NCAA remains blocked pending field-level rights and provenance. |
| Volleyball | Mendeley Match Score Dataset covers 12 team sports including volleyball and basketball under a declared CC BY 4.0 dataset licence; a separate U16 volleyball study dataset is CC BY 4.0. | The Mendeley dataset says it was scraped from Wikipedia; that makes it unsuitable as independent match evidence until row-level upstream provenance and the underlying Wikipedia share-alike obligations are resolved. The U16 dataset has only 58 anonymised aggregate matches, with no identifiable dates, teams or player records, so it cannot serve as a match-level Control. Sport Eden Elo remains a derived-rating lead with insufficient match-result lineage. | Volleyball remains **BLOCKED**; no broad real-match Control qualified. |
| MLB | Retrosheet continues to provide game-level CSV and play-by-play records; Baseball Cube and other archives expose historical box scores. | Baseball Cube explicitly says its historical box scores come from Retrosheet; this is a mirror/derived presentation, not an independent Control. Retrosheet itself remains a viable historical Primary candidate with its required prominent notice, but a separate field-matched source is not qualified. | **CONDITIONAL historical Primary candidate**; no independent Control. |

## Detailed source notes

### NHL
- Puck Nightly's data licence says its original analytics (xG, ixG, GSAx, high-danger save percentage and related datasets) are CC BY 4.0 for commercial reuse with attribution.
- The same licence explicitly says NHL public-feed scores, play-by-play and rosters retain their own terms and are not licensed by Puck Nightly. This prevents treating the CC BY 4.0 analytics licence as a blanket licence to the underlying NHL-derived record.
- YesterScore cites The Hockey Summary Project for historical scoring details, but also checks final scores and links against NHL schedules; its 2026–27 segment uses the NHL public score API. No clear reusable commercial licence for HSP content was identified.
- Do not use either as a qualified Control until exact field lineage and rights are independently established.

### NBA
- Every Game Ever's public dataset is deterministic derivations from a historical NBA/BAA record, but its own DATA-LICENSE states that the internal encyclopedia feeding the pipeline is internal-use/non-commercial.
- Putting Up Numbers attributes player lines from 1993–94 onward to ESPN box scores and schedules via hoopR, and older games to Eoin A. Moore's Kaggle data. Its own CC BY 4.0 does not cover those source datasets.
- The Hugging Face NBA player-game-log dataset labelled CC0 states that both the historical backfill and daily refresh derive from NBA.com, and says the CC0 label covers upstream Kaggle packaging rather than NBA underlying terms. It is also published for non-commercial personal portfolio use.
- These examples reinforce that dataset-level CC0/CC BY declarations cannot override upstream league restrictions.

### KHL
- The 2025 KHL Sports Regulations describe the Official Game Report workflow: scorekeeper and chief referee verify/sign the report, and scanned copies are sent to both participating clubs and the League.
- This is a plausible independent *record artifact* only if a club or another authorised holder publishes its copy with explicit reusable rights. The regulation itself does not grant those rights.
- Keep KHL REST and Webcaster under one source-family identifier; shared game/player/tournament IDs demonstrate common KHL lineage.

### Major football
- WFD v1.0.0 remains a useful historical results dataset with per-row upstream source, URL and licence fields.
- WFD rows sourced from openfootball are not independent from openfootball. Pairing those records would create false corroboration.
- Prioritise competition/federation match sheets only where the actual publisher, licence, timestamps, match identifiers and correction process are documented.

### Tennis
- The newly surfaced ATP/WTA archive mirrors explicitly preserve CC BY-NC-SA 4.0 from Jeff Sackmann. The mirror does not create new rights.
- The Live Tennis API public point-by-point dataset is CC BY-NC 4.0, so it is non-commercial.
- The ATP 2015 CC BY 4.0 sample remains a bounded schema/test fixture candidate, not a live feed and not independent of its own provider archive.

### American football
- Keep nflverse-data exact releases separate from the broader project family; exclude FTN assets unless share-alike obligations are expressly accepted.
- NCAA Football is not a ninth direction; it remains inside American football but needs its own rights and lineage gate.
- Official NCAA school/conference gamebooks may be a useful source-discovery path, but no broad reusable archive was qualified in this pass.

### Volleyball
- The Mendeley team-ball-sports dataset declares CC BY 4.0 but states that its match rows were scraped from Wikipedia. Do not treat it as an independently observed scorekeeper source; resolve source-row provenance and share-alike issues first.
- The 58-match U16 study dataset is anonymised and aggregated, without identifiable dates, teams or player records. It is useful for reproducing that paper's aggregate analysis only, not for match-level team form or a Control.
- Sport Eden Elo remains an unqualified derived feature: no sufficiently documented match-level upstream, timestamps, stable match IDs or reproducible correction lineage.

### MLB
- Retrosheet's 2026 release includes historical event and box-score coverage, but its own documentation describes gaps and deduced records in some seasons. Preserve provenance and the required prominent copyright notice.
- Baseball Cube explicitly credits Retrosheet as the source of historical box scores since 1957. It is not independent from Retrosheet for those records.
- Do not count MLB Stats API and Baseball Savant as independent sources where both are MLB-origin.

## Operational next steps

1. Keep all eight directions in the audit matrix; do not silently drop a blocked sport.
2. For KHL, search only for independently published club/partner official game sheets with explicit reusable rights; do not scrape private club copies or infer permission from their existence.
3. For NFL/NCAA, enumerate public school and conference gamebook archives, then inspect their terms and exact source of each stat field.
4. For football, map WFD rows to their actual upstream families and identify competitions with a separate federation/competition score record.
5. For volleyball, continue searching national federation/league match reports with explicit open licences; reject synthetic, anonymised-without-match-keys, and Wikipedia-scraped datasets as Controls.
6. For tennis, seek a commercially licensed match-result source with point-level or match-level provenance; do not reuse non-commercial archives in the commercial model.
7. For NHL/NBA, preserve the current blockers unless a clear written permission or independently sourced, rights-cleared alternative is found.
8. For MLB, seek a second independently collected historical game record; do not use Retrosheet mirrors as Controls.
9. No candidate becomes model-eligible until exact field lineage, timestamps, identifiers, corrections, rights, and an independent same-field Control all pass.

## References

- NHL Terms of Service: https://frontend.d3.nhle.com/info/terms-of-service
- Puck Nightly data licence: https://pucknightly.com/data-license
- YesterScore references: https://yesterscore.com/references
- NBA Terms of Use: https://www.nba.com/termsofuse
- Every Game Ever data licence: https://github.com/roham/every-game-ever/blob/main/docs/DATA-LICENSE.md
- Every Game Ever data coverage: https://github.com/roham/every-game-ever/blob/main/docs/DATA-COVERAGE.md
- Putting Up Numbers NBA data sources: https://puttingupnumbers.com/nba/data/
- NBA player game logs dataset and provenance: https://huggingface.co/datasets/cbratkovics/nba-game-logs
- KHL Sports Regulations 2025: https://www.khl.ru/documents/KHL_sports_regulations_2025_eng.pdf
- WFD historical results: https://huggingface.co/datasets/mattcrawford/world-football-match-results
- Jeff Sackmann archive mirror and licence: https://github.com/Aneeshers/tennis-sackmann-archive
- Live Tennis API point-by-point public sample: https://doi.org/10.5281/zenodo.23018680
- Mendeley Match Score Dataset: https://data.mendeley.com/datasets/2pt4vmyf27/1
- U16 volleyball study dataset: https://portalinvestigacion.um.es/documentos/6a567359c8c0812a2f6ec608?lang=en
- Retrosheet CSV downloads: https://retrosheet.org/downloads/csvdownloads.html
- Retrosheet game collection: https://retrosheet.org/
- Baseball Cube historical box scores: https://www.thebaseballcube.com/content/box_main/

## Audit boundary

Research/documentation only. No paid services, paid API calls, account/key creation, data downloads, API requests, ingestion, database writes, source promotions, Render changes, deployments or merges.


## Targeted follow-up: NFL and NCAA football archives

A narrower search found primary record repositories, but not a reusable independent Control:

- NFL Support confirms that each NFL.com Game Center offers a downloadable official Game Book PDF containing scores and statistics. The PDF itself states that it is copyrighted by the NFL, is supplied expressly to assist media coverage, and that any other use is prohibited without written permission. Therefore public visibility does not qualify it for Match-Factor commercial/betting ingestion.
- NFL Game Books are also described as an immediate post-game snapshot that may differ from final official stats after scoring corrections. Even with rights, they would need a separate final-stat reconciliation rule.
- NCAA's official football statistics and records site exposes FBS/FCS/Division II/III historical rankings and season records, including archives back to 1987 and 1990s. This is a valuable verification/reference path, but the page is copyright NCAA and links to official NCAA-origin data; no commercial/betting reuse licence was established.
- SportsDataverse's NCAA MFB data producer documents the chain `stats.ncaa.org -> raw repo -> normalized repo -> SportsDataverse releases`. Its CC BY 4.0 covers SportsDataverse's own collection/cleaning/joining/modeling rights, not source rights. It is not independent from NCAA stats.
- Putting Up Numbers' college-football archive claims CC BY 4.0 for its own 3,718 rows of corrections, rulings and research, but its underlying game-results sources include James Howell, Warren Repole, CollegeFootballData.com, ESPN via cfbfastR, school box scores and Wikipedia. The dataset may help locate disputed or missing historical games; it is not a broad, independent match-level Control without row-level lineage and source-rights checks.
- CollegeFootballDigest explicitly says its game results come from CollegeFootballData.com; its own CC BY 4.0 covers computed metrics, not republished scores or box scores. It is therefore not a separate raw-results Control for CFBD.

**Decision:** keep NFL historical releases via exact nflverse-data files as the bounded open candidate; block NFL Game Books absent written permission. Keep NCAA Football separate within the American-football direction and blocked for commercial ingestion until exact source rights are documented. Do not count NCAA official stats, SportsDataverse's NCAA release, or CFBD-derived archives as independent from their documented upstreams.

Additional references:
- NFL Game Books access instructions: https://support.nfl.com/hc/en-us/articles/35869678028180-Game-Books
- Example NFL Game Book copyright/use restriction: https://static.clubs.nfl.com/image/upload/packers/yg93t1h9kgzmqgjmcj5r
- NCAA football statistics archive: https://www.ncaa.org/championships/statistics-and-records/football/
- SportsDataverse NCAA MFB data producer and lineage: https://github.com/sportsdataverse/ncaa-mfb-football-data
- Putting Up Numbers college-football data and provenance: https://puttingupnumbers.com/cfb/data/
- CollegeFootballDigest source and rights notes: https://collegefootballdigest.com/data


## Targeted follow-up: additional historical and cross-sport leads

### NHL — NHLData CC0 package
- CRAN package `NHLData` declares CC0 and describes season-level NHL game scores, with fields including date, home/away teams, goals for/against, goal difference, overtime and tie flags. Documentation shows season-specific datasets.
- This is a new *historical score-table candidate*, but its package documentation does not identify the original record source, collection method, per-row provenance, correction history or whether all seasons are complete. CC0 on the package is not sufficient evidence that the author had authority to relicense underlying league-derived records.
- It is not an independent Control until source lineage and rights are established. Do not treat it as an approved alternative to NHL-origin content.

### Volleyball — broad historical match-score dataset
- The 2024 Elsevier Data in Brief article documents a Mendeley dataset of match scores across 12 team sports, including volleyball, basketball and ice hockey.
- The article states that rows were obtained by scraping Wikipedia pages and contain edition year, team names, scores and winner. This may be useful for exploratory historical coverage mapping, but it is not an independently observed scorekeeper source. Wikipedia-derived records introduce upstream attribution/share-alike and page-level provenance requirements; it also lacks the detailed set/rally/lineup fields needed by our model.
- The separate Volleyball API claims match-level records since 2001 with set scores, duration, venue, attendance and referees, but its docs show the full archive endpoints are available on paid plans; only the narrow yesterday endpoint is available on every plan. This fails the strict zero-budget requirement for archive use. No download or API request was made.

### Tennis — source registry is not a commercial grant
- Open Tennis Data v3 publishes a per-source registry with source URL, terms URL, attribution, allowed uses, policy state, parser version, review date and checksum. Its own licence notice explicitly says the combined dataset is not represented as commercially reusable; Sackmann remains non-commercial, and WTA/TV automation is blocked without written permission.
- This is a strong *provenance engineering reference*, not an eligible source. It reinforces the requirement to gate every row by the exact source's rights rather than applying one repository licence to mixed-source data.
- The Live Tennis API point-by-point public sample includes a large match index and a separately timestamped live-observed subset, but the deposited dataset is CC BY-NC 4.0. Its provenance detail does not cure the non-commercial restriction.

### Football — cross-checking is not automatically independent or cleared
- BISys Sports describes a three-way match-result cross-check using OpenFootball, OpenLigaDB and Football-Data.org. This is a useful candidate discovery map, but Football-Data.org's source terms and exact row provenance must be qualified before use; OpenFootball and OpenLigaDB also need per-competition lineage analysis. Majority voting alone does not establish independence.
- The same methodology page states that its NFL statistics use nflverse and its NBA/MLB categories do not establish independently licensed Control sources. Do not adopt another site's majority-vote result as a rights grant or independent-source proof.

### MLB / NBA / NFL / NHL — cross-sport Parquet archive
- Sportsleader publishes Parquet releases for games, team box scores, team game stats and rosters across MLB, NBA, NFL, NHL and NCAA football, with season coverage and SHA-256 manifest metadata.
- Its source documentation says these releases are chiefly ESPN-derived, and the repository has no broad rights grant for ESPN/upstream league material. The archive is useful for understanding coverage, schema and reproducible file pinning only; it is not an independent Control and must not be ingested into the commercial model absent rights review.

## Updated decision

No newly discovered source qualifies as an independent, same-field, rights-cleared Control. The only new NHL lead is a CC0-labelled historical package with unknown upstream lineage. The volleyball match-score dataset is Wikipedia-derived and too shallow for the model. The tennis registry is useful as an engineering pattern but explicitly does not clear commercial use. The volleyball full archive is paywalled, so excluded under the zero-budget rule.

Additional references:
- NHLData CRAN package manual: https://cran.r-universe.dev/NHLData/doc/manual.html
- NHLData source package: https://github.com/cran/NHLData
- Match score dataset for team ball sports (Elsevier): https://www.sciencedirect.com/science/article/pii/S2352340924005924
- Volleyball API results and plan availability: https://volleyballapi.com/documentation/results-and-sets
- Open Tennis Data v3 source/rights registry: https://github.com/ryantjx/tennis-match-data/blob/main/DATA_LICENSE.md
- Live Tennis API public sample catalogue: https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454
- BISys source methodology: https://bisyssports.com/en/sources-and-methodology
- Sportsleader Parquet coverage and schema: https://github.com/WalrusQuant/sportsleader-data



## Targeted follow-up: volleyball scorekeeping systems and rights boundary

### Openvolley / DataVolley / eScoresheet
- Openvolley publishes MIT-licensed software for reading and analysing DataVolley scouting files. The parser documentation exposes rich match metadata and per-set results, including match date/time, competition, match number, venue, referees, teams, intermediate set scores, final set scores and set duration.
- The software licence applies to the parser code, not automatically to the underlying scouting files, match observations, team/player information or competition records. No broad open commercial licence for third-party DataVolley files was established in this pass.
- Openvolley eScoresheet is an open-source GPL-3.0-or-later scoring application with a scoresheet database and official PDF score-sheet generation. Its software being open source does not establish that its hosted database is public, exportable, independently sourced, or licensed for betting/commercial reuse.
- CEV Champions League's official 2021 communication states that CEV retains exclusive rights to distribute and market e-Scoresheet/DataVolley match data for betting purposes, and prohibits non-CEV-approved gathering of data for commercial purposes. This is a strong competition-specific rights blocker; do not treat the public match display or a DataVolley file parser as permission.
- Decision: Openvolley is a useful *technical parser/format lead* only. CEV match data is **BLOCKED** for independent commercial/betting collection absent CEV approval. No source promotion.

### Volleyball API — clarify free access versus commercial rights
- Current provider documentation advertises a free key for a narrow allowance (yesterday/today matches and limited calls); it separately says commercial products, including betting, are supported on paid plans.
- The archive endpoints and full historical/rally/player coverage are not a zero-cost commercial entitlement. Do not use the free tier for commercial/betting model ingestion or assume that a technically callable endpoint grants the paid-plan rights.
- Decision unchanged: excluded under the strict zero-budget + commercial-rights gate.

### Updated volleyball conclusion
No zero-cost, commercially cleared, independently sourced volleyball Primary/Control pair has been qualified. Keep Volleyball **BLOCKED**. Openvolley/DataVolley can inform future local file parsing if Match-Factor later obtains files lawfully from a source with explicit reuse rights; CEV's betting-data exclusivity must be respected.

Additional references:
- Openvolley organisation and parser projects: https://github.com/openvolley
- DataVolley parser match/set fields: https://datavolley.openvolley.org/reference/dv_read.html
- Openvolley eScoresheet repository and software licence: https://github.com/Lucanepa/openvolley
- CEV Champions League 2021 Official Communication, Data Collection & Rights (PDF, p. 13): https://championsleague.cev.eu/media/pjqpqrpo/cev-champions-league-volley-2021-official-communication-web.pdf
- Volleyball API free access and commercial-plan statement: https://volleyballapi.com/
- Volleyball API endpoint/plan matrix: https://volleyballapi.com/documentation/results-and-sets

Audit boundary unchanged: documentation only; no API calls, account creation, downloads, ingestion, database writes, source promotions, Render changes, deployments or merges.


## Further targeted discovery pass — 2026-12-06

This pass searched all eight fixed directions for zero-cost independent observations and explicit commercial reuse rights. Findings below are discovery leads only; no source is promoted to Primary, Control, or production eligibility.

### Volleyball — large archive, but plan/rights gate remains

- Volleyball API's current coverage page advertises 525,689 matches across indoor and beach volleyball, 16,989 competitions and 13.5 million rallies across 84,451 matches since 2019. It describes national-league coverage across 27 countries and match-level set/rally/player figures.
- Its results documentation says historical match lookup can cover every finished match since 2001, with set scores, duration, venue, attendance and referees. However, endpoint availability and broad archive coverage do not establish that the full historical archive is available on the free tier or that free access permits commercial/betting use. The provider's plan/rights terms must govern.
- Prior audit of provider plan terms established that free access is limited and commercial use is not included in the free plan; archive and richer coverage are paid. This remains excluded under the strict zero-budget rule.
- Decision: **BLOCKED**. Record this as a high-value coverage lead only, not a free commercial Primary or Control.

### NHL — plainhockey is NHL-origin, not independent Control

- Plainhockey describes itself as an independent fan project and provides a substantial historical archive (70,309 games across 108 finished seasons, including box scores and modern play-by-play/shot/shift fields).
- Its own data page explicitly states “Data © NHL” and requests attribution/linking. The archive is therefore a downstream presentation of NHL-origin records, not an independently observed scorekeeping source.
- It does not cure NHL Terms §7 restrictions or provide a separately documented commercial/betting rights grant.
- Decision: assign to NHL_OFFICIAL source family; **not independent Control; blocked for commercial betting use absent permission**.

### Major football — Football Charts 92-league dataset

- NLM Dataset Catalog lists a Zenodo dataset “Football Match Results and Goal Timing, 92 Leagues (2023–2026)” under CC BY 4.0. It reports 76,991 completed matches from 92 leagues in 42 countries, February 2023–July 2026, with half-time/full-time scores and goal minutes.
- The listed fields include league/country/season, match date and UTC kickoff, teams, HT/FT result, goals, first-goal time and all goal times.
- The catalogue's summary establishes the claimed licence and scope, but this pass did not establish the underlying scorekeeper/source lineage, collection method, correction policy, exact canonical archive checksum, or field-level upstream rights.
- Decision: **UNQUALIFIED CANDIDATE** pending provenance/rights/technical validation. CC BY 4.0 at the dataset level alone does not establish independence from WFD/openfootball or prove that every upstream fact is commercially reusable.

### Volleyball — Lehigh/Mendeley multi-sport score dataset

- Mendeley Data describes a CC BY 4.0 match-score dataset covering 12 team-ball sports including volleyball, basketball and ice hockey.
- Its documentation says records were scraped from Wikipedia pages and contain team names, scores and winner (later version adds competition year).
- The dataset is therefore not an independent event observer. It inherits Wikipedia source lineage and offers only shallow score fields; it cannot serve as independent Control against a source whose underlying score was also taken from Wikipedia.
- Decision: **not a Control**. Any use would require separate share-alike/source-rights and row-level provenance analysis; no promotion.

### Tennis — current broad samples still fail the commercial gate

- The Live Tennis API public point-by-point sample covers 173,571 completed ATP/WTA/Challenger/ITF matches (2023-01-01 to 2026-08-13), with point sequences for about 98%; a subset is described as live-observed with UTC timestamps.
- The NLM catalogue lists the sample licence as CC BY-NC 4.0. The provider's research page also limits free access to non-commercial academic research/teaching. This remains excluded from the commercial betting model.
- The Sackmann archive mirror covering ATP/WTA through 2026 and Grand Slam point-by-point 2011–2024 retains the original CC BY-NC-SA 4.0 licence; a mirror adds no rights.
- A newly indexed commercial-looking tennis dataset site advertises a CC BY 4.0 30-day sample and large historical tables with Elo, stats and odds. This pass did not establish a verifiable legal entity, exact upstream source rights, canonical licence file for each data table, or whether the claimed sample licence covers all fields (especially odds). Do not treat marketing claims as a rights clearance.
- Decision: no new tennis source promoted; broad point data remains **BLOCKED** under NC terms; any claimed CC BY sample remains **UNQUALIFIED** until primary-source provenance and licence are independently verified.

### NFL — Kaggle repackage is not an independent Control

- A Kaggle dataset advertises NFL play-by-play 2015–2025 under CC BY 4.0, but its description says it is cleaned from nflfastR-standardized data via nfl-data-py.
- That lineage is the nflverse family, not a second independently observed event source. The dataset-level licence claim does not make it an independent Control or override upstream rights/attribution conditions.
- Decision: keep under NFLVERSE source family; not independent Control.

### MLB — paid Retrosheet wrapper excluded

- Penny Records advertises an MLB historical database sourced from Retrosheet, with computed season totals/standings/Elo, but prices access per call.
- It is outside the zero-budget rule and is a downstream Retrosheet derivative, not an independent Control.
- Decision: excluded; Retrosheet remains the underlying historical candidate with its own required attribution notice.

### Eight-direction disposition after this pass

1. **NHL** — no new independent, rights-cleared Control; plainhockey is NHL-origin.
2. **NBA** — no new source qualified; NBA official-statistics gambling restriction remains.
3. **KHL** — no new independent source qualified; KHL REST/Webcaster remain one source family, publication rights unresolved.
4. **Major football** — new 92-league CC BY 4.0 dataset is an unqualified provenance lead only; WFD remains historical candidate with row-level CC0 upstream provenance.
5. **Tennis** — broad point data remains non-commercial; no new commercial source qualified.
6. **American football (NFL + NCAA Football)** — Kaggle nflverse repackage is same source family; NCAA rights gap unchanged.
7. **Volleyball** — large archive technically exists but free commercial rights not established; Wikipedia-derived multi-sport scores are not independent.
8. **MLB** — paid Retrosheet wrapper excluded; no independent free Control qualified.

**Global conclusion unchanged:** no new fully qualified independent Primary/Control pair was found in this pass. No dataset was downloaded, no API called, no account/key created, no data ingested, no database or Render changes, no source promotion, and no PR merge.

Additional references:
- Plainhockey data/credits and archive: https://plainhockey.com/data
- Volleyball API coverage: https://volleyballapi.com/coverage
- Volleyball API results and sets: https://volleyballapi.com/documentation/results-and-sets
- Football Charts 92-league dataset record: https://doi.org/10.5281/zenodo.23348754
- NLM catalogue record for Football Charts: https://datasetcatalog.nlm.nih.gov/dataset?q=0003372451
- NLM catalogue record for Live Tennis API sample and CC BY-NC 4.0 rights: https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454
- Live Tennis API research terms: https://livetennisapi.com/data/academic
- Sackmann archive mirror and licence: https://huggingface.co/datasets/Aneeshers/tennis-sackmann-archive
- Mendeley multi-sport score dataset: https://data.mendeley.com/datasets/compare/2pt4vmyf27
- NFL Kaggle dataset lineage: https://www.kaggle.com/prestongrinstead/nfl-play-by-play-2015-2025-cleaned
- Penny Records Retrosheet derivative: https://pennyrecords.com/datasets/baseball
- Tennis dataset marketing page (unqualified lead only): https://tennisdataset.com/


---

## Targeted follow-up — NBA, NFL and major-football open-data leads (2026-12-06)

This pass checked whether newly surfaced datasets add an independently observed source or a rights-cleared Control. It does not.

### NBA — Eoin Moore historical archive: upstream restriction remains decisive

- Eoin A. Moore's Kaggle archive is advertised as CC0 and covers historical NBA box scores/results from 1947 onward; third-party catalogue metadata reports a large, frequently updated archive.
- A downstream dataset's provenance note identifies the Eoin Moore archive as the historical source and explicitly states that its records are derived from NBA.com box scores. The same note warns that its CC0 label covers the Kaggle packaging, not NBA's underlying terms, and restricts that downstream use to non-commercial personal study.
- A separate NBA data-source page also identifies Eoin Moore's archive as a source of pre-1993-94 player-game rows and old final scores, but does not establish an independent original scorekeeper or an NBA gambling-use permission.
- Therefore: do not treat the CC0 label as clearing NBA-origin facts for Match-Factor's betting-related commercial model. Do not count this archive as an independent Control against NBA-origin data. NBA remains **BLOCKED** absent an explicit rights basis and a genuinely independent source.

References:
- https://puttingupnumbers.com/nba/data/
- https://www.kaggle.com/datasets/eoinamoore/historical-nba-data-and-player-box-scores
- https://huggingface.co/datasets/cbratkovics/nba-game-logs
- https://huggingface.co/cbratkovics/nba-stat-predictor

### NFL — AIDb is a useful free historical derivative, not a second source family

- AIDb's NFL results dataset advertises 7,443 completed games from 1999 onward, daily refresh, stable game identifiers, scores, closing spread/total, venue/weather and other schedule fields.
- Its source declaration is explicit: nflverse-data schedules games.csv from Lee Sharpe's nfldata, plus nfldata team names. It identifies CC BY 4.0 and requires attribution.
- This is useful as a free, readily queryable historical results/market-line candidate, but it is a derivative of the existing NFLVERSE/NFLDATA family. It is not independent Control to nflverse. The source page also notes that the broader nflreadr package warns NFL data belongs to its respective owners; retain the upstream rights caveat for any NFL-derived fields.
- Decision: record as **NFLVERSE/NFLDATA-family convenience derivative**, not independent Control. Any future use must pin exact source release and separate score, spread/total, weather and team-name lineage and rights.

References:
- https://aidb.si/d/nfl-games
- https://aidb.si/sources
- https://github.com/nflverse/nfldata
- https://github.com/nflverse/nflverse-data

### Major football — Cornerflick open files: compilation licence is not an upstream data licence

- Cornerflick publishes per-match JSON/CSV and per-season results files. Its data page describes match-feed fields including scores, event timelines, lineups, team statistics, venue, matchday and referee, with dated post-match correction notes and per-file refresh metadata.
- Cornerflick states that its published compilation is CC BY 4.0 and may be reused commercially with attribution. Critically, it also says this licence covers only its compilation (selection, structure and annotation); underlying match facts come from third-party data providers, whose terms remain applicable.
- Its editorial standards say live scores, lineups and statistics come from established providers and are labelled, but the reviewed public data page does not identify the provider/upstream licence per field. The general terms warn that live data is third-party supplied and may be delayed or inaccurate.
- Decision: **UNQUALIFIED lead**. Do not promote to Primary/Control or model-eligible until provider identity, field-level upstream lineage, provider terms, commercial/betting rights, retention and redistribution conditions are disclosed and verified. CC BY on the compilation alone is insufficient.

References:
- https://cornerflick.com/data
- https://cornerflick.com/editorial-standards
- https://cornerflick.com/terms
- https://cornerflick.com/about

### Major football — Football Charts 92-league dataset: licence known, source lineage not yet known

- The Zenodo/NLM record describes 76,991 completed matches from 92 leagues in 42 countries (February 2023–July 2026), including half-time/full-time scores and goal minutes, under CC BY 4.0.
- The reviewed catalogue record identifies the dataset author and licence, but does not disclose the original match-feed provider, field-level upstream lineage, correction protocol or independent observation process.
- Decision: **UNQUALIFIED historical candidate**. CC BY 4.0 is a useful licence signal but does not by itself establish rights in upstream match-feed data or source independence. Keep separate from WFD/openfootball until per-row source evidence is available.

References:
- https://doi.org/10.5281/zenodo.23348754
- https://datasetcatalog.nlm.nih.gov/dataset?q=0003372451

### Eight-direction status after this pass

1. **NHL** — no new rights-cleared independent source; NHL-origin mirrors remain in the NHL family.
2. **NBA** — Eoin Moore/Kaggle archive is NBA.com-derived; CC0 packaging does not clear underlying NBA gambling-use restrictions. **BLOCKED**.
3. **KHL** — no new source; KHL REST and Webcaster remain one family, with publication/hosted-use rights unresolved.
4. **Major football** — Cornerflick and Football Charts are new unqualified leads; neither has verified upstream rights/field lineage. WFD remains the strongest bounded historical candidate, subject to file validation and independent Control.
5. **Tennis** — no new commercial-use source; broad point-by-point datasets reviewed remain non-commercial or unqualified.
6. **American football (NFL + NCAA Football)** — AIDb adds a useful NFL historical view but is downstream of nflverse/nfldata, not independent Control; NCAA rights gap unchanged.
7. **Volleyball** — no new rights-cleared source; FIVB/CEV restrictions and free-tier noncommercial terms remain blockers.
8. **MLB** — no new independent free Control; Retrosheet remains the bounded historical candidate with required attribution.

**Conclusion:** no new independent, rights-cleared Primary/Control pair was found. No candidate is promoted. This update is documentation-only: no dataset downloads, API calls, account/key creation, database writes, ingestion, Render changes, deployments or merges.


---

## Targeted follow-up — NHL historical independent archive (2026-12-06)

### Hockey Summary Project (HSP): strongest new NHL historical Control lead

Primary project page:
- https://hsp.flyershistory.com/
- Game lookup: https://www.flyershistory.com/cgi-bin/hspgames.cgi

What is established by the project's own published terms and description:
- HSP began in 2001 as a volunteer, collaborative archive with the stated principle "By researchers. For researchers."
- It describes its records as vintage NHL game summaries compiled from newspaper accounts and official game sheets.
- It provides scores for every regular-season game from 1917-18 through 2008-09; for most seasons, summaries include goals, scorers, assists, event times, penalties, goaltenders, rosters, attendance, officials and three stars.
- HSP explicitly allows free use of its data, including production of a commercial product, provided the end product prominently reproduces its complete required copyright/attribution statement. It also disclaims accuracy guarantees and liability.
- A downstream hockey-history project independently documents that it uses HSP for pre-2009-10 games and describes the archive's newspaper/official-sheet collection method. That downstream account also reports cross-checking season player goal totals and team records against NHL totals; this is useful corroboration of scope, not a substitute for validating individual records.

Match-Factor disposition:
- **Promote only to an NHL historical independent-source candidate for 1917-18–2008-09**, not to production Primary or Control yet.
- It is materially different from NHL API / NHL-origin mirrors because the archive is collaboratively compiled from newspaper accounts and game sheets. Do not equate its data lineage with NHL API merely because some source documents are official sheets.
- Before a same-field Control qualification, we still need: record-level or season-level source traceability; stable game identifiers and date/team reconciliation; correction/version history; completeness flags; and field-by-field agreement/error rates against a separate historical source.
- The published terms do permit commercial use subject to the mandatory full notice, but they disclaim accuracy. Preserve that notice in any permitted downstream product and do not claim HSP guarantees correctness.
- Coverage ends at 2008-09. It does not solve current NHL schedules, live play-by-play, modern lineups, confirmed starting goalies, injuries or odds.
- Do not use a third-party republisher as proof of a separate independent source if it simply republishes HSP.

Related independent hockey archive:
- Hockey Databank publishes historical hockey data and explicitly allows commercial product use subject to its own required copyright notice. Its own README establishes the terms, but this pass did not establish field-level overlap with HSP or record provenance sufficiently to count it as a second independent Control.
- Reference: https://github.com/rippinrobr/hockey-databank
- Treat Hockey Databank as a **separate qualification lead**, not an already qualified Control.

References:
- HSP project description and commercial-use conditions: https://hsp.flyershistory.com/
- HSP game lookup: https://www.flyershistory.com/cgi-bin/hspgames.cgi
- Independent description of HSP source method and coverage: https://hockey.nathanite.com/credits
- Hockey Databank terms and archive README: https://github.com/rippinrobr/hockey-databank

### Updated eight-direction disposition

1. **NHL** — new HSP historical independent-source candidate for 1917-18–2008-09, commercial use allowed with mandatory attribution; not yet a qualified same-field Control and no current-season coverage. Modern NHL-origin data remains rights-blocked.
2. **NBA** — Eoin Moore archive remains NBA.com-derived; CC0 packaging does not clear underlying NBA gambling-use restrictions. **BLOCKED**.
3. **KHL** — no new independent source; KHL REST/Webcaster remain one family, publication/hosted-use rights unresolved.
4. **Major football** — Cornerflick and Football Charts remain unqualified upstream-lineage leads; WFD remains the strongest bounded historical candidate, pending file validation and independent Control.
5. **Tennis** — no new commercial-use source; broad point-by-point datasets reviewed remain non-commercial or unqualified.
6. **American football (NFL + NCAA Football)** — AIDb remains a downstream nflverse/nfldata convenience derivative, not independent Control; NCAA rights gap unchanged.
7. **Volleyball** — no new rights-cleared source; FIVB/CEV restrictions and free-tier noncommercial terms remain blockers.
8. **MLB** — Retrosheet remains the bounded historical candidate with required attribution; no new independent free Control.

**Conclusion:** HSP is the first materially stronger NHL historical independent-source lead in this discovery sequence, but no complete independent Primary/Control pair is yet qualified across the eight directions. No source is promoted to production. Research/documentation only; no downloads, API calls, account/key creation, ingestion, database writes, Render changes, deployments or merges.


---

## Targeted follow-up — zero-cost independent-source search (2026-12-06, second pass)

This pass focused on finding independently collected, commercially reusable same-field records. It did not download datasets or call any sports-data API.

### Major football — martj42 international results: a narrow independent-source lead

- Mon Sport Info's international-results catalogue lists 61,170 men's and women's national-team matches from 1872 onward, with date, teams, score, competition, venue and neutral-ground fields. It identifies the underlying source as `martj42/international_results` and declares CC0-1.0.
- A separate data-source register at LeagueStats lists `martj42/international_results` and `OpenFootball football.json` as distinct CC0 inputs, while documenting that its own club-league results are imported from OpenFootball and that its international results come from martj42.
- This is a useful **narrow national-team historical Control lead** against an independently sourced national-team results dataset, but independence is not yet proven merely because repository names differ. Need inspect martj42's collection method and row-level overlap against WFD/OpenFootball; pin exact commit/file/checksum; compare date, teams, competition and score fields; document missing/duplicate/neutral-venue handling and corrections.
- It does not cover club leagues, live fixtures, lineups, injuries, event data or odds. Do not generalise this lead to all major football.
- Decision: **UNQUALIFIED, promising limited-scope lead**. No source promotion.

References:
- https://www.mon-sport-info.com/en/catalogue/football-results-intl
- https://github.com/martj42/international_results
- https://leaguestats.online/about/data-sources/
- https://huggingface.co/datasets/mattcrawford/world-football-match-results

### KHL — historical digitisation is announced, but not an independent open Control

- KHL publicly described a project with the Russian State Library to digitise official match protocols and related newspaper clippings from the first Soviet championship in 1946 onward.
- A recent discussion quoting KHL leadership reports a separate historical-statistics site is planned for 22 December 2026, with tens of thousands of game sheets and newspaper materials processed. This date and scope are a lead to recheck after launch, not evidence that the site is already available or licensed.
- The announced archive is a KHL-led digitisation of official historical records. It may become a richer historical reference, but it is not automatically independent from KHL REST/Webcaster or the League's own historical source family. Publication, hosted mirror, commercial and betting rights remain unverified.
- Decision: **not a Control; monitor only after the announced launch**, then inspect actual terms, field provenance and record-level source labels. No scraping or pre-emptive ingestion.

References:
- https://www.khl.ru/news/2019/12/17/462853.html
- https://forums.hfboards.com/threads/digitization-of-individual-teams-statistics-of-all-soviet-russian-leagues-since-1946.2858485/

### Volleyball — historical archive does not grant reuse rights

- Volleyball.org describes a 1994–2010 historical archive containing professional, Olympic, NCAA and other volleyball schedules/results. The archive page states that the preserved content is copyrighted, “All rights reserved,” and that only the main archive snapshot and some assets were preserved.
- This may help discover historical match references manually, but no open commercial reuse licence or complete machine-readable match-level export was established. It is not a qualified Control.
- The Mendeley multi-sport score dataset remains Wikipedia-scraped despite its dataset-level CC BY 4.0 declaration; it is not an independently observed scorekeeper source.
- Decision: **Volleyball remains BLOCKED**. Do not treat archive visibility or dataset compilation licence as rights to underlying match records.

References:
- https://www.volleyball.org/history
- https://data.mendeley.com/datasets/2pt4vmyf27/2

### NBA — CC0-labelled downstream tables still do not establish an independent source

- Putting Up Numbers' NBA source page attributes post-1993-94 player lines to ESPN box scores/schedules via hoopR and older rows to Eoin A. Moore's Kaggle archive. It explicitly distinguishes its own CC BY 4.0 calculations from source data governed by the respective upstream terms.
- Eoin Moore's archive has already been traced downstream to NBA.com-derived box scores. The surfaced page therefore adds no independent source family and does not resolve NBA Terms §9's gambling-related restriction absent express consent.
- Decision: **NBA remains BLOCKED**; no new candidate promoted.

References:
- https://puttingupnumbers.com/nba/data/
- https://www.nba.com/termsofuse

### NFL / NCAA — small corrections dataset and official gamebooks do not close the gap

- Putting Up Numbers' NFL page identifies a small dataset of 13 correction rows as its own CC BY 4.0 contribution, but the broader NFL player/game records on that page come from Pro Football Reference, FiveThirtyEight and nflverse. The 13-row correction table is not a broad game-level independent Control.
- NFL Game Books remain copyright-restricted to media use absent written permission, as recorded in the previous follow-up. NCAA statistics and SportsDataverse NCAA releases remain NCAA-origin or derivative, not independent.
- Decision: retain exact nflverse-data CC BY 4.0 release candidates only within their documented source family; **no independent NFL/NCAA Control qualified**.

References:
- https://puttingupnumbers.com/nfl/data/
- https://support.nfl.com/hc/en-us/articles/35869678028180-Game-Books
- https://github.com/sportsdataverse/ncaa-mfb-football-data

### MLB — no new free independent same-field source

- Retrosheet remains the strongest historical game-level candidate with its own commercial-use permission and mandatory prominent notice. The surfaced Penny Records database is sourced from Retrosheet and charges per call, so it is both outside the zero-budget rule and not independent.
- No separate, zero-cost, commercially reusable game-level score/box-score source with documented independent collection was qualified in this pass.
- Decision: **MLB remains conditional historical Primary candidate; no independent Control**.

References:
- https://www.retrosheet.org/
- https://pennyrecords.com/datasets/baseball

### Tennis — no new commercial-use source

- The surfaced large ATP/WTA/Challenger/ITF point-by-point public sample is explicitly CC BY-NC 4.0; the Sackmann archive mirror preserves CC BY-NC-SA 4.0. Neither is suitable for the commercial betting model.
- No newly surfaced tennis archive established both independent match-level collection and commercial reuse rights.
- Decision: **Tennis remains blocked for broad/live model use**; ATP 2015 remains only the previously documented narrow test fixture.

References:
- https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454
- https://github.com/micahp/tennis-point-by-point-archive

### Eight-direction disposition after this pass

1. **NHL** — HSP remains a promising historical independent-source candidate for 1917-18–2008-09 with mandatory attribution; still not a qualified same-field Control.
2. **NBA** — blocked; surfaced sources remain NBA.com/ESPN-derived or otherwise rights-restricted.
3. **KHL** — blocked; announced KHL historical digitisation is not an independent rights-cleared source and is not yet verified as launched.
4. **Major football** — WFD remains the bounded historical candidate; martj42 adds a promising but unqualified CC0 national-team historical lead only.
5. **Tennis** — blocked for broad/live use; reviewed large archives remain non-commercial.
6. **American football (NFL + NCAA Football)** — exact nflverse releases remain bounded candidates; no independent rights-cleared Control; NCAA rights gap unchanged.
7. **Volleyball** — blocked; historical archive is all-rights-reserved and Mendeley rows are Wikipedia-derived.
8. **MLB** — Retrosheet remains the conditional historical candidate with required notice; no independent free Control qualified.

**Global conclusion unchanged:** no complete, commercially/betting-cleared independent Primary/Control pair is qualified for any direction. The only meaningful new leads are HSP for historical NHL and martj42 for a limited national-team football subset; both remain unqualified pending record-level validation. Research only: no paid services, API calls, account/key creation, downloads, ingestion, database writes, source promotions, Render changes, deployments or merges.


---

## Targeted follow-up — NCAA / NFL provenance, NBA feed lineage and international football rights (2026-12-06)

### American football — James Howell is a useful NCAA historical record candidate, not an independent Control yet

- James Howell's FBS Historical Scores archive is a hand-compiled, revisable historical results collection. The AIDb catalogue exposes a free bulk CSV/JSON/Parquet-style export for 2000-present with 22,036 rows, stable game IDs, date, teams, scores, neutral-site fields, game names and a per-record verification state (`verified`, `disputed`, `unverified`). Its documentation says the rows are built from Howell's team-by-team pages and that Howell revises completed seasons.
- The AIDb page describes the underlying scores as facts (not copyrightable) and requires attribution to James Howell. This is a materially more transparent provenance path than an anonymous scraped table, but it is still a secondary transcription/aggregation of historical score records, not an independently observed scorekeeper feed. The page does not provide record-level links to the original gamebooks for every row or a formal correction/version protocol.
- Putting Up Numbers' college-football page independently confirms it uses James Howell for game scores and sites, alongside other named sources for different fields. It is therefore not a separate Control for Howell-derived rows.
- Decision: **NCAA historical-results candidate only**, with attribution and row-level verification flags preserved. Do not count it as an independent Control or assume the AIDb export's reuse statement settles every upstream rights issue. NFL and NCAA remain separately qualified subdomains inside the single American-football direction.

References:
- https://www.jhowell.net/cf/scores/
- https://aidb.si/d/college-football-games-2000-present
- https://puttingupnumbers.com/cfb/data/

### NFL — FiveThirtyEight adds a distinct historical dataset family, but not a proven same-game independent Control

- FiveThirtyEight's NFL Elo game file documents game-level dates, teams, scores, playoff status, Elo forecasts and quarterback-adjusted fields, with coverage beginning in 1920. Its public data repository and downstream documentation identify the file as CC BY 4.0, with attribution.
- This is a separate published data family from nflverse, but the reviewed README describes the dataset's contents and model lineage rather than a sufficiently detailed original collection method for every score. For the 1920–1998 period it extends historical coverage beyond nflverse's 1999-onward schedules; because there is no same-game overlap with nflverse in that period, it cannot function as a paired Control for those games. For overlapping seasons, independence of the underlying score observations still needs proof.
- Decision: **historical NFL candidate / possible cross-check lead only**, not a qualified independent Control. Pin the exact FiveThirtyEight file, archive capture, licence and checksum before any future validation; do not infer independence from a different repository or licence.

References:
- https://github.com/fivethirtyeight/data/tree/master/nfl-elo
- https://github.com/fivethirtyeight/nfl-elo-game
- https://indyfootball2022.com/data-licences/

### NBA — newly found large archives are explicitly derived from NBA feeds

- The Shufinskiy NBA archive states that its play-by-play and shot data are collected from `stats.nba.com`, `data.nba.com` and `pbpstats.com`; the newer HoopsHype mirror says it mirrors that archive and the same underlying APIs. The mirror's Apache-2.0 licence applies to its code/repository packaging and does not create an independent data source or override upstream NBA terms.
- A separate 30-season Parquet archive likewise states that its data are derived from NBA public play-by-play feeds. It is technically convenient and free to read, but not independent from NBA-origin content. NBA Terms §9's gambling-related restriction remains unresolved.
- Decision: **NBA remains BLOCKED**. These archives are explicitly tagged as NBA-origin source-family derivatives, not candidate Controls.

References:
- https://github.com/shufinskiy/nba_data
- https://github.com/jsierrahoopshype/nba-data-archive
- https://github.com/ramirobentes/nba_data
- https://www.nba.com/termsofuse

### Major football — martj42's own README weakens the earlier independence/CC0 assumption

- The original `martj42/international_results` README says the maintainer collected the data personally, but also states that the dataset was gathered from several sources including Wikipedia, RSSSF and individual football-association websites. It covers men's full internationals from 1872 to 2024, with date, teams, scores, tournament, city, country and neutral-venue fields; it excludes Olympic and non-full-international selections.
- The Mon Sport Info catalogue labels its derivative as CC0, but the original GitHub README reviewed here does not itself document a CC0 grant or provide row-level source links. A downstream catalogue's CC0 label cannot alone establish that every upstream contribution was validly relicensed.
- This is still a potentially valuable historical national-team results dataset, but it is **not yet a proven independent Control** against WFD: it uses mixed upstream sources, some of which may overlap WFD's row-level origins, and lacks row-level provenance in the README.
- Decision: downgrade to **UNQUALIFIED national-team historical candidate**. Before any reuse, inspect the repository's actual licence metadata and history, map individual rows to upstream sources where possible, and test overlap against WFD/openfootball. Do not treat the catalogue CC0 label as sufficient rights clearance.

References:
- https://github.com/martj42/international_results
- https://www.mon-sport-info.com/en/catalogue/football-results-intl
- https://huggingface.co/datasets/mattcrawford/world-football-match-results

### MLB — new Apify actor is explicitly paid and Retrosheet-derived

- The surfaced MLB Box Scores actor advertises 235,611 game rows and 173 fields, but charges per 1,000 games and states that its archive is parsed from Retrosheet game logs. It repeats Retrosheet's required commercial-use notice.
- This makes it both outside the strict zero-budget rule and non-independent from Retrosheet. It adds a convenient schema/normalisation layer, not a new source family.
- Decision: **excluded**. Do not create an Apify account or run it.

Reference:
- https://apify.com/sourcerow/mlb-boxscore-history

### Eight-direction disposition after this pass

1. **NHL** — HSP remains a promising historical independent-source candidate for 1917-18–2008-09; not yet a qualified same-field Control.
2. **NBA** — blocked; all newly surfaced large archives explicitly derive from NBA public feeds or prior NBA-origin mirrors.
3. **KHL** — blocked; historical digitisation is League-led, announced for 22 December 2026, and does not establish independent lineage or commercial rights.
4. **Major football** — WFD remains the bounded historical candidate; martj42 is downgraded to an unqualified mixed-source national-team dataset, not a proven Control.
5. **Tennis** — blocked for broad/live commercial use; large point-by-point samples remain CC BY-NC or CC BY-NC-SA.
6. **American football (NFL + NCAA Football)** — FiveThirtyEight adds a historical NFL candidate; James Howell/AIDb adds an NCAA FBS historical candidate. Neither currently supplies a proven independent same-game Control with complete lineage.
7. **Volleyball** — blocked; visible historical archive lacks open commercial rights; Wikipedia-derived scores are not an independent observer.
8. **MLB** — Retrosheet remains the conditional historical candidate; the new Apify wrapper is paid and Retrosheet-derived.

**Global conclusion unchanged:** no complete, commercially/betting-cleared independent Primary/Control pair is qualified for any direction. The pass found useful historical candidates and clarified several false positives, but promoted nothing. Research/documentation only: no paid services, API calls, account/key creation, downloads, ingestion, database writes, source promotions, Render changes, deployments or merges.


## Follow-up audit — Proyecto Libero and source-rights cross-check (2026-12-07)

### Major football — Proyecto Libero: strongest new bounded Control lead, not yet qualified

- Proyecto Libero's public catalogue reports one sport (football), five competitions (Balkan Cup, UEFA European Championship, FIFA Confederations Cup, Nordic Championships, FIFA World Cup), 76 editions and 12,173 matches in release 2026.10 dated 2026-10-12.
- Its methodology states that every datum has an identified source and retrieval date; each edition records a primary source, discarded alternatives and reasons, plus explicit complete/partial/absent coverage. It describes automatic publication checks.
- The site's licence page says the data and compilation are CC BY 4.0 and may be reused commercially, copied, adapted and combined with attribution. Crucial exception: verbatim match sheets reproduce cited sources and are NOT relicensed; rights remain with their original authors. Therefore the CC BY claim cannot be applied indiscriminately to those sheets or upstream source material.
- A reviewed World Cup 1930 edition names RSSSF as primary source, records three RSSSF references with retrieval dates, and says no alternative sources were recorded. This is a plausible independent historical comparison against WFD rows sourced from openfootball/aisteve, but RSSSF's own reuse rights and exact row/field coverage still need checking. WFD also contains World Cup results, so overlap is possible and should be measured rather than assumed.
- Scope is narrow and historical. The site explicitly is not live results; several editions are marked incomplete. It is not a broad league-results feed and supplies no odds, lineups, injuries or event-level live data.
- Decision: **PROMISING, BOUNDED FOOTBALL CONTROL CANDIDATE — NOT PROMOTED**. Next qualification: inspect the underlying JSON/release metadata without downloading it into production; map overlapping WFD/Proyecto Libero match IDs; inspect the exact primary-source terms per edition and field; verify source independence and corrections/version history. Do not ingest or mirror verbatim sheets.

References:
- https://proyectolibero.org/en/
- https://proyectolibero.org/en/metodologia/
- https://proyectolibero.org/en/licencia/
- https://proyectolibero.org/en/futbol/copa-del-mundo/1930/

### Rights cross-check — public data catalogues are discovery aids, not rights grants

- Hawalius' sports source register is a useful licence-discovery index, but it explicitly says its summaries are not legal advice and that the publisher's own licence/terms control. It notes a Football DataCo rights claim for English and Scottish league fixture lists/match data, including commercial/betting use. Treat this as a competition- and dataset-specific rights flag to investigate, not as proof that every historical football result or every openfootball record is restricted.
- WFD v1.0.0 explicitly limits its release to rows attributed to CC0 upstream sources and excludes football-data.co.uk, commercial API-Football, Wikipedia and undocumented sources. Preserve that per-row filter; do not broaden the release based on a general public-domain claim.
- AllSportData's newly published data-transparency page says commercial permissions for third-party inputs are under review, uses nflverse for NFL and SportsDataverse/hoopR for NBA, and distinguishes its own analysis from upstream results. It is not an independent raw-data source or Control. Its NBA use statement does not override NBA Terms §9 or establish gambling-related rights for our project.
- Decision: these pages improve source-lineage discovery but promote no source and authorize no extraction, ingestion or reuse.

References:
- https://hawalius.com/sources
- https://www.allsportdata.com/legal/data-sources

### Eight-direction status after this follow-up

1. **NHL** — HSP remains a promising historical independent-source candidate for 1917-18–2008-09; not qualified as same-field Control.
2. **NBA** — blocked; new platform disclosures still point to NBA-origin SportsDataverse/hoopR or official-feed lineage; no gambling-rights clearance.
3. **KHL** — blocked; no new independently sourced, rights-cleared Control.
4. **Major football** — WFD remains the broad historical Primary candidate; Proyecto Libero is a promising narrow historical Control lead for five international competitions, pending per-source rights and overlap checks.
5. **Tennis** — blocked for broad/live commercial use; no new rights-cleared independent Control.
6. **American football (NFL + NCAA Football)** — FiveThirtyEight NFL and James Howell NCAA remain historical candidates only; no proven independent same-game Control pair.
7. **Volleyball** — blocked; no new independently observed, commercially cleared source.
8. **MLB** — Retrosheet remains the conditional historical candidate; no new independent, zero-cost, rights-cleared same-field Control.

Global conclusion: **no production-ready Primary/Control pair is yet qualified**. The football finding is a bounded lead only. Research/documentation only: no API calls, downloads, accounts/keys, paid services, ingestion, database writes, source promotions, Render changes, deployments or merges.
