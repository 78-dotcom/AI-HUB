# Match-Factor Quantum — data source register

## Current ingestion status

| Sport | Connector | Status | Notes |
|---|---|---|---|
| NHL | NHL Web API schedule | Implemented | Public schedule endpoint; not yet player/goalie history |
| Football | football-data.org v4 | Implemented | Requires token; free-plan coverage and quotas apply |
| NBA | Normalized CSV import | Available | Live provider not enabled until terms, fields and quota are verified |
| KHL | Normalized CSV import | Available | No undocumented/private endpoint is called |
| Tennis | Normalized CSV import | Available | Source license must be recorded before bulk import |

## Verified references

- NHL schedule endpoint: https://api-web.nhle.com/v1/schedule/YYYY-MM-DD. Schema is community-documented; validate fields against live responses.
- football-data.org v4: https://api.football-data.org/v4/matches?dateFrom=YYYY-MM-DD&dateTo=YYYY-MM-DD. Send X-Auth-Token. Docs: https://www.football-data.org/documentation/api and https://www.football-data.org/documentation/quickstart.
- Tennis historical data is not automatically commercially reusable. A Jeff Sackmann-derived dataset is documented as CC BY-NC-SA 4.0: https://github.com/tortuga-re/tennis/blob/main/DATA_LICENSE.md.

## Governance

1. Preserve original response JSON and SHA-256 hash for every retrieval.
2. Store UTC capture time and event start time separately.
3. Preserve append-only source snapshots; event rows are a latest-state convenience table.
4. Never infer a missing goalie, injury, lineup, player statistic or match status.
5. Every future feature must carry source, retrieval time and missingness.
6. Never mix post-start or post-match data into a pre-match prediction snapshot.
7. Do not redistribute datasets unless source terms explicitly permit it.

## Run locally

NHL: python research/match-factor-quantum/data_ingest.py nhl --date 2026-12-03

Football: set FOOTBALL_DATA_TOKEN in the environment, then run:
python research/match-factor-quantum/data_ingest.py football --date 2026-12-03

CSV import: python research/match-factor-quantum/data_ingest.py import-csv --sport NBA --file normalized_import_template.csv

Python standard library only. Never commit API tokens.