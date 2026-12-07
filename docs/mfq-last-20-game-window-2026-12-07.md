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
| KHL | KHL Webcaster adapter exists, but live hosted fetch is disabled pending owner-rights and sanctions review | Not collected; explicit gap |
| Association football | Team schedule, filtered to completed fixtures before the event date | Up to 20 completed matches |
| Tennis | Athlete game log, filtered to completed matches before the event date | Up to 20 completed matches per player |
| American football (NFL + NCAA) | NFL / college-football team-game-stat export | Up to 20 completed games |
| Volleyball | FIVB VIS adapter exists, but live hosted fetch is disabled pending commercial-use rights review | Not collected; explicit gap |
| MLB | Sports data MCP team-game-stat export | Up to 20 completed games |

## Detail and eligibility

- Team game-stat requests now ask the provider for 20 rows (the provider's public historical-data query supports a larger limit than 20).
- Association-football schedules retain up to 20 rows per team. To control provider request volume, detailed historical game summaries are currently attached to the two newest unique completed fixtures; the other 18 remain schedule/result context until deeper match-stat enrichment is added.
- The collector records actual row counts and keeps all collected material research-only. Completion filtering is fail-closed: a score or opponent field without an explicit final/completed status is not enough to enter the 20-game sample.
- Every slate, preview, history bundle and QC record remains `prediction_eligible=false`. A 20-game window is not proof of source independence or sufficient evidence for a calibrated betting prediction.
- KHL and FIVB VIS adapters are present as technical code only. Their live hosted fetches are disabled by default until the respective owner-rights/commercial-use reviews are documented. Neither direction has a last-20 history pipeline or prediction eligibility.
