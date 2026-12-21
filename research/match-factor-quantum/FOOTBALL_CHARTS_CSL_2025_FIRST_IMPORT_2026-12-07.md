# Match-Factor — first historical match-result import (2026-12-07)

## Import performed

Source:
- Repository: https://github.com/ddevetak/football-dataset-zh
- File: csl_2025_results.csv
- Licence: CC BY 4.0
- Required attribution: Data by football-charts.com
- Git blob SHA-1: 237691a3aef025488d70a3641ea06799a778427d
- GitHub-reported file size: 32,229 bytes
- Source path: https://github.com/ddevetak/football-dataset-zh/blob/main/csl_2025_results.csv

Dataset scope:
- Competition: Chinese Super League
- Season: 2025
- 240 completed matches
- Date range: 2025-02-22 to 2025-11-22
- Fields: league, country, season, match date, kickoff UTC, home/away teams, half-time score, full-time score, home/away/total goals, result, first goal time and all goal times.

## Validation before insert

The CSV was parsed before any database write.

| Check | Result |
|---|---:|
| Parsed rows | 240 |
| Expected columns | 17 |
| Rows with incorrect column count | 0 |
| Duplicate (date, home, away) keys | 0 |
| Final-score arithmetic/result mismatches | 0 |
| Goal-minute count vs total-goals mismatches | 0 |
| Positive-score matches without goal-time field | 0 |
| Missing final scores | 0 |

All 240 rows passed the checks.

## Supabase write

Inserted 240 observations into mfq.research_observations:
- sport = FOOTBALL
- competition = Chinese Super League 2025
- fact_type = historical_match_result
- confidence = single_source
- Source ID: c7e3f5b9-f706-4233-88b7-6ceb1e1cf762
- Canonical key includes league, season, date, home and away teams.
- fact_value stores the complete score record and goal-time list.
- valid_for_utc stores the published UTC kickoff.
- Source URL, CC BY 4.0 and attribution are preserved in each observation.

Post-insert database check:
- 240 rows
- 240 unique canonical event keys
- first match 2025-02-22
- last match 2025-11-22
- 0 missing final scores
- 0 goal-minute count mismatches

No existing pre-match state was overwritten. No production table schema, RLS or grants were changed.

## Interpretation and limitations

- These 240 rows are one complete league-season sample, not the full Football Charts 92-league archive.
- The source is a compiled Football Charts dataset based on public match reports. It is recorded as one source family and single_source, not independently corroborated.
- No odds, xG, shots, lineups, player statistics, injuries or event-level possession data are included.
- The full Football Charts 2026.10 dataset (76,991 matches, 92 leagues, DOI 10.5281/zenodo.23348754) is pinned as a candidate. The official page reports SHA-256 08d1a0863d703550fe6e7fb1ef9faed4ea3cea95c664012373b1a1e1f159be10 for its 1.3 MB ZIP. The full ZIP has not been downloaded in this session.

## Next steps

1. Obtain the full Football Charts ZIP through a permitted file-transfer path and verify the published SHA-256 before extraction.
2. Parse the full archive in dry-run mode; compare row counts, duplicates, date/competition coverage, score arithmetic and goal-minute consistency.
3. Import only after dry-run validation, preserving the same source ID and row-level provenance.
4. Continue with the pinned NFL games.csv release and exact Retrosheet/HSP file versions.
