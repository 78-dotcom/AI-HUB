# American football (NFL/NCAA) and MLB — zero-cost source qualification addendum (2026-12-06)

## Scope and decision

This addendum covers two of the eight fixed Match-Factor directions:
- American football: NFL and NCAA Football remain one direction.
- MLB.

No data was downloaded or ingested. This is a public-source rights and field-coverage review, not source approval.

## Executive decisions

| Direction | Candidate | Rights / utility finding | MFQ decision |
|---|---|---|---|
| NFL | nflverse-data releases | nflverse says most data releases (excluding FTN datasets) are CC BY 4.0 and intended for commercial/non-commercial use with attribution | **Strong candidate for NFL historical play-by-play/statistical features; qualify exact release and upstream lineage** |
| NFL | FTN charting/participation data within nflverse | CC BY-SA 4.0; derivatives/models/apps must also be shared under compatible share-alike terms and made available free/open under the stated interpretation | **Exclude from proprietary/commercial model pipeline unless the project accepts the share-alike/open release obligations** |
| NCAA Football | CFBD and derived repositories | Technical coverage is useful, but exact data licence/upstream permissions have not yet been established in this audit | **Blocked pending dataset-by-dataset rights review** |
| MLB | Retrosheet event files and CSV summaries | Retrosheet explicitly permits commercial products and redistribution, subject to a prominent required copyright/attribution notice; disclaims accuracy warranties | **Strong historical source candidate; exact files and coverage still need technical validation** |
| MLB | MLB Stats API / Baseball Savant | Public technical availability does not establish commercial betting rights | **Do not treat as cleared without applicable rights review** |
| MLB | SportsDataverse/baseballr wrappers | Retrieval tooling does not grant rights to underlying MLB/third-party data | **Convenience layer only; not an independent source or rights basis** |

## NFL — nflverse

Primary project:
- https://github.com/nflverse/nflverse-data
- Licence and scope: https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md

The nflverse organisation's licensing statement says the majority of data in nflverse/nflverse-data releases, except FTN data as of October 2026, is CC BY 4.0. It describes these datasets as usable for commercial and non-commercial purposes with attribution to nflverse and, where applicable, the upstream provider.

Important exceptions and controls:
1. FTN data is CC BY-SA 4.0, not CC BY 4.0. nflverse explains that derivatives (including models and applications) must also be supplied under the same share-alike terms, open-source and free. This is incompatible with a closed/proprietary Match-Factor model unless the project deliberately accepts those obligations.
2. Do not assign one licence to the entire organisation or package family. Pin the exact release, asset and dataset-specific licence.
3. Preserve attribution and identify the upstream provider where nflverse identifies one.
4. CC BY 4.0 only grants rights the licensor actually controls; the licence itself notes that other third-party rights may still apply. Keep upstream lineage and any league/provider terms in the manifest.
5. The nflverse repository is a family of datasets and tools; a wrapper such as nflreadr/nflreadpy is not an independent Control.

Potential feature coverage includes play-by-play, schedules, game/player/team statistics and derived EPA/WPA fields depending on the exact release. Every derived metric must retain its source version, transformation and feature definition. Do not assume the same fields or historical depth are available for all seasons.

### NCAA Football

NCAA Football is included under the American-football direction, but nflverse NFL coverage does not automatically cover college football. CFBD and downstream datasets remain candidates only. Before use, record:
- exact provider and endpoint/release;
- provider's current terms and licence;
- upstream source for each field;
- commercial and betting-related permissions;
- retention/redistribution terms;
- season coverage and correction/update policy.

No NCAA source is promoted by this addendum.

## MLB — Retrosheet

Primary source:
- Event files and notices: https://www.retrosheet.org/game.htm
- CSV downloads and notices: https://www.retrosheet.org/downloads/csvdownloads.html

Retrosheet's published notice expressly allows recipients to make any desired use of its information, including selling it, giving it away, or producing a commercial product based on it. The condition is that a specified notice appear prominently:

> The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at 20 Sunset Rd., Newark, DE 19711.

This is a materially stronger commercial-use statement than mere public access. It is not a blanket licence to MLB-owned logos, photos, marks or unrelated third-party material. Use only the Retrosheet material actually supplied under its notice and preserve the exact required statement in any relevant distribution/product documentation.

Published coverage:
- Play-by-play event files for regular-season games include seasons from 1908 onward, with some earlier box-score event data; coverage before 1969 has missing games in most seasons, and pre-1910 data is limited to box-score event format.
- Processed CSV collections summarize games for which Retrosheet has compiled information from 1897–2025.
- CSV families include player master data, game-level information, team statistics, line scores, lineups, batting, pitching and fielding summaries.
- Retrosheet states that data may be corrected as additional information is received and provides no accuracy guarantee.

Technical and model limits:
- Historical coverage is not uniformly complete; missing-game lists and discrepancy files matter.
- Retrosheet is a strong historical event/box-score source, but it is not a live MLB game feed or live injury/lineup/odds source.
- It does not by itself provide current confirmed starting lineups, late scratches, weather, bullpen availability, market movement or bookmaker prices.
- Preserve season/file provenance, game identifiers, event corrections and missing-game flags.

### Independence

Retrosheet may be used as a separately maintained historical source for a defined field set, but independence must be assessed at the metric/event level. Do not label it independent of another provider merely because the files are hosted separately. Compare the documented collection methodology and actual upstream lineage before pairing it with a Control source.

## Required source-manifest fields

For both directions, every candidate field must record:
- sport and competition (NFL, NCAA Football, MLB);
- dataset/release tag and immutable file URL/checksum;
- field name and definition;
- original upstream provider and source family;
- event/game/player identifiers;
- source timestamp and update/correction semantics;
- transformation lineage (including derived metrics);
- licence name/version and exact applicable notice;
- commercial-use and betting-use status;
- attribution text and where it must be displayed;
- historical coverage and known gaps;
- retention, redistribution and derivative-work restrictions;
- Primary/Control eligibility and reason.

## Next gates

1. Pin nflverse release assets by season and explicitly exclude FTN assets from a closed/proprietary pipeline.
2. Validate actual NFL release schemas and coverage for the model's target features; retain source version and field definitions.
3. Complete a separate CFBD/NCAA Football rights and upstream lineage review.
4. Validate Retrosheet's exact CSV/event files, season coverage, missing-game records, checksums and correction handling.
5. Identify an independent Control for selected historical MLB and NFL fields; do not use mirrors or wrappers as Control.
6. Keep live lineups, injuries, odds, weather and in-game state as separate source qualification workstreams.
7. Do not write to Supabase or promote any source until the provenance/rights gate passes.

## References

- nflverse organisation licensing and dataset family: https://github.com/nflverse
- nflverse-data releases: https://github.com/nflverse/nflverse-data
- nflverse-data licence: https://github.com/nflverse/nflverse-data/blob/main/LICENSE.md
- Retrosheet event files, coverage and commercial-use notice: https://www.retrosheet.org/game.htm
- Retrosheet CSV downloads and commercial-use notice: https://www.retrosheet.org/downloads/csvdownloads.html

## Audit boundary

Research/documentation only. No data downloads, API requests, account/key creation, database writes, ingestion, source promotions, Render changes, deployments or merges were performed.
