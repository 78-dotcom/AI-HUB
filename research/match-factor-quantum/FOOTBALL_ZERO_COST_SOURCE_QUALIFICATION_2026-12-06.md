# Major football — zero-cost source qualification addendum (2026-12-06)

## Scope

This document qualifies free/open candidates for the **major football** direction only. It does not change the fixed eight-direction scope of Match-Factor. No data was downloaded or ingested. Findings below are based on public repository/dataset descriptions and licence statements; exact file-level validation remains a separate gate.

## Decision summary

| Candidate | Data utility | Licence / rights finding | MFQ status |
|---|---|---|---|
| World Football Database (WFD), openly licensed subset v1.0.0 | 114,654 completed results, 57 competitions, 1888-89–2025-26; normalized scores, half-time scores and penalties; provenance per row | Dataset card states CC BY 4.0. Only rows with CC0 upstream sources included; excludes football-data.co.uk, commercial APIs, Wikipedia and undocumented sources | **Historical results candidate — conditional technical validation** |
| openfootball / football.db | Fixtures/results for many leagues, including Netherlands Eredivisie, France Ligue 1/2, Portugal, Scotland, Turkey, Greece and others | Repository describes schema/data/scripts as public domain / CC0 | **Strong historical fixture/result candidate** |
| footballcsv | Clean league results for England, Spain, Germany, Austria, MLS and others | Curated open-football index identifies CC0 | **Candidate; verify each repository/file and current coverage** |
| StatsBomb Open Data | Event-level data for selected competitions and seasons; useful for tactical/event feature research | Custom attribution licence; read the actual repository terms and dataset-specific notices before use | **Research candidate, not universal live feed** |
| Wyscout–Pappalardo research dataset | Event data for 2017/18 big-five leagues, 2018 World Cup and Euro 2016 (~1,941 matches) | CC BY 4.0 as described by dataset record | **Historical event-data candidate; no current-season coverage** |
| football-data.co.uk | Results, match statistics and opening/closing odds across ~25 leagues | Public access/free downloads do not establish an open licence; WFD v1.0 explicitly excludes its sourced seasons | **Blocked for commercial ingestion pending explicit rights** |
| OpenLigaDB | Current results and scorers, especially German competitions and selected international competitions | ODbL 1.0; database obligations and provenance need to be handled; do not assume independent of downstream republishers | **Conditional candidate; separate legal/schema review** |
| Wikipedia-derived season tables | Current score tables for some leagues | CC BY-SA 4.0; WFD excludes these rows from its CC BY 4.0 subset | **Do not mix into permissive-only dataset without share-alike analysis** |

## WFD v1.0.0 — strongest newly found historical results lead

Dataset card:
- https://huggingface.co/datasets/mattcrawford/world-football-match-results
- Zenodo DOI: https://doi.org/10.5281/zenodo.24420784

The published card states:
- 114,654 completed matches across 57 competitions.
- Coverage from 1888-89 through 2025-26.
- Competition scope includes English first/second tiers historically, Premier League, Championship, National League, men's FIFA World Cups, UEFA European Championships, UEFA club competitions since 2011-12, and selected domestic leagues including Austria, Netherlands, Portugal, Scotland, Italy Serie B and Spain Segunda División.
- Dataset licence: CC BY 4.0.
- Each match row carries `upstream_source`, `upstream_source_url` and `upstream_licence`.
- Included rows are restricted to CC0 upstream material.
- Explicit exclusions include football-data.co.uk-sourced seasons, commercial API-Football, Wikipedia-derived data, undocumented upstream competitions, unplayed/incomplete fixtures, player data and goalscorers.

The published schema includes match/competition identifiers, country, season, round, date, home/away team names, full-time goals, half-time goals, penalty scores, notes and upstream provenance. Historical team names are preserved. Dates may be blank where upstream did not supply them.

### Technical caveat

At the time of this audit, the Hugging Face dataset viewer reported a CSV parser error while attempting to infer columns for the train split. This is a viewer-side parsing failure, not proof that the underlying file is corrupt. Before any future use, validate the exact versioned source file, delimiter/quoting, row count, schema, checksums and duplicate policy independently. Do not silently repair and promote it.

### Model utility boundary

This dataset can support historical score/result features, competition/season context and backtest fixtures after validation. It does **not** contain:
- player/team lineups or confirmed starting XI;
- injuries, suspensions or availability;
- shots, xG, event timelines or tactical metrics;
- live match state;
- bookmaker odds or line movement;
- referee, weather or travel/fatigue data.

It is therefore not sufficient alone for the full Match-Factor football model or for pre-match probability calibration.

## openfootball — public-domain fixtures/results layer

Repository:
- https://github.com/openfootball/europe
- https://github.com/openfootball/world
- https://github.com/openfootball/south-america
- https://github.com/openfootball/worldcup

The Europe repository lists coverage including Netherlands Eredivisie, Switzerland, Hungary, Czechia, Finland, France Ligue 1/Ligue 2, Iceland, Ireland, Scotland, Portugal, Greece and Turkey, among others. Its README says the data/schema/scripts are dedicated to the public domain. The curated open-football index also lists major European JSON fixtures/results from 2010/11 onward, plus African, Asian and South American league repositories.

Important limits:
- Coverage and update cadence vary by competition; the repository list is not proof every season is complete.
- The project is fixtures/results oriented, not a comprehensive player/event/odds source.
- A CC0 source may be a useful Primary for a narrow field such as final score, but it does not automatically produce an independent Control. A second dataset copied from openfootball remains the same source family.

## Event-data candidates

### StatsBomb Open Data
The public repository describes selected competitions and seasons, including historical World Cups and selected men's/women's leagues. It is potentially useful for event-level tactical features such as shots, passes and possession sequences. It is not a full coverage source for every major league or current season. Its custom attribution terms must be checked directly; do not assume the code/tooling licence covers the data.

### Wyscout–Pappalardo
The curated index identifies a published research dataset of approximately 1,941 matches, including 2017/18 big-five leagues, 2018 World Cup and Euro 2016, with CC BY 4.0. Treat it as a bounded historical research set, not a live feed. Verify the canonical dataset record and any accompanying attribution conditions before adoption.

## Betting odds and the false-free trap

football-data.co.uk is attractive because it publishes historical results, match statistics and opening/closing odds in downloadable formats. However:
- free download access is not equivalent to an explicit commercial/open-data licence;
- WFD's 2026 open subset deliberately excludes seasons sourced from football-data.co.uk for this reason;
- do not ingest these files into a commercial betting model until a clear rights basis is documented.

Similarly, a free website, public scoreboard, scraper package or unofficial endpoint is not a rights grant. Do not scrape in breach of site terms, bypass bot/access controls, or infer permission from technical reachability.

## Primary / Control independence

Proposed source-family labels for future lineage records:
- `OPENFOOTBALL_CC0` — openfootball-derived fixtures/results and any repackages of them.
- `WFD_CC0_UPSTREAM_SUBSET` — WFD compilation rows; the row-level upstream source remains the actual lineage. WFD's normalized copy is not independent from openfootball if that row came from openfootball.
- `STATSBOMB_OPEN_DATA` — StatsBomb-origin event data.
- `WYSCOUT_PAPPALARDO_RESEARCH` — the specific published research dataset.
- `FOOTBALL_DATA_CO_UK` — blocked pending explicit rights.
- `OPENLIGADB_ODBL` — OpenLigaDB-origin data and downstream mirrors.

A Primary/Control pair must be independently sourced at the field level. Two sites with the same underlying match-results feed do not qualify. WFD's per-row provenance is useful for filtering candidate records and avoiding false independence.

## Next qualification gates

1. Pin exact WFD Zenodo version, archive checksum and CSV bytes; independently validate parser/schema/row counts without writing to production.
2. Produce competition-by-season coverage counts and missing-season map for WFD and openfootball.
3. Build stable team/competition identity crosswalks with explicit historical-name and club-merger handling.
4. For every candidate field, record upstream owner, source URL, exact licence/version, timestamp semantics, transformation, source-family ID, attribution and commercial/betting rights.
5. Search for a genuinely independent Control for results (e.g. federation/competition match sheets with explicit reusable terms); do not designate WFD and its upstream as independent.
6. Keep odds, lineups, injuries, player statistics and event data as separate source families and separate qualification gates.
7. Do not promote any candidate into the live model until all required gates pass.

## References

- WFD dataset card and licence/scope/schema: https://huggingface.co/datasets/mattcrawford/world-football-match-results
- WFD Zenodo record: https://doi.org/10.5281/zenodo.24420784
- openfootball Europe repository and public-domain statement: https://github.com/openfootball/europe
- open-football dataset catalogue (coverage and licence notes): https://github.com/withqwerty/open-football
- OpenLigaDB: https://www.openligadb.de/
- football-data.co.uk: https://www.football-data.co.uk/

## Audit boundary

Research/documentation only. No dataset downloads, API requests, account/key creation, database writes, ingestion, source promotions, Render changes, deployments or merges were performed.
