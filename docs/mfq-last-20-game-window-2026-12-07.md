# MFQ last-20 game context window

Effective on the MFQ research adapter branch from 2026-12-07.

## Rule

For every upcoming event, request and retain up to the **20 most recent completed games** for each participating team. For tennis, request and retain up to the **20 most recent completed matches** for each participating athlete.

The cutoff is the scheduled event date. Rows on or after the cutoff date, rows not marked completed, and rows without a parseable event date are excluded. Results are sorted newest-first before taking the 20-row window. If fewer than 20 valid rows are returned, retain the actual count; do not pad or silently treat the sample as complete.

## Current history coverage

| MFQ direction | Available evidence | Verified 20-game status |
|---|---|---|
| NHL | 11,236 raw rows; 64 teams have 20+ raw scored events. Sportsleader/ESPN, NHL.com Stats, NHL EDGE and MoneyPuck are disabled pending rights. | No verified 20 |
| NBA | 9,679 raw rows; 30 teams have 20+ raw scored events. Sportsleader/ESPN and NBA.com feeds are blocked pending rights. | No verified 20 |
| KHL | 835 raw rows; 22 teams have 20+ raw scored events. KHL.ru and KHL Webcaster are disabled; they are one upstream owner. | No verified 20 |
| Association football | 7,248 raw rows; 110 teams have 20+ raw scored events. OpenFootball + OpenLigaDB produce 588 two-source corroborated team-perspective score rows across 294 events and 18 Bundesliga teams (29–34 matches per team) in 2025/2026. This is a historical 1+1 fact-level pair, not a current-season sample. Team-perspective score history remains ineligible until two independent sources provide matching entity-level score/result rows; event-level home/away scores must not be used to infer team orientation. | Historical 20+ exists for 18 teams, but no verified 2026/2027 current-form window |
| Tennis | 10 raw player rows; no entity has 20 scored matches. Valuebetennis is a result-data candidate with field-level rights limitations; no independent pair is integrated. | No verified 20 |
| American football (NFL + NCAA) | 2,190 raw rows; 32 NFL teams and 26 NCAA teams have 20+ raw scored events. There are 0 eligible NFL 1+1 event groups after restricted ESPN/NFL/NCAA feeds were disabled; nflverse shares the NFL upstream owner. | No verified 20 |
| Volleyball | 52 entity-history rows; separate 4,846 match-result observations and 332 season aggregates are from one 2019 UW-Madison dataset with unmapped per-match provenance. FIVB VIS is disabled pending rights. | No verified 20 |
| MLB | 1,528 raw rows; 30 teams have 20+ raw scored events, but all lack canonical event keys. MLB Official Stats and Statcast/Baseball Savant are disabled pending written rights; Retrosheet is licensed for commercial use with attribution but is not yet ingested. | No verified 20 |

The 588 legacy two-source football rows are not sufficient for verified team-perspective history: the independent control must match each team entity's score and result, not only the event-level home/away score. The latest match date is in May 2026, so these rows are not a current-season sample or the latest 20 for a December 2026 fixture.

## Collection and integration status

The provider collector can request up to 20 completed games where the API supports it, but restricted feeds are blocked until written rights clearance. The Sportsleader/ESPN provider must not be called merely to list tools or inspect data before clearance. KHL Webcaster and FIVB VIS adapters also have in-code rights gates.

PR #76 adds a read-only /api/research/last20 endpoint that:
- validates strict pre-event cutoffs;
- requires exactly two distinct upstream-owner IDs (one primary plus one independent control) and exact field agreement for verified rows;
- reads the pre-verified football score view under the same archive-key RLS gate;
- chooses the freshest verified sample rather than preferring a larger stale sample;
- labels 2025/2026 Bundesliga history as historical baseline only;
- keeps prediction_eligible=false.

This code and its migrations are not deployed to the live Render service. No current-season all-eight-direction last-20 collection is active.

## Detail and eligibility

- Team game-stat requests now ask the provider for 20 rows (the provider's public historical-data query supports a larger limit than 20).
- Association-football schedules retain up to 20 rows per team. To control provider request volume, detailed historical game summaries are currently attached to the two newest unique completed fixtures; the other 18 remain schedule/result context until deeper match-stat enrichment is added.
- The collector records actual row counts and keeps all collected material research-only. Completion filtering is fail-closed: a score or opponent field without an explicit final/completed status is not enough to enter the 20-game sample.
- Every slate, preview, history bundle and QC record remains `prediction_eligible=false`. A 20-game window is not proof of source independence or sufficient evidence for a calibrated betting prediction.
- The shared Sportsleader/ESPN data feed is disabled by default across NHL, NBA, football, tennis, American football and MLB pending express rights. KHL and FIVB VIS adapters are present as technical code only and have separate rights gates. None of the eight directions currently has an authorized live last-20 collection path in this branch. The feature-window and filtering code is implemented and tested, but that does not make the restricted source data eligible.
