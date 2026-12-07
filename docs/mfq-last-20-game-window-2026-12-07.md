# MFQ last-20 game context window

Effective on the MFQ research adapter branch from 2026-12-07.

## Rule

For every upcoming event, request and retain up to the **20 most recent completed games** for each participating team. For tennis, request and retain up to the **20 most recent completed matches** for each participating athlete.

The cutoff is the scheduled event date. Rows on or after the cutoff date, rows not marked completed, and rows without a parseable event date are excluded. Results are sorted newest-first before taking the 20-row window. If fewer than 20 valid rows are returned, retain the actual count; do not pad or silently treat the sample as complete.

## Current collection paths

| MFQ direction | Current history source | Window |
|---|---|---:|
| NHL | Sportsleader/ESPN-origin team-game-stat adapter exists, but collection is disabled pending express rights | Not collected; rights hold |
| NBA | Sportsleader/ESPN-origin adapter and NBA.com cross-check are disabled for MFQ model collection pending rights | Not collected; rights hold |
| KHL | KHL Webcaster adapter exists, but live hosted fetch is disabled pending owner-rights and sanctions review | Not collected; rights hold |
| Association football | Sportsleader/ESPN-origin schedule and summaries are disabled pending express rights; football-data.org remains separately gated | Not collected; rights hold |
| Tennis | Sportsleader/ESPN-origin athlete logs are disabled pending express rights; alternative archive not yet wired | Not collected; rights hold |
| American football (NFL + NCAA) | Sportsleader/ESPN-origin game stats disabled; nflverse schedule/results candidate pinned but not ingested | Not collected; rights/source gap |
| Volleyball | FIVB VIS adapter exists, but live hosted fetch is disabled pending commercial-use rights review | Not collected; rights hold |
| MLB | Sportsleader/ESPN-origin team-game-stat adapter disabled pending express rights; Retrosheet archive not yet ingested | Not collected; rights/source gap |

## Detail and eligibility

- Team game-stat requests now ask the provider for 20 rows (the provider's public historical-data query supports a larger limit than 20).
- Association-football schedules retain up to 20 rows per team. To control provider request volume, detailed historical game summaries are currently attached to the two newest unique completed fixtures; the other 18 remain schedule/result context until deeper match-stat enrichment is added.
- The collector records actual row counts and keeps all collected material research-only. Completion filtering is fail-closed: a score or opponent field without an explicit final/completed status is not enough to enter the 20-game sample.
- Every slate, preview, history bundle and QC record remains `prediction_eligible=false`. A 20-game window is not proof of source independence or sufficient evidence for a calibrated betting prediction.
- The shared Sportsleader/ESPN data feed is disabled by default across NHL, NBA, football, tennis, American football and MLB pending express rights. KHL and FIVB VIS adapters are present as technical code only and have separate rights gates. None of the eight directions currently has an authorized live last-20 collection path in this branch. The feature-window and filtering code is implemented and tested, but that does not make the restricted source data eligible.
