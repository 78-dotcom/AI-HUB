> **Historical snapshot — superseded by the live audit.** Counts, table names and coverage status in this document describe an earlier import stage and must not be used as current production figures or active source policy. The current production inventory and exact 1+1 evidence contract are documented in `docs/mfq-research-data-qc-2026-12-07.md`. The active rule is exactly one primary source plus one independent control source per fact across all eight directions.

# Match-Factor — football historical imports (2026-12-07)

## Supabase historical results now stored

Two source files from two dataset families were parsed, validated and imported into mfq.research_observations. Every row is marked single_source; no independence is claimed or required.

| Competition | Season | Imported rows | First date | Last date | Licence | Source |
|---|---:|---:|---|---|---|---|
| Chinese Super League | 2025 | 240 | 2025-02-22 | 2025-11-22 | CC BY 4.0 | Football Charts |
| English Premier League | 2025-26 | 380 | 2025-08-15 | 2026-05-24 | CC0 1.0 | OpenFootball |
| **Total** | | **620** | | | | |

## 1. Football Charts — Chinese Super League 2025

- Repository: https://github.com/ddevetak/football-dataset-zh
- File: csl_2025_results.csv
- Git blob SHA-1: 237691a3aef025488d70a3641ea06799a778427d
- GitHub-reported size: 32,229 bytes
- Licence: CC BY 4.0
- Attribution: Data by football-charts.com
- Rows: 240

Pre-insert validation:
- 17 columns, no malformed row widths.
- 240 unique (date, home, away) keys.
- 0 final-score arithmetic/result mismatches.
- 0 goal-minute count mismatches.
- 0 missing final scores.

Post-insert database validation:
- 240 rows / 240 unique canonical event keys.
- 0 missing final scores.
- 0 goal-minute count mismatches.

Stored fields include UTC kickoff, teams, half-time/full-time score, result, goals and goal-time list. Source family is Football Charts compiled from public match reports.

## 2. OpenFootball — English Premier League 2025-26

- Repository: https://github.com/openfootball/england
- File: 2025-26/1-premierleague.txt
- Git blob SHA-1: 918adf1c0af4f613c73530cb528ab0df72461cfb
- GitHub-reported size: 51,782 bytes
- Repository licence: CC0 1.0 (commercial reuse and modification permitted)
- Rows: 380
- Teams: 20
- Rounds: 38

Pre-insert parser checks:
- 380 match rows parsed.
- 380 unique (date, home, away) keys.
- 0 unparsed match rows.
- 0 negative scores.
- Half-time scores did not exceed corresponding full-time scores.

Post-insert database validation:
- 380 rows / 380 unique canonical event keys.
- Date range 2025-08-15 through 2026-05-24.
- 0 missing full-time scores.
- 0 negative scores.

Stored fields include date, round, home/away teams, full-time score, half-time score and result. The file does not declare a time zone for kickoff times, so the published clock is retained as local time and valid_for_utc is left null. No invented UTC conversion.

## Database mapping

Both datasets use:
- sport = FOOTBALL
- fact_type = historical_match_result
- confidence = single_source
- Source-specific source_id and URL
- Stable canonical event key built from sport/competition/season/date/home/away
- Complete source-file hash and CC0/CC BY attribution details in fact_value/notes

No existing pre-match state was overwritten. No production table schema, RLS or grants were changed.

## Limitations

These are historical score/results datasets only. They do not provide the detailed features needed for the complete Match-Factor model:
- lineups, injuries and suspensions;
- shots, xG, possession, pressing or event data;
- player-level form;
- odds, line movement or market history.

The Football Charts full 92-league archive and WFD 114,654-result dataset remain pinned candidates; neither has been bulk-imported. These 620 rows are not presented as a complete football history or as a verified betting model.

## Next steps

1. Obtain and validate the full Football Charts 2026.10 ZIP using its published SHA-256.
2. Pin and import the WFD v1.0.0 CC BY 4.0 dataset, retaining per-row upstream source/licence.
3. Add more OpenFootball leagues/seasons where coverage and CC0 terms are clear.
4. Continue historical imports for NFL and MLB, and bounded historical archives for NHL and tennis.
5. Keep KHL, NBA and volleyball source use within their source-specific rights boundaries.
