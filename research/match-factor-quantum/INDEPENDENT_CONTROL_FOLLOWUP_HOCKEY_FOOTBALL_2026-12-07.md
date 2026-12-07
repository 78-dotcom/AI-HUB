> **Current status update — 2026-12-07.** This is a historical source-discovery note. Its earlier statement that no football pair was qualified is superseded: OpenFootball + OpenLigaDB now pass the exact 1+1 event-level statistics gate. The pair still does not produce verified team-perspective history because OpenLigaDB entity-history rows have not been ingested. No other direction currently has a verified event pair, and no enabled rights-cleared odds-source pair exists. The active policy is exactly one primary plus one independent control per fact across all eight directions.

# Match-Factor — independent Control follow-up: hockey lineage and football archives (2026-12-07)

## Decision summary

This pass produced **no newly qualified independent Primary/Control pair**. It did identify one concrete false-independence relationship that must be recorded: Hockey Databank explicitly lists the Hockey Summary Project among its consulted sources. It also found a narrow archival cross-check path for early NCAA football via scanned Spalding's Official Foot Ball Guide, but not a broad modern NCAA Control.

Research only. Zero budget. No datasets downloaded, no API requests, no accounts or keys, no DB writes, no source promotion, no Render changes, no deployment, no merge.

## 1. NHL — Hockey Databank is not independent from HSP

### Verified facts

- Hockey Databank's README says it is maintained through a volunteer group and allows commercial-product use subject to a mandatory, prominent, verbatim copyright notice and an accuracy/liability disclaimer.
- The same README lists its consulted sources. That list includes NHL official guides/record books, The Sporting News, Hockey-Reference, ESPN, NHL.com, and explicitly **Hockey Summary Project**.
- Hockey Summary Project is therefore one of Hockey Databank's documented inputs. Hockey Databank cannot be treated as an independent Control against HSP for fields/records derived from that source.
- Hockey Databank also uses NHL publications and NHL.com, so it is a mixed-source compilation, not a clean independent observation stream. The repository's commercial-use permission is useful but does not grant rights to third-party source material beyond what the project itself can license.
- Its data disclaimer provides no accuracy guarantee. Revision history and field-level provenance need separate inspection.

### Match-Factor disposition

- **Reject HSP ↔ Hockey Databank as an independent pair.**
- Keep both as historical research candidates only. Hockey Databank's commercial notice must be preserved if any permitted use is eventually approved.
- HSP remains a possible independent historical source family relative to modern NHL API feeds for its newspaper/official-sheet compiled records, but it is not yet a qualified Control: exact record provenance, coverage, corrections and error rates remain unvalidated.
- Do not use the Hockey Databank repository mirror as proof of data independence.

Sources:
- Hockey Databank README, copyright terms and source acknowledgements: https://github.com/rippinrobr/hockeydb/blob/master/README
- Hockey Summary Project: https://hsp.flyershistory.com/

## 2. American football — NCAA early archival records are a bounded cross-check lead

### CollegeFootballDigest source transparency

- CollegeFootballDigest's data page says its primary game dataset (1869–2026) comes from CollegeFootballData.com. It therefore is not an independent raw-results Control for CFBD-derived records.
- The page separately describes a dataset of scores where independent records disagree with its score, citing James Howell, Warren Repole errata and Drew Hoover rulings. The page reported zero such rows at the time inspected; this is a discovery/QA process, not a usable independent Control dataset yet.
- For seasons 1908–1914 and 1917–1921, it also reads Spalding's Official Foot Ball Guide scans. Those scans can confirm historical game records or add games missing from its main dataset. The guide's records do not consistently supply dates or sites, limiting stable game matching.
- The site describes the Spalding material as records read from Internet Archive scans/OCR, and where multiple scans exist it uses the majority of scans for OCR reading. This is a useful archival verification route, but exact scanned-page evidence and team/opponent record agreement must be retained for every matched game.

### Match-Factor disposition

- Spalding's Official Foot Ball Guide is a **narrow historical archival cross-check lead** for selected NCAA/FBS-era games in 1908–1921, not a broad Control for modern NCAA games.
- The CollegeFootballDigest/CFBD modern game table is not independent from CFBD.
- James Howell remains a secondary historical candidate; it is not automatically independent where its source lineage overlaps the gamebooks or team records used by other archives.
- No broad, rights-cleared NCAA Control is qualified.

Sources:
- CollegeFootballDigest data/source register: https://collegefootballdigest.com/data
- James Howell FBS historical scores: https://www.jhowell.net/cf/scores/
- Internet Archive collection of Spalding's Official Foot Ball Guides (individual scan/page rights and exact source edition still require checking): https://archive.org/

## 3. NFL — new surfaced tables do not establish an independent Control

- Putting Up Numbers' NFL source page identifies a very small author-created correction dataset, but its wider game/player data come from Pro Football Reference, FiveThirtyEight and nflverse. Its own CC BY 4.0 does not relicense those upstream datasets.
- AIDb's NFL game-results table declares its score/schedule source as nflverse-data and Lee Sharpe's nfldata. It is the same upstream family as nflverse schedules, not an independent Control.
- A separate FiveThirtyEight NFL Elo file is a different published dataset family, but its 1920–1998 coverage does not overlap nflverse's 1999+ schedule coverage in the intended pairing. It cannot provide same-game corroboration for that disjoint period. Any later overlapping slice still requires proof of independently collected score observations.
- NFL Game Books remain copyright-restricted to media-use support absent written permission, as recorded in the previous audit.

Disposition: exact nflverse CC BY 4.0 releases remain a bounded historical candidate; no independent same-game, rights-cleared Control qualified.

Sources:
- Putting Up Numbers NFL provenance: https://puttingupnumbers.com/nfl/data/
- AIDb NFL results and lineage: https://aidb.si/d/nfl-games
- FiveThirtyEight lineage: https://github.com/fivethirtyeight/data/tree/master/nfl-elo
- NFL Game Books terms: https://support.nfl.com/hc/en-us/articles/35869678028180-Game-Books

## 4. NBA — no change; apparent CC0 mirrors still trace to NBA feeds

- The surfaced player-game-log table explicitly says its historical and daily inputs derive from NBA.com and its CC0 label covers downstream packaging, not NBA underlying terms.
- Putting Up Numbers identifies ESPN via hoopR and Eoin Moore's NBA.com-derived archive as upstreams; its CC BY 4.0 applies to its own calculations, not those sources.
- NBA Terms §9 continues to restrict NBA Statistics in connection with gambling activity absent express consent.

Disposition: NBA remains **BLOCKED**. No independent rights-cleared broad source pair.

Sources:
- NBA game-log provenance: https://huggingface.co/datasets/cbratkovics/nba-game-logs
- Putting Up Numbers NBA provenance: https://puttingupnumbers.com/nba/data/
- NBA Terms: https://www.nba.com/termsofuse

## 5. Tennis — TennisMyLife public terms explicitly exclude commercial model use

- TennisMyLife publishes a broad ATP/WTA historical archive and daily/live results, but its public terms limit use to personal, educational and non-commercial research.
- The terms expressly require prior written permission for commercial use, including training or validating prediction models for commercial services, publishing model-generated probabilities on advertising-supported websites, or offering paid features.
- Free CSV access is therefore not a commercial-use grant. The site also notes that third-party rights may apply and that its newer WTA files are less fully reliability-verified than ATP.
- Sackmann-derived mirrors remain CC BY-NC-SA 4.0. The Live Tennis API public point-by-point sample remains CC BY-NC 4.0.

Disposition: Tennis remains **BLOCKED for commercial/betting model use** pending an explicitly rights-cleared independent source.

Sources:
- TennisMyLife terms and coverage: https://stats.tennismylife.org/tennis-match-database
- Live Tennis public sample: https://doi.org/10.5281/zenodo.23018680
- Sackmann archive licence: https://github.com/ryantjx/tennis-match-data/blob/main/DATA_LICENSE.md

## 6. Volleyball, KHL and MLB — no qualifying new source in this pass

- **KHL:** KHL REST and Webcaster remain one official source family; independently published club/partner records with explicit reusable rights have not been qualified.
- **Volleyball:** public technical schemas, Wikipedia-scraped datasets and non-commercial free tiers do not meet the required rights, provenance and independent same-match Control tests.
- **MLB:** Retrosheet remains the conditional historical candidate with mandatory attribution; its mirrors/paid wrappers are not independent Controls.

No source promoted in these three directions.

## Eight-direction status

1. **NHL** — HSP historical candidate; Hockey Databank is explicitly dependent in part on HSP and cannot be paired as independent Control. No qualified pair.
2. **NBA** — BLOCKED; surfaced data trace to NBA-origin sources, and gambling-related rights remain unresolved.
3. **KHL** — BLOCKED; no independently sourced, rights-cleared Control.
4. **Major football** — WFD historical results candidate with per-row CC0 upstream filter; Proyecto Libero remains unqualified pending per-edition upstream rights. No qualified pair.
5. **Tennis** — BLOCKED for commercial/betting use; reviewed broad datasets are non-commercial or otherwise unqualified.
6. **American football (NFL + NCAA Football)** — exact nflverse releases and selected historical records are bounded candidates; Spalding scans are only a narrow 1908–1921 NCAA archival lead. No broad qualified pair.
7. **Volleyball** — BLOCKED; no independent, zero-cost, commercially cleared source pair.
8. **MLB** — Retrosheet conditional historical candidate; no independent same-field Control.

**Global conclusion:** no production-ready, commercially/betting-cleared independent Primary/Control pair is qualified for any of the eight directions.

## Qualification gates remain mandatory

For any future source pair, verify:
- independent original collection/observation at the field level;
- same-game/same-field overlap sufficient for measured agreement;
- explicit commercial and betting-related reuse rights for the exact data, not just code or a downstream compilation;
- stable match identifiers and canonical team/player identity mapping;
- source timestamps, retrieval times, update cadence and correction history;
- completeness and known missingness;
- provenance retained for every field/record;
- required attribution and share-alike obligations;
- no mirrors, wrappers, common upstreams or copied archives counted as independent.

## Audit boundary

Strict zero budget. No purchases, subscriptions, paid trials, paid APIs, account/key creation, data downloads, API requests, ingestion, database writes, source promotions, Render/Production changes, deployments or merges.
