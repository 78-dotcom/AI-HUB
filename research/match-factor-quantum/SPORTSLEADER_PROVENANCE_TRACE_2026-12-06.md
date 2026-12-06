# Sportsleader provenance trace — 2026-12-06

## Result

The Production label `Sportsleader MCP — Match-Factor hosted endpoint` is not a defensible upstream-source identity. It is an umbrella label attached to **14,876 participant-history rows across five sports**. The row-level URLs point mainly to GitHub-hosted Parquet exports and ESPN pages; several row notes explicitly identify Match-Factor MCP v0.10.1 as the retrieval adapter. That distinction matters: the MCP may have been the transport/query path, but it is not the independent upstream owner of the data it returns.

The hosted MCP service is a transport/normalization layer. Its code and documentation identify ESPN as the principal live-data upstream and `WalrusQuant/sportsleader-data` as its historical Parquet source. The Parquet repository itself says its files are convenience copies of underlying public-source data, chiefly ESPN, and that no licence to the underlying data is granted by the repository's MIT licence.

**Disposition:** keep both Sportsleader source records unqualified and unmapped to an upstream owner. Do not count either as independent from ESPN or from any other named upstream represented in the exports. Do not promote the current source labels into Primary or Control roles.

## 1. Production row-level evidence

Read-only queries against Production project `qklegntwetagsgdctrlr` found:

| Production source record | Rows | Distinct match IDs | Sports | Collected UTC |
|---|---:|---:|---|---|
| Sportsleader MCP — Match-Factor hosted endpoint | 14,876 | sport-specific totals below | MLB, NBA, NCAA football, NFL, NHL | 2026-12-04 19:52–21:01 |
| Sportsleader Data Releases | 9,607 | 459 | NHL | 2026-12-04 20:07–20:16 |

Breakdown of the 14,876 rows labelled as the hosted MCP endpoint:

| Sport | Rows | Distinct match IDs |
|---|---:|---:|
| MLB | 1,500 | 784 |
| NBA | 9,635 | 1,131 |
| NCAA_FOOTBALL | 661 | 550 |
| NFL | 1,499 | 750 |
| NHL | 1,581 | 857 |

Important observations:

- The source record's `base_url` is the hosted `/mcp` endpoint, but the history rows' `source_url` values resolve to `github.com/WalrusQuant/sportsleader-data` / its Releases and, for a subset of NBA rows, `www.espn.com`.
- NBA notes explicitly describe player logs as `sportsleader-data/ESPN export`; other notes describe the historical games export through Match-Factor MCP v0.10.1. These identify an adapter/distribution path, not an independent upstream owner.
- Several notes say records were not independently cross-checked. A note that some scores were matched against MLB.com or Land of Basketball applies only to the named rows and fields; it does not make the entire export an independent second source.
- Both Sportsleader source records have `upstream_owner_id = NULL`. The current `source_owner_registry` has no ESPN owner record. A source-name label and a GitHub URL are not substitutes for upstream-owner mapping.
- The row timestamps cluster in a short import window on 2026-12-04. They are collection/import timestamps, not the original event-time publication timestamps and not proof of when a source first published or corrected a value.

## 1.1 Field-level clues from Production notes

A second read-only aggregation grouped the MCP-labelled rows by sport, exact note prefix and URL host. This narrows which fields might have independent evidence, but it does not yet establish a valid per-field provenance manifest.

| Sport | Rows | What the row notes actually say |
|---|---:|---|
| MLB | 1,500 | All row URLs point to Sportsleader GitHub Releases. 94 rows contain a note that the official score was matched to MLB.com for the stated dates/games. This supports a possible **score-only** Control lead for those rows, not independent provenance for batting/pitching stats. |
| NBA | 9,607 | Sportsleader GitHub export. 7,241 rows explicitly say player game logs are ESPN exports and are **not independently cross-checked**. A separate 28 rows use an ESPN scoreboard URL and are also marked not independently cross-checked. |
| NBA | 16 | Player box lines are noted as matched against Land of Basketball for Nov 2–30, 2026. This is a candidate score/stat cross-check only for the specific named player-log rows; rights, exact fields and owner independence still need review. |
| NBA | 22 | Notes refer to NBA.com official game recap listings. NBA.com remains excluded from Match-Factor betting analysis under the project's existing rights restriction; these rows cannot be treated as an eligible Control feed. |
| NBA | 3 | Notes mention NBA.com score/recap checks. Same restriction applies; do not use as an eligible Control. |
| NCAA_FOOTBALL | 661 | GitHub Releases; the 520-row primary sample is explicitly described as single-source pending official NCAA/CFP score verification. |
| NFL | 1,499 | GitHub Releases; no independent source is identified in the returned note groups. |
| NHL | 1,581 | GitHub Releases. 14 rows explicitly say not independently cross-checked. Team-game stats are explicitly marked not independently cross-checked; goalie logs say historical starter flags are not reliable for identifying the actual game starter. |

Counts above are counts of participant-history rows, not unique games; the same match can contribute multiple team/player rows. Note text is an audit clue, not cryptographic proof that a cross-check was performed. In particular, do not treat a note string as an actual Control observation unless the original Control URL, exact field/value, observation time, owner and rights basis can be recovered.

## 1.2 Reconciliation against the separate Production source registry

The source registry already contains some distinct providers, but the corresponding row-level evidence is uneven:

| Source record | Registry state | Existing history / observations | Assessment |
|---|---|---:|---|
| ESPN Sports | enabled; owner unmapped | 0 history / 119 observations | Owner must be identified before use. The 119 observations include 56 probable NHL goalie items, 31 NHL injury items and 29 NBA injury items; all 116 injury/probable-goalie observations lack canonical event and fact keys. All 29 NBA injury observations also lack `valid_for_utc`. They cannot pass the verified-fact key/time requirements. |
| Land of Basketball Player Game Logs | enabled; owner unmapped | 0 history / 0 observations | The 16 cross-check mentions in Sportsleader notes have no separate Control observation rows. No independent QC credit. |
| MLB Official Stats | enabled; MLB owner mapped | 28 history / 2 observations | Has 14 distinct match IDs in participant history; some notes also mention Baseball-Reference. Potential MLB score Control evidence is narrow and must be checked field-by-field. |
| NBA.com Stats | disabled; NBA owner mapped | 44 history / 12 observations | Raw legacy records remain present although the source is disabled. They must not be used in betting analysis or as a Control source. |
| NBA.com Game Recaps | disabled; NBA owner mapped | 0 history / 2 observations | Same gambling-related restriction; not eligible as Primary or Control. |
| NHL.com Stats | enabled; NHL owner mapped | 8 history / 110 observations | Official NHL owner group. However, all 100 `lineup_snapshot` observations lack canonical event and fact keys; the generic `https://www.nhl.com/stats/` URL is not a match-specific evidence link. They are not verified match-level lineup facts. |
| NHL EDGE | enabled; same NHL owner group | 0 history / 0 observations | Same owner as NHL.com Stats; never count as a second independent owner. |

**Additional source-attribution defect:** the source record named `ESPN Sports` contains NBA and NFL `final_result` observations whose URLs are CBS Sports, plus an NBA recap URL on `espntoday.pages.dev`. These URLs do not establish ESPN as the publisher. The notes themselves call the CBS entries “CBS/ESPN” or “ESPN/CBS”, which is not a valid single-owner attribution. Split source identity by the actual publisher and preserve the ESPN adapter separately, or leave these observations unqualified until exact upstream lineage is recovered.

The NBA.com Stats participant-history rows have URLs on `nba.com` and notes describing final-score/quarter-score checks. Although the source is currently disabled and the read gates should exclude it, the raw rows remain in Production. This is another reason to keep the historical raw archive distinct from verified model inputs. Separately, all 29 ESPN NBA injury observations lack `valid_for_utc`, and all 56 ESPN probable-goalie observations lack canonical event/fact keys. NHL.com has 100 lineup snapshots with the same missing-key problem. These observations are not eligible for event-time verification as currently stored.

## 1.3 NHL Data Releases: player-log truncation and goalie semantics

A separate note-group audit of the 9,607-row `Sportsleader Data Releases` batch found:

| Dataset note | Rows | Distinct match IDs | Explicit limitation |
|---|---:|---:|---|
| NHL skater logs, first team-scoped export | 6,750 | 224 | Hard cap of 250 rows; may truncate deeper roster players; candidate players require player-filtered last-20 query and independent verification. |
| NHL skater logs, second team-scoped export | 1,250 | 63 | Same 250-row team cap and truncation warning. |
| NHL goalie game logs | 867 | 455 | Historical participation only; not a reliable future starter indicator. |
| NHL team-game stats | 626 | 327 | Explicitly marked not independently cross-checked. |
| NHL goalie game logs (older/alternate note) | 94 | 85 | Starter flag explicitly unverified; must not identify actual starter. |
| NHL goalie performance lines with note-level official recap cross-check | 6 | 3 | Six rows mention an official NHL recap check; exact per-field URLs/values still need manifest-level validation. |

These six note groups cover 9,593 rows; 14 rows remain in other note templates not enumerated above. These are row counts, not unique games. The source notes themselves warn that skater team queries can truncate players. Therefore the dataset cannot support complete last-10 / last-20 player coverage by team without player-specific queries. The goalie starter flag must never be treated as a confirmed pre-match starter; it records historical participation and is not a forecast/announcement. No source owner is assigned to Sportsleader Data Releases, and its GitHub Release URL is a distribution location, not the upstream provider.

## 2. Upstream map from the deployed MCP and data-repository documentation

The deployed MCP commit inspected was `2b7b9b3ed63f2c606264892483577b23e595628e` (Render reports version 0.10.1). Its README documents 43 live-data tools plus historical Parquet query tools. The MCP's live scoreboard, game summary, player/team stats, injuries, transactions, odds and search functions primarily call ESPN. The MCP's historical export reads Parquet files published by `WalrusQuant/sportsleader-data` GitHub Releases.

The data repository README explicitly describes its exports as convenience copies and names the underlying sources. The resulting source map is:

| Dataset / fields | Documented upstream | Owner treatment |
|---|---|---|
| Games, results, team box scores, team-game counting stats | ESPN | ESPN owner; Sportsleader is only a mirror/transport |
| NBA player game logs | ESPN | ESPN owner |
| NHL skater and goalie game logs | ESPN | ESPN owner |
| MLB batting and pitching game logs | ESPN | ESPN owner |
| NFL and FBS college-football player logs | ESPN | ESPN owner |
| Injury data | ESPN, plus NBA official injury report and NFL practice report | Separate owner only for the specifically sourced official-report rows |
| Transactions | ESPN, plus MLB Stats API | Separate MLB owner only for rows actually sourced from MLB Stats API |
| NHL post-game starting goalies, lines and defensive pairs | Official NHL API / shift charts | NHL owner; do not merge with ESPN ownership |
| NBA announced starting lineups | NBA.com feed | NBA owner; **excluded from Match-Factor betting analysis** under the project's existing rights restriction |
| Weather | ESPN conditions plus National Weather Service | Separate NWS owner only for NWS forecast fields |
| Older lineup/probable rows | May include Daily Faceoff | Daily Faceoff is a separate provider; provenance must be row-specific and older rows must not be assumed to share the current pipeline |

The repository README says its licence does not grant rights to the underlying source data. The MIT licence for the MCP software likewise does not grant rights to ESPN, league, sportsbook, or other underlying data.

## 3. Match-Factor ingestion-code reconciliation

The current `main` branch of `78-dotcom/AI-HUB` was inspected:

- `research/match-factor-quantum/data_ingest.py` supports a guarded football-data.org adapter, a disabled NHL direct adapter pending written permission, and normalized CSV imports with mandatory rights declarations.
- It contains no Sportsleader MCP client, no Sportsleader API call, and no import routine that writes to Production Supabase.
- The older Draft PR #12 (`feature/mfq-data-ingestion`) also adds only a local SQLite event/snapshot collector and normalized CSV import. It does not write to the current Production `mfq.entity_match_history` table.
- The older tennis data-foundation branch has a separate Valuebetennis-to-`mf_events` PostgreSQL importer, but that is a different schema and source; it does not explain the Sportsleader batch.

The checked-in ingestion paths therefore do not explain the Production history rows labelled with the hosted MCP source record.

This confirms a provenance gap, not necessarily a data-integrity failure in every row. Some row notes explicitly name MCP v0.10.1 as a retrieval adapter, but the exact importer that wrote those observations into Supabase is not established. The rows may have been imported by a one-off research script, a separate branch, or a manual workflow. No attempt was made to infer or fabricate it.

## 4. Safe source-owner and QC treatment

Until the historical import process and field-level provenance are recovered:

1. Preserve the existing rows as raw research history, but classify the two Sportsleader records as **unmapped distribution sources**.
2. Do not count Sportsleader MCP and Sportsleader Data Releases as two owners.
3. For fields documented as ESPN-derived, count only ESPN as the upstream owner. The MCP endpoint, Parquet export, and GitHub release are not additional owners.
4. For NHL post-game starter/lineup fields, only assign NHL as owner where the row can be tied to the official NHL API / box score / shift chart. Do not infer this from the generic Sportsleader label.
5. For MLB Stats API, NBA official reports, NFL practice reports, NWS and Daily Faceoff, require row-level dataset/field provenance before owner assignment.
6. Treat the 94 MLB.com note rows as possible score-only Control candidates, pending exact match/score/URL/time and rights review. Do not use the note itself as proof of completed QC.
7. Do not use NBA.com rows as a Control for betting analysis. The 16 Land of Basketball cross-check notes are a separate lead, but not approved until field-level evidence and rights are verified.
8. Keep `upstream_owner_id` null until the provenance is verified. Do not backfill it from source names or notes alone.
9. Do not promote these rows to Primary or Control. The existing Production verified participant-history view remains zero rows; this trace does not change that gate.

## 5. Next engineering action

Recover the exact 2026-12-04 import workflow from GitHub Actions history, Render logs, branch history and any research scripts. The required artifact is a reproducible manifest mapping each inserted history row (or homogeneous import batch) to:

- importer name, repository commit and run ID;
- MCP tool / Parquet dataset / source endpoint actually called;
- upstream source owner for each field family;
- original source event ID and immutable source URL;
- source-published or source-updated/correction timestamp, if provided;
- Match-Factor retrieval timestamp and raw-response or file SHA-256;
- rights basis for storage, analysis, betting-related use and any redistribution;
- any independent Control observation and its own owner/provenance.

If the import script/run cannot be recovered, mark that legacy batch as provenance-unresolved. Do not retroactively label it as MCP-collected merely because the source record's display name says so.

## 6. Render and GitHub Actions reconciliation

The Render logs for 2026-12-04 19:45–21:15 UTC show:

- `match-factor-sports-data` started on port 10000 at 19:49:47 UTC.
- No application or request logs were returned for MCP tool calls in the queried window; the only retained MCP entries were the service startup messages.
- The AI-HUB web service and the AI-HUB migration-bridge service returned no logs in that window. This does not identify a Supabase importer.
- The first Production rows under the generic MCP source label were collected at 19:52:38 UTC, shortly after the MCP service boot. This timing is consistent with the MCP being used as a retrieval adapter, but without request logs it does not prove which tool calls or payloads were used.

The historical data repository's GitHub Actions records show:

- The 2026-12-04 10:15:07 UTC `Nightly data update` run completed successfully at 10:17:19 UTC, including the `Update games and current snapshots` step. This matches the 10:16:22 UTC export timestamp written into the NBA player-log notes.
- The scheduled runs at 18:01:28 UTC and 19:01:29 UTC both completed successfully but skipped the Install and Update steps after the `Decide whether to update` check. They did not rebuild the export during the Supabase import window.

This narrows the likely chain to: data export refreshed around 10:16 UTC; MCP service started around 19:49 UTC; research rows were imported into Supabase from roughly 19:52–21:01 UTC. The exact MCP request sequence and the client/importer that wrote the Supabase rows remain unproven.

## References inspected

- MCP server repository at deployed commit: https://github.com/WalrusQuant/sports-leader-mcp/tree/2b7b9b3ed63f2c606264892483577b23e595628e
- MCP server README (live ESPN feeds and historical export description): https://github.com/WalrusQuant/sports-leader-mcp/blob/2b7b9b3ed63f2c606264892483577b23e595628e/README.md
- Historical data repository README and explicit source/licence disclosure: https://github.com/WalrusQuant/sportsleader-data/blob/main/README.md
- Match-Factor ingestion module: https://github.com/78-dotcom/AI-HUB/blob/main/research/match-factor-quantum/data_ingest.py
- Historical data update run, 2026-12-04 10:15 UTC: https://github.com/WalrusQuant/sportsleader-data/actions/runs/47314137696
- Scheduled run, 2026-12-04 19:01 UTC: https://github.com/WalrusQuant/sportsleader-data/actions/runs/47403901894
- Local SQLite ingestion Draft PR #12: https://github.com/78-dotcom/AI-HUB/pull/12

## Audit boundary

All Supabase inspection was read-only. Render logs, GitHub Actions and source repositories were inspected read-only. No Production rows, source records, owner mappings, migrations, service settings, deployments, or secrets were changed. No source was promoted.
