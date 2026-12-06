# Open-source and independently collected data: second-pass findings — 2026-12-06

## Executive decision

This pass identified two useful football routes, a legacy NHL results package, and additional NBA/tennis dataset candidates. **No source is approved for ingestion, no Primary/Control role is assigned, and no records are written to Supabase.**

The important distinction is between:
- a permissive licence on a wrapper or repackaged file;
- rights in the underlying sports data;
- genuinely independent collection/ownership;
- a dataset's ability to preserve event-time facts and corrections.

These are separate gates. Passing one does not imply the others.

## Five priority sports

| Sport | Newly identified candidate | What is genuinely useful | Current decision |
|---|---|---|---|
| NHL | CRAN package NHLData (CC0) | Historical game scores, home/away, goals, OT/SO and playoff flag; season records reach back to 1917-18. | Research lead only. Package says source is Hockey-Reference; CC0 metadata alone does not establish upstream rights. No immutable revision history. Not independent of Hockey-Reference-derived copies. |
| NBA | NBA Data Archive (Apache-2.0) | Rich Parquet archive: play-by-play, shot detail and player matchups; documents several upstream endpoints. | Research lead only. Most listed upstreams are NBA-operated endpoints; pbpstats is a separate named source but its field-level contribution and rights are not yet isolated. Do not treat mirrors as independent. |
| KHL | KHL REST + Webcaster through fastRhockey | Detailed schedule/results and event/stat fields; clear mapping to official KHL and Webcaster endpoints. | One official owner group, not two. Existing legal/sanctions review remains a blocker for automated public release or redistribution. No collection. |
| Major football | World Football Database open subset (CC BY 4.0); OpenLigaDB (ODbL 1.0) | WFD documents row-level upstreams and limits inclusion to CC0 upstream rows. OpenLigaDB is a separately community-entered database with commercial-use permission. | Best low-cost historical/result research path. WFD is a compilation of OpenFootball + aisteve/eng-england, not an independent third source. OpenLigaDB may be an independent score cross-check where leagues overlap, but has no editorial review or immutable history. |
| Tennis | Jeff Sackmann archive; Live Tennis API public sample; Cito/TennisDataset sample | Large historical result/point archives and a commercial-use sample from Cito. | Sackmann and Live Tennis public samples are non-commercial: exclude from commercial corpus. Cito sample is CC BY 4.0 according to provider page, but source lineage and exact production rights remain unverified; 30-day sample only. |

## Detailed findings and source lineage

### NHL — NHLData

The NHLData R package manual declares CC0 and describes season-level game scores, home/away teams, goals, overtime/shootout and playoff status. It identifies Hockey-Reference as the source for its records. Its manual contains historical seasons from 1917-18 onward and later seasons, but the schema is limited to final game results; it is not a play-by-play, shots, goalie-start or lineup source.

**Decision:** do not ingest yet. The package's CC0 declaration is a useful rights lead, but the underlying Hockey-Reference terms and the right to redistribute/reuse its underlying data in a commercial model corpus must be established. It is one source lineage, not an independent confirmation of Hockey-Reference.

Sources:
- https://cran.r-universe.dev/NHLData/doc/manual.pdf
- https://github.com/cran/NHLData

### NHL — SportsDataverse and official endpoints

A separate credits page documents NHL game history obtained from SportsDataverse releases, whose NHL release files are described as MIT-licensed, while the fastRhockey project reads NHL-owned endpoints. This is a useful technical pipeline and a possible cross-check of records, but the MIT licence of code or package files must not be assumed to override upstream NHL content terms.

**Decision:** one NHL owner lineage for official NHL endpoint data; not a separate independent Control. Existing NHL rights audit remains controlling.

Source:
- https://hockey.nathanite.com/credits

### NBA — NBA Data Archive

The NBA Data Archive describes a Parquet mirror of play-by-play, shot detail and matchup data. Its README says the original collection is published under Apache-2.0 and lists stats.nba.com, data.nba.com, cdn.nba.com and pbpstats.com as upstreams. This is a better provenance disclosure than an unattributed Kaggle copy, but it does not yet identify which fields and events came from which upstream owner or how corrections are reconciled.

A separate NBA player-game-log dataset is unusually explicit: both its historical backfill and daily update path are derived from NBA.com, and its own CC0 label does not cover NBA underlying terms. This is a clear example of why a repository-level licence is not enough.

**Decision:** retain the archive as a schema and lineage research lead only. Do not count NBA-operated endpoints or downstream mirrors as separate owners. Obtain the upstream field map and exact data-use rights before any use.

Sources:
- https://huggingface.co/datasets/cdechoch/nba-data-archive
- https://huggingface.co/datasets/cbratkovics/nba-game-logs

### KHL — official REST and Webcaster

The current fastRhockey documentation gives concrete endpoints for KHL schedules, results, period scores, goals, shots, events, standings and player statistics. It also explicitly maps the KHL REST and Webcaster feeds to KHL-owned / Webcaster-operated infrastructure and warns that publication, hosted mirroring or redistribution needs legal and sanctions review.

This is valuable technical documentation, but multiple endpoints and the SportsDataverse wrapper do not create multiple independent owners.

**Decision:** no KHL scraping, mirror, import or public redistribution. Continue with the existing written-rights gate. A separately operated scout-based provider remains the only promising independent-collection route identified in the earlier KHL audit, but its storage/model/betting rights are unresolved.

Sources:
- https://py.sportsdataverse.org/docs/khl/reference/khl_rest
- https://fastrhockey.sportsdataverse.org/reference/khl_schedule.html
- https://fastrhockey.sportsdataverse.org/reference/khl_webcaster_stages.html

### Football — World Football Database and OpenLigaDB

The World Football Database historical results subset reports 114,654 completed matches across 57 competitions, from 1888-89 to 2025-26, and the Zenodo/NLM catalogue metadata states CC BY 4.0. It says only rows from CC0 upstream sources are included and records each row's upstream source/licence. Those upstreams are OpenFootball and aisteve/eng-england (a Football.CSV historical mirror). **New rights caveat:** WFD's current first-party Licensing & Reuse page says commercial use, bulk extraction, republication and redistribution require contacting WFD before use; its Data Access page also says public JSON availability does not grant blanket redistribution rights and records may combine WFD compilation work with separately governed upstream material. This conflicts in practical scope with treating the catalogue's CC BY label as an unconditional production bulk-feed permission. Require written clarification for this exact Zenodo release and intended commercial/model use before any production ingestion.

**Decision:** strong research candidate for a reproducible historical-results baseline, but rights approval is on hold pending written clarification of the Zenodo subset licence versus WFD's current bulk/commercial-use policy. It is not three independent sources: the database is a compilation of two upstream projects, and aisteve/eng-england is described as a historical mirror. The row-level source/rights fields must be retained.

OpenLigaDB separately states that its data is entered and maintained by registered users, not imported from third-party databases; it permits commercial use under ODbL 1.0 with attribution and share-alike if the database is redistributed. It also explicitly says there is no editorial review, no public change history and no immutable historical snapshots. Coverage is selective and quality varies by league/season. The current public homepage lists several major competitions, including a Premier League entry, but those are user-created/community-maintained leagues, not evidence of official league affiliation or complete coverage. For the Netherlands sample specifically, the API's actual 2024 league catalogue/shortcut and match row still need to be fetched before assuming Eredivisie coverage.

**Decision:** promising independent community source for result cross-checks where there is overlap with OpenFootball/WFD. It cannot alone provide point-in-time correction evidence, and no match is considered verified until a third genuinely independent source also agrees.

Sources:
- https://datasetcatalog.nlm.nih.gov/dataset?q=0003494841
- https://huggingface.co/datasets/mattcrawford/world-football-match-results
- https://worldfootballdatabase.com/licensing/
- https://worldfootballdatabase.com/data-access/
- https://www.openligadb.de/en/license
- https://www.openligadb.de/en/terms-of-use
- https://www.openligadb.de/

### Tennis — commercial and non-commercial boundaries

Jeff Sackmann's ATP/WTA and Grand Slam datasets are CC BY-NC-SA 4.0. Mirrors do not change that licence. The Live Tennis API public sample is CC BY-NC 4.0 and its full dataset is offered for non-commercial academic research/teaching only; its own record distinguishes live-observed points from post-match reconstructed sequences and documents an embargo and timestamp corrections.

Cito's TennisDataset page advertises a 30-day CSV/Parquet sample under CC BY 4.0, while full historical archives and daily deltas are paid. The page claims extensive match, Elo, odds and serve-stat coverage, but its sample licence does not automatically grant production access to the full archive, and the displayed marketing claims do not establish independent upstream ownership or field-level provenance.

**Decision:** exclude Sackmann and Live Tennis public samples from commercial training/production. Cito's public sample may be evaluated only within its explicit sample licence after verifying the downloadable file's attached licence and source manifest. Do not purchase a subscription or ingest production history without written confirmation of source lineage, model/betting use, storage and correction semantics.

Sources:
- https://github.com/JeffSackmann/tennis_atp
- https://github.com/JeffSackmann/tennis_wta
- https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454
- https://tennisdataset.com/
- https://www.valuebetennis.com/en/guide/base-de-donnees-tennis.htm

## Practical acquisition order

1. **Football:** obtain written rights clarification for WFD's Zenodo subset; validate its release metadata, schema, per-row upstream attribution and file checksums. Separately query OpenLigaDB's league catalogue first and choose an actually covered competition/season; then compare a stratified sample against a third independent source. Preserve ODbL attribution/share-alike obligations if storing or redistributing the OpenLigaDB database.
2. **NHL:** inspect NHLData package files and exact licence metadata, but do not use until Hockey-Reference upstream rights are resolved. Continue commercial-provider field-lineage qualification.
3. **NBA:** inspect NBA Data Archive schema and source map; separate NBA-owned endpoint facts from any pbpstats-origin facts before deciding whether a genuinely independent subset exists.
4. **Tennis:** test only the explicitly CC BY 4.0 Cito sample, after verifying the actual file's licence and provenance manifest. Keep non-commercial datasets outside the production corpus.
5. **KHL:** pause automated collection until a written legal basis is established; do not treat REST/Webcaster as independent feeds.

## Verification protocol before ingestion

For every candidate file or API field:
- pin the exact version, release, commit, file URL and SHA-256;
- preserve original row identifiers, source URL, licence, upstream owner, observed-at time and any provider revision/correction time;
- identify whether values are directly observed, reconstructed, inferred or manually entered;
- test missingness, duplicate matches, team/player identity mapping, date/time-zone consistency and score semantics;
- map all upstreams at field/event level and deduplicate owner groups;
- keep the user's three-independent-source historical verification rule; if three sources cannot be independently established, mark the fact unverified and exclude it from verified history and backtests;
- never infer pre-match availability, lineup, odds or player state from a final/current endpoint.

## Final status

- Promising research leads: World Football Database (rights clarification required), OpenLigaDB, NHLData, NBA Data Archive, Cito's public tennis sample.
- Sources approved for production ingestion: **0**.
- New sports facts ingested: **0**.
- Primary/Control assignments created: **0**.
- Production changes: **none**.
- This is a research-only update; PR #52 remains Draft.
