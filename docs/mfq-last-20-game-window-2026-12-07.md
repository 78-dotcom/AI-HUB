# MFQ last-20 game context window

Effective on the MFQ research adapter branch from 2026-12-07.

## Rule

For every upcoming event, request and retain up to the **20 most recent completed games** for each participating team. For tennis, request and retain up to the **20 most recent completed matches** for each participating athlete.

The cutoff is the scheduled event date. Rows on or after the cutoff date, rows not marked completed, and rows without a parseable event date are excluded. Results are sorted newest-first before taking the 20-row window. If fewer than 20 valid rows are returned, retain the actual count; do not pad or silently treat the sample as complete.

## Current collection paths

| MFQ direction | Current history source | Window |
|---|---|---:|
| NHL | Sports data MCP team-game-stat export | Up to 20 completed games |
| NBA | Sports data MCP team-game-stat export; NBA.com scoreboard remains the official slate cross-check | Up to 20 completed games |
| KHL | No KHL league/history coverage in the current live provider plan | Not collected; explicit gap |
| Association football | Team schedule, filtered to completed fixtures before the event date | Up to 20 completed matches |
| Tennis | Athlete game log, filtered to completed matches before the event date | Up to 20 completed matches per player |
| American football (NFL + NCAA) | NFL / college-football team-game-stat export | Up to 20 completed games |
| Volleyball | Official FIVB VIS schedule integrated for FIVB-organized competitions; per-team historical retrieval not yet integrated | No last-20 history yet; explicit gap |
| MLB | Sports data MCP team-game-stat export | Up to 20 completed games |

## Detail and eligibility

- Team game-stat requests now ask the provider for 20 rows (the provider's public historical-data query supports a larger limit than 20).
- Association-football schedules retain up to 20 rows per team. To control provider request volume, detailed historical game summaries are currently attached to the two newest unique completed fixtures; the other 18 remain schedule/result context until deeper match-stat enrichment is added.
- The collector records actual row counts and keeps all collected material research-only.
- Every slate, preview, history bundle and QC record remains `prediction_eligible=false`. A 20-game window is not proof of source independence or sufficient evidence for a calibrated betting prediction.
- KHL remains a provider-coverage gap requiring a separate adapter. Volleyball now has an official FIVB VIS schedule source integrated, but VIS coverage is limited to FIVB-organized competitions and the per-team last-20 history fetch is not yet implemented; it is therefore not a complete volleyball history pipeline.
