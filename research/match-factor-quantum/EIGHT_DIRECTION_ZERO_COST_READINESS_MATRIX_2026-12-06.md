# Match-Factor — eight-direction zero-cost source readiness matrix (2026-12-06)

## Executive status

This is the consolidated decision record for all eight fixed Match-Factor directions. It is not a production data-source approval. A source is model-eligible only after exact field-level lineage, rights, technical validation and an independent Primary/Control pair are documented.

**No candidate in this matrix is currently promoted into production ingestion.** Research has found some promising bounded datasets, but no broad eight-direction solution.

## Consolidated readiness matrix

| # | Direction | Best zero-cost lead identified | Rights position | Technical coverage / limitation | Primary/Control status | Decision |
|---:|---|---|---|---|---|---|
| 1 | NHL | SportsDataverse/fastRhockey loaders; public NHL services; independent historical hockey repositories to investigate | NHL Terms §7 limits NHL Content to personal/non-commercial use and restricts database entry/derivatives absent written permission | Strong technical schedule, boxscore, PBP and player-stat coverage; upstream NHL rights block commercial use | NHL endpoints and wrappers share NHL upstream; no qualified independent pair | **BLOCKED** |
| 2 | NBA | SportsDataverse/hoopR; BALLDONTLIE as a limited candidate | NBA Terms §9 expressly prohibit gambling-related use of NBA Statistics absent express prior consent; BALLDONTLIE free-tier scope and upstream chain insufficiently qualified | Official stats technically rich; alternate free tier previously reviewed lacks sufficient broad game/player/injury fields | NBA Stats copies/wrappers not independent; no qualified broad pair | **BLOCKED** |
| 3 | KHL | SportsDataverse KHL REST + Webcaster technical modules | KHL data publication/hosted redistribution needs owner and sanctions/legal sign-off per package docs; no commercial grant inferred | KHL REST PBP since 2008-09; shot maps since 2024-25; roster current season; goalie fields lack pregame confirmed/probable semantics | REST and Webcaster cross-share KHL IDs; one KHL source family, not independent | **BLOCKED pending written rights + independent Control** |
| 4 | Major football | WFD CC BY 4.0 subset; openfootball CC0; StatsBomb selected event data; OpenLigaDB ODbL | WFD claims CC BY 4.0 with row-level upstream provenance and CC0-only included sources; openfootball public domain; OpenLigaDB ODbL obligations; football-data.co.uk rights unclear | WFD 114,654 results / 57 competitions / 1888-89–2025-26; results only, no current lineups/injuries/xG/odds; file validation still required | WFD rows can share upstream with openfootball; source-family deduplication required; independent Control not yet qualified | **CONDITIONAL historical results candidate only** |
| 5 | Tennis | Live Tennis API ATP 2015 results sample CC BY 4.0; official tournament datasets to investigate | ATP 2015 sample claims commercial CC BY 4.0; large point-by-point samples and Sackmann/TennisMyLife datasets found are non-commercial | ATP men's singles 2015 only, 4,479 matches; no current season, WTA/Challenger/ITF, live point data, injuries or odds | One provider archive; no independent Control | **CONDITIONAL narrow test fixture only** |
| 6 | American football (NFL + NCAA Football) | nflverse-data exact releases; CFBD candidates for NCAA | Most nflverse data releases excluding FTN are CC BY 4.0 with attribution; FTN is CC BY-SA 4.0; NCAA rights not yet established | NFL PBP/schedules/stats across release-specific seasons; NCAA coverage and field rights need separate qualification | nflverse wrappers are one family; no independent Control pair yet; CFBD unresolved | **CONDITIONAL NFL historical candidate; NCAA BLOCKED** |
| 7 | Volleyball | FIVB VIS technical service; federation/league match sheets to search | FIVB terms restrict commercial use absent written permission; free API plans found are non-commercial/limited | Public schema for match/tournament/player/stats; no approved commercial history/rally dataset | FIVB SDK/API mirrors are one family; no independent pair | **BLOCKED** |
| 8 | MLB | Retrosheet; SportsDataverse/baseballr as retrieval tooling | Retrosheet explicitly allows commercial products subject to required prominent copyright/attribution notice; MLB-origin feeds not cleared by public access alone | Historical event files/CSV from 1897 onward in varying formats; missing games and corrections must be tracked; not live lineups/injuries/odds | Retrosheet may be one Primary candidate; independent Control not yet qualified | **CONDITIONAL historical candidate** |

## Current best bounded leads

These are candidates for the next validation stage, not production approvals:

1. **Major football — WFD CC BY 4.0 subset.** Strong historical result coverage and row-level provenance. First action: pin Zenodo version/checksum, validate CSV parsing/schema/duplicates and create competition-season coverage report. Do not mix in excluded football-data.co.uk or Wikipedia rows.
2. **NFL — nflverse CC BY 4.0 release assets.** Pin exact release files and licence; exclude FTN assets from a closed/proprietary pipeline unless share-alike obligations are explicitly accepted. Audit NCAA separately.
3. **MLB — Retrosheet.** Validate exact files, missing-game lists, checksums and correction handling; preserve required notice. Find an independent Control.
4. **Tennis — ATP 2015 sample.** Use only as a narrow historical parsing/feature test fixture after pinning the canonical repository commit and CC BY 4.0 text. Do not present as live/complete tennis coverage.

## Blockers that cannot be solved by a wrapper

- NHL official content restrictions.
- NBA official statistics gambling restriction.
- KHL owner/hosted publication/sanctions sign-off and shared KHL source family.
- FIVB commercial-use restrictions.
- Non-commercial licences on broad tennis point-by-point datasets.
- NCAA Football field-level upstream rights.
- Lack of an independent Control source for each proposed Primary metric.

An SDK, package, public API, GitHub mirror, second endpoint or reseller does not change upstream rights and does not create source independence.

## Required next work

1. **Historical candidate validation:** WFD, nflverse, Retrosheet, ATP 2015 — pin immutable versions, verify licence files, hashes, schemas, identifiers, duplicates, coverage and known gaps. This can be done as offline/repository research first; no production writes.
2. **Independent Control discovery:** search official federations/competition operators and genuinely separate scorekeeping/data-collection organisations. Capture source-family evidence per field.
3. **Live-data gap analysis:** separately qualify current fixtures, lineups, confirmed starters, injuries, player availability, event stats, odds and line movement.
4. **Rights review:** preserve exact source terms and licence version; distinguish public accessibility, code licence, dataset licence and upstream rights.
5. **Eight-way parity:** every subsequent audit must update all eight rows, even if a direction has no new source.
6. **Preflight:** only after explicit user approval, run the existing dry-run participant preflight against sample pairs. No DB writes without separate approval.

## Model eligibility gate

A record or feature remains blocked unless all are true:
- exact field definition and source owner identified;
- upstream endpoint/file/release pinned;
- retrieval and event timestamps retained;
- stable match/team/player identifiers validated;
- transformation lineage documented;
- licence/terms allow intended commercial and betting-related use;
- attribution, retention and redistribution conditions met;
- historical coverage and correction semantics understood;
- independent Control exists for the same field/metric;
- duplicate and conflict handling is deterministic.

Unknown lineage, uncertain rights, stale timestamps or a same-upstream Control means **not model eligible**.

## Audit boundary

This matrix is research/documentation only. No API requests, account/key creation, data downloads, database writes, ingestion, source promotions, Render changes, deployments or merges were performed.
