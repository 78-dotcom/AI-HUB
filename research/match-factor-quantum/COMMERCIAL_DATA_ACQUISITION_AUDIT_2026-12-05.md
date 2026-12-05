# Commercial data acquisition audit — 2026-12-05

## Scope and decision

This is a metadata, coverage, license and provenance audit for newly identified commercial-use candidates. It does **not** approve any source for ingestion. No datasets were downloaded, no API keys/accounts were created, and no paid plan or trial was started.

The Match-Factor commercial-use policy remains unchanged:
- one qualified primary source for model features;
- one independent control resource for scoped QC, not a second feature feed;
- independence must be established at field/event/correction-lineage level, not inferred from different vendor or product names;
- no ingest until rights, source lineage, required field coverage, point-in-time behavior and QC path are accepted.

## SportsDataHQ season packs — high-priority candidate, not approved

SportsDataHQ's public page offers free last-completed-season CSV packs and expressly says the files may be used in models and commercial products with attribution, but the files themselves may not be republished. Dataset-specific license files on Hugging Face repeat permission for commercial use and model training/testing.

| Direction | Pack | Advertised contents | Size |
|---|---|---|---:|
| NHL / hockey | PuckAPI 2025-26 | NHL, AHL, ECHL, PWHL and junior hockey; games, goalies, skaters, standings | 32 files; 13,591 rows |
| NFL + NCAA football | EndzoneAPI 2025 | games, players, QB EPA, ratings, standings, team EPA | 9 files; 15,628 rows |
| NBA | DunkAPI 2025-26 | NBA, WNBA, NBL, men's and women's college basketball; games, players, standings, teams, xpts | 22 files; 35,819 rows |
| MLB | FastballAPI 2026 | MLB and college baseball; batting, games, pitching, standings, teams | 10 files; 18,337 rows |
| Major football | StrikerAPI 2025 / 2025-26 | 17 leagues/cups; games, players, standings, teams | 72 files; 18,755 rows |
| Tennis | AcesAPI 2025 | ATP/WTA matches, players, rankings, tournaments | 8 files; 11,075 rows |

### License findings

The pack-specific licenses permit:
- use in personal, research **or commercial** projects;
- training and testing models;
- publishing charts, findings and products built on the data, with the named API attribution.

They prohibit:
- sharing, selling or publishing the files themselves;
- publishing a dataset/feed/API containing a copy of most of the pack's contents.

The packs are provided as-is, with no warranty; provider says it corrects records when source data changes, but each sample pack is not updated.

### Provenance and technical caveats

- All six API brands are products of SportsDataHQ / OWSH Unlimited LLC. They are **one provider family**, not six independent sources and cannot serve as mutual QC controls.
- The EndzoneAPI license explicitly says parts of its sample are adapted from nflverse under CC BY 4.0. Those fields share nflverse lineage and cannot be treated as independent QC against nflverse.
- The PuckAPI public page lists NHL, AHL, ECHL, PWHL and junior hockey; its license text describes eight competitions. Resolve this count/scope discrepancy against the actual manifest before use.
- PuckAPI pack is NHL/other hockey, not KHL. No KHL pack is advertised.
- Packs are season-level result/stat snapshots, not demonstrated historical pregame snapshots. They do not establish lineup/injury/goalie availability as-of a prior forecast time, nor immutable prior revisions. Do not use them to reconstruct historical pre-match state.
- The sample-pack pages advertise current/older seasons, play-by-play, lineups and odds through their APIs, but this requires separate field-level review and exact API terms. Odds are described as information only.
- Public materials reviewed do not identify upstream owner/collector/correction authority for each sport and field. A generic statement that the provider is independent of leagues is not an upstream source map.

### Disposition

**Rights-capable sample candidate** for NHL, NBA, MLB, NFL/CFB, major football and ATP/WTA baseline data, subject to attribution and no raw-pack redistribution. **Not yet approved** for ingestion or model training until upstream rights/lineage, point-in-time limitations, field schemas and permitted retention are verified. Not an independent control source.

References:
- https://sportsdatahq.com/data
- https://sportsdatahq.com/data/puckapi
- https://sportsdatahq.com/data/endzoneapi
- https://sportsdatahq.com/data/dunkapi
- https://sportsdatahq.com/data/fastballapi
- https://sportsdatahq.com/data/strikerapi
- https://sportsdatahq.com/data/acesapi
- https://huggingface.co/datasets/sportsdatahq/hockey-nhl-ahl-junior-2025-26/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/football-nfl-ncaaf-2025/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/basketball-nba-wnba-ncaa-2025-26/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/baseball-mlb-ncaa-2026/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/soccer-football-leagues-2025/blob/main/DATA-LICENSE.md
- https://huggingface.co/datasets/sportsdatahq/tennis-atp-wta-2025/blob/main/DATA-LICENSE.md
- https://sportsdatahq.com/docs

## VolleyballAPI — strong technical coverage, material contractual restriction

Public documentation advertises:
- 525,000+ indoor and beach matches;
- indoor history since 2001, beach internationals since 2005;
- 13.5M+ rally records since 2019;
- player figures since 2009;
- stable match/team/player/competition IDs;
- set scores, rally-by-rally points, lineups, player statistics and bulk export.

The public pricing page says commercial use is available on paid plans (Archive $39/month; Complete $79/month). The free plan is not commercially licensed and only exposes today/yesterday.

The Terms of Service (10 October 2026) materially limit use:
- API data may be used in one's own work, apps and sites and shown to users;
- raw data may not be resold, redistributed or republished;
- bulk downloading to rebuild the provider's database or to build a competing product is prohibited, including bulk export on Complete;
- terms do not expressly settle long-term raw-data retention for a model corpus, predictive model training/evaluation, betting decision-support, or sharing data with a separate QC provider;
- provider states it is not affiliated with any federation or tour; source lineage and upstream rights by field/event are not publicly documented.

### Disposition

**High-priority volleyball API candidate for a narrowly scoped paid evaluation**, not approved for corpus ingestion or bulk export. Before any purchase, obtain written clarification that Match-Factor's specific commercial prediction/analytics use, model training/backtesting, permitted internal caching/retention, and independent QC comparisons are allowed and do not constitute a competing product or prohibited database rebuild. No account, key, trial or payment initiated.

References:
- https://volleyballapi.com/
- https://volleyballapi.com/coverage
- https://volleyballapi.com/documentation
- https://volleyballapi.com/terms

## SportStatsAPI KHL — new commercial candidate, rights and coverage unresolved

SportStatsAPI advertises KHL fixtures, results, standings, live scores and match box-score endpoints. Its public KHL page shows the current 2026/27 season and advertises commercial use on paid plans. The hockey plan is advertised from $79/month; betting odds are a separate add-on. The page says the KHL season history currently starts 5 September 2026 and asks users to enquire about older seasons.

The public page has a material coverage inconsistency: its match section says box scores with team and player lines are included, while the teams/players section says player stats are not included at the Full data level. Resolve this before treating it as a deep-stat feed.

The SportStatsAPI terms page is internally date-inconsistent: it says it was published 11 November 2026, but also refers to a version dated 11 December 2026, which is future relative to this audit date. The rights analysis below is provisional and must be confirmed against the version that would apply to the intended account. The page states that paid-plan customers may use data in commercial products, build predictions/statistical models/AI-assisted applications, and keep historical factual records without a fixed deletion deadline, subject to law and third-party rights. However:
- the provider aggregates public sources, openly licensed datasets and commercial providers;
- commercial supplier identities and agreements are confidential;
- the standard plan does not include supplier agreements or sublicence certificates;
- the provider expressly grants only rights it has and does not promise every field may be kept forever;
- results/statistics may be corrected long after first publication;
- only the current KHL season is publicly demonstrated; older KHL history is not established.

This matters because KHL regulations identify exclusive rights to statistical databases created during Championship games as belonging to CHL LLC, and KHL site terms prohibit automated extraction without official permission. The SportStatsAPI public terms alone do not prove that the provider has the necessary KHL sublicence for our intended storage, modeling, betting decision-support and QC use.

### Disposition

**Commercial technical candidate, not approved.** Before any account or paid plan, require written confirmation of KHL-specific sublicensing and permitted model/storage/QC rights, a source/collector/correction map for KHL fields, exact history availability, player-stat completeness and correction/version behavior. Do not treat SportStatsAPI as independent from Goalserve, Statorium or official KHL feeds until upstream lineage is established. No account, key or payment initiated.

References:
- https://sportstatsapi.com/coverage/hockey/russia/khl/
- https://sportstatsapi.com/legal/terms/
- https://www.khl.ru/documents/KHL_legal_regulations_2021_eng.pdf
- https://video.khl.ru/page/agreement/

## Current acquisition status

- Research and metadata audit only.
- No sample pack downloaded or imported.
- No API account/key/trial/subscription/payment/vendor contact.
- No source approved as primary or control.
- No Supabase migration, production ingest, deployment or merge.
- PR #52 remains Draft and unmerged.
