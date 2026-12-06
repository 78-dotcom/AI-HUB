# SportsDataHQ season-pack candidate triage — 2026-12-06

## Executive finding

SportsDataHQ currently publishes free last-completed-season CSV packs for six of Match-Factor's eight directions:
- NHL (PuckAPI)
- NBA (DunkAPI)
- American football, NFL + NCAA Football (EndzoneAPI)
- MLB (FastballAPI)
- Major football / soccer (StrikerAPI)
- Tennis (AcesAPI)

The provider's individual sample-data licence files explicitly permit commercial projects and model training, subject to attribution and a prohibition on republishing the dataset/feed itself. This is a material lead for historical validation and feature-pipeline testing.

**Qualification status: conditional candidate only. Not approved for Production, model inputs, or betting outputs.** The provider's sample-data permission does not by itself establish the rights chain for underlying league/third-party data, exact field-level provenance, or independence from existing sources. Do not treat the six API brands as six independent owners: the packs identify the same provider entity, OWSH Unlimited LLC / SportsDataHQ.

## Pack inventory and stated sample permissions

The landing page lists nine sport APIs, of which six map to Match-Factor directions. It states that each pack contains the last completed season, and that data may be used in a product with attribution but the files themselves must not be republished:
https://sportsdatahq.com/data

| Match-Factor direction | API / sample | Published coverage | Stated sample licence |
|---|---|---|---|
| NHL | PuckAPI | 2025-26; NHL, AHL, ECHL, PWHL and junior; games, goalies, skaters, standings; 32 files / 13,591 rows | Commercial use and model training allowed; credit PuckAPI; no dataset/feed republication |
| NBA | DunkAPI | 2025-26; NBA, WNBA, NBL and men's/women's college; games, players, standings, teams, xpts; 22 files / 35,819 rows | Commercial use and model training allowed; credit DunkAPI; no dataset/feed republication |
| American football | EndzoneAPI | 2025; NFL and college football; games, players, QB-EPA, ratings, standings, team-EPA; 9 files / 15,628 rows | Commercial use and model training allowed; credit EndzoneAPI; no dataset/feed republication |
| MLB | FastballAPI | 2026; MLB and college baseball; batting, games, pitching, standings, teams; 10 files / 18,337 rows | Commercial use and model training allowed; credit FastballAPI; no dataset/feed republication |
| Major football | StrikerAPI | 2025 / 2025-26; 17 leagues/cups; games, players, standings, teams; 72 files / 18,755 rows | Commercial use and model training allowed; credit StrikerAPI; no dataset/feed republication |
| Tennis | AcesAPI | 2025; ATP/WTA matches, players, rankings, tournaments; 8 files / 11,075 rows | Commercial use and model training allowed; credit AcesAPI; no dataset/feed republication |

Primary landing/detail pages:
- https://sportsdatahq.com/data/puckapi
- https://sportsdatahq.com/data/dunkapi
- https://sportsdatahq.com/data/endzoneapi
- https://sportsdatahq.com/data/fastballapi
- https://sportsdatahq.com/data/strikerapi
- https://sportsdatahq.com/data/acesapi

Individual sample licences:
- PuckAPI: https://huggingface.co/datasets/sportsdatahq/hockey-nhl-ahl-junior-2025-26/blob/main/DATA-LICENSE.md
- DunkAPI: https://huggingface.co/datasets/sportsdatahq/basketball-nba-wnba-ncaa-2025-26/blob/main/DATA-LICENSE.md
- EndzoneAPI: https://huggingface.co/datasets/sportsdatahq/football-nfl-ncaaf-2025/blob/main/DATA-LICENSE.md
- FastballAPI: https://huggingface.co/datasets/sportsdatahq/baseball-mlb-ncaa-2026/blob/main/DATA-LICENSE.md
- StrikerAPI: https://huggingface.co/datasets/sportsdatahq/soccer-football-leagues-2025/blob/main/DATA-LICENSE.md
- AcesAPI: https://huggingface.co/datasets/sportsdatahq/tennis-atp-wta-2025/blob/main/DATA-LICENSE.md

The licence texts consistently say the samples may be used in commercial projects, used to train/test models and used to publish derived charts/products with the named API attribution. They prohibit distributing the pack or most of its contents as a dataset, feed or API. Data is supplied as-is and the sample is not updated.

## Critical provenance and ownership gaps

1. **Underlying rights:** the sample licence is a permission from the API provider. It does not show, field by field, what data was collected from which league, official API, broadcaster, scorekeeper, or third-party vendor, nor the contractual basis on which those rights were obtained. Obtain a written representation and supporting provenance schedule for every field before any betting/model use.
2. **NBA:** the provider's general assertion that it is independent and not league-affiliated does not resolve NBA.com terms, which expressly prohibit gambling use of NBA Statistics. Require an explicit, defensible rights chain for any NBA-derived fields and written clarification that the sample permission covers the intended betting-related commercial use. Until then, NBA remains blocked.
3. **NHL:** the PuckAPI sample licence is commercially permissive, but the provider has previously stated that it does not grant league rights and does not publish per-dataset source lists. This pack does not close that gap.
4. **NFL/NCAA:** EndzoneAPI's sample licence says parts of the sample are adapted from nflverse data under CC BY 4.0, and that the stated additional restrictions do not apply to those parts beyond the CC BY 4.0 licence. The exact files, rows and fields belonging to that carve-out must be identified. Do not apply CC BY 4.0 to the entire pack by assumption.
5. **MLB, football and tennis:** the sample licences permit use as stated, but upstream provenance, third-party rights, event coverage and field definitions remain to be established. A provider's own ratings/xpts are distinct derived fields and need their own methodology/lineage documentation.
6. **Independence:** all six products are from the same provider entity. They can provide a single candidate owner per sport, not a Primary/Control pair. The API brands are not independent sources from each other. Independence against existing ESPN, official league, or other registered sources cannot be assumed without lineage comparison.
7. **Time coverage:** these are last-completed-season samples, not current live feeds or immutable historical point-in-time archives. The pages describe live/older seasons and live feeds as API features with 500 free credits/month, but that is a separate access/rights qualification. Do not assume sample permission automatically covers every live endpoint or all historical endpoints.
8. **Missing directions:** this pack catalogue does not list KHL or volleyball. Those two directions remain unfilled by this provider.

## Required next checks before any use

- Request a per-endpoint/per-field upstream source and rights schedule, including collection, storage, model training, prediction generation, betting-related commercial derived outputs, retention and public display.
- Request confirmation of the provider's authority to grant the sample permissions and how it treats league/third-party database rights in the jurisdictions relevant to the data.
- For EndzoneAPI, identify the exact nflverse-derived files/fields and preserve CC BY 4.0 attribution and any applicable conditions separately.
- Obtain schema/data dictionaries, event IDs, timestamps, timezone semantics, correction history, coverage gaps, participant identity rules and versioned snapshots.
- Compare event/field lineage against the current source registry to detect shared ESPN/NHL/NBA/MLB or other upstream dependencies.
- Test historical coverage and QC on a quarantined, non-production copy only after rights review; do not ingest or promote based on the marketing page alone.

## Match-Factor disposition

- Register the six packs as **rights-claimed, provenance-pending research leads** only.
- Do not create Primary/Control assignments, verified facts, backtest rows or model-eligible records from this note.
- Do not create accounts, request API keys, download packs, or call live APIs as part of this triage.
- Keep KHL and volleyball explicitly listed as not covered by this provider.
- Preserve the exact eight-direction catalogue: NHL, NBA, KHL, major football, tennis, American football (NFL and NCAA Football competitions), volleyball, MLB.

Research only. No provider account, credentials, data download, API ingestion, database writes, Production/Render changes or source promotion were performed.
