# Sportsleader provenance trace — 2026-12-06

## Result

The Production label `Sportsleader MCP — Match-Factor hosted endpoint` is not a defensible upstream-source identity. It is an umbrella label attached to **14,876 participant-history rows across five sports**, but the row-level evidence points mainly to GitHub-hosted Parquet exports and ESPN URLs—not to the hosted MCP endpoint itself.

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
- NBA notes explicitly describe player logs as `sportsleader-data/ESPN export`; other notes describe the historical games export through Match-Factor MCP v0.10.1. Those are distribution/adapter labels, not independent upstream provenance.
- Several notes say records were not independently cross-checked. A note that some scores were matched against MLB.com or Land of Basketball applies only to the named rows and fields; it does not make the entire export an independent second source.
- Both Sportsleader source records have `upstream_owner_id = NULL`. The current `source_owner_registry` has no ESPN owner record. A source-name label and a GitHub URL are not substitutes for upstream-owner mapping.
- The row timestamps cluster in a short import window on 2026-12-04. They are collection/import timestamps, not the original event-time publication timestamps and not proof of when a source first published or corrected a value.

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
- The current ingestion module therefore does not explain the Production history rows labelled with the hosted MCP source record.

This confirms a provenance gap, not necessarily a data-integrity failure in every row. The rows may have been imported by a one-off research script, a separate branch, or a manual workflow. The exact import script/run record has not yet been identified. No attempt was made to infer or fabricate it.

## 4. Safe source-owner and QC treatment

Until the historical import process and field-level provenance are recovered:

1. Preserve the existing rows as raw research history, but classify the two Sportsleader records as **unmapped distribution sources**.
2. Do not count Sportsleader MCP and Sportsleader Data Releases as two owners.
3. For fields documented as ESPN-derived, count only ESPN as the upstream owner. The MCP endpoint, Parquet export, and GitHub release are not additional owners.
4. For NHL post-game starter/lineup fields, only assign NHL as owner where the row can be tied to the official NHL API / box score / shift chart. Do not infer this from the generic Sportsleader label.
5. For MLB Stats API, NBA official reports, NFL practice reports, NWS and Daily Faceoff, require row-level dataset/field provenance before owner assignment.
6. Keep `upstream_owner_id` null until the provenance is verified. Do not backfill it from source names or notes alone.
7. Do not promote these rows to Primary or Control. The existing Production verified participant-history view remains zero rows; this trace does not change that gate.

## 5. Next engineering action

Recover the exact 2026-12-04 import workflow from GitHub Actions history, Render logs, branch history and any research scripts. The required artifact is a reproducible manifest mapping each inserted history row (or homogeneous import batch) to:

- importer name, repository commit and run ID;
- MCP tool / Parquet dataset / source endpoint actually called;
- upstream source owner for each field family;
- original source event ID and immutable source URL;
- source-published or source-updated timestamp, if provided;
- Match-Factor retrieval timestamp and raw-response or file SHA-256;
- rights basis for storage, analysis, betting-related use and any redistribution;
- any independent Control observation and its own owner/provenance.

If the import script/run cannot be recovered, mark that legacy batch as provenance-unresolved. Do not retroactively label it as MCP-collected merely because the source record's display name says so.

## References inspected

- MCP server repository at deployed commit: https://github.com/WalrusQuant/sports-leader-mcp/tree/2b7b9b3ed63f2c606264892483577b23e595628e
- MCP server README (live ESPN feeds and historical export description): https://github.com/WalrusQuant/sports-leader-mcp/blob/2b7b9b3ed63f2c606264892483577b23e595628e/README.md
- Historical data repository README and explicit source/licence disclosure: https://github.com/WalrusQuant/sportsleader-data/blob/main/README.md
- Match-Factor ingestion module: https://github.com/78-dotcom/AI-HUB/blob/main/research/match-factor-quantum/data_ingest.py

## Audit boundary

All Supabase inspection was read-only. No Production rows, source records, owner mappings, migrations, service settings, deployments, or secrets were changed. No source was promoted.
