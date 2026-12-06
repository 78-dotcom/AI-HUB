# Football sample-level provenance audit — 2026-12-06

## Scope and decision

Research-only sample check for the 2024/25 Dutch Eredivisie. It tests the World Football Database (WFD) lineage against a separately maintained official club match centre and additional public result indexes.

**No event is promoted to verified history. OpenLigaDB's row was not retrieved in this environment, and fewer than three independently established score-source owners were demonstrated. No data was written to Supabase.**

## Sample event

| Field | Candidate value |
|---|---|
| Competition | Netherlands Eredivisie |
| Season | 2024/25 |
| Date | 2024-12-22 |
| Home | PSV |
| Away | Feyenoord |
| Full-time score | 3–0 |
| Half-time score | Not recorded in the sample file inspected |
| Match identity | PSV–Feyenoord league match; distinguish from the separate 2025-02-05 KNVB Cup fixture |

## Evidence inspected

1. **OpenFootball source file** — repository openfootball/football.json, file 2024-25/nl.1.json, retrieved from branch master. It contains PSV vs Feyenoord on 2024-12-22 with FT 3–0. Retrieved Git blob SHA: 668124659dac4fe9ab3a956a7b72b8b91b7c7bbb. The branch name is mutable; future ingestion must pin a commit SHA and file checksum.
   - https://github.com/openfootball/football.json/blob/master/2024-25/nl.1.json

2. **PSV official match centre** — club-hosted match page reports PSV 3–0 Feyenoord on 22 December 2024; timeline records PSV goals at 19', 27' and 63'. This is a primary club source for the fixture and result.
   - https://www.psv.nl/match-center/wedstrijd/psv-feyenoord-22-12-2024?toplevel=timeline

3. **KNVB competition programme** — official competition schedule identifies PSV–Feyenoord as a league fixture on 22 December 2024. The inspected schedule confirms fixture identity/date, not final score.
   - https://www.knvb.nl/downloads/bestand/28902/najaarsprogrammaeredivisiepublicatie#page=6

4. **Sportaurus** — public 2024/25 Eredivisie results index reports PSV Eindhoven 3–0 Feyenoord Rotterdam on 22 December. It is a secondary result index; upstream collection lineage has not been established.
   - https://sportaurus.com/league/eredivisie/2024-2025

5. **TopscorerVoetbal** — public 2024/25 Eredivisie results page includes the season schedule/results. It is a secondary result index; independent upstream ownership relative to Sportaurus and OpenFootball has not been established.
   - https://www.topscorervoetbal.nl/eredivisie/standen-en-wedstrijden-2024/2025

## Source-lineage assessment

- WFD's published release states that its included Dutch Eredivisie rows come from OpenFootball's football.json. Therefore **WFD and the OpenFootball file are one upstream lineage**, not two confirmations.
- The inspected OpenFootball file confirms the event row and score. This pass did not download and inspect the WFD CSV row itself.
- PSV's official match centre is a separate first-party club source for the result.
- KNVB independently confirms the scheduled fixture identity/date, but the inspected document does not confirm the final score.
- Sportaurus and TopscorerVoetbal both display the result, but their underlying collection lineages were not proven independent. They are leads, not counted as separate independent owners.
- OpenLigaDB states that records are community-entered and not imported from third-party databases, and that data is licensed under ODbL 1.0. Its API endpoint and the relevant match row were not successfully retrieved during this pass. It is **not counted as a confirmation**.

## Provisional comparison

| Field | OpenFootball row | PSV official page | KNVB schedule | Secondary indexes |
|---|---|---|---|---|
| Date | 2024-12-22 | 22 Dec 2024 | 22 Dec 2024 | 22 Dec 2024 |
| Home / away | PSV / Feyenoord | PSV / Feyenoord | PSV / Feyenoord | PSV / Feyenoord |
| FT score | 3–0 | 3–0 | Not stated | 3–0 |
| Match type | Eredivisie row | Club match centre | Eredivisie programme | Eredivisie season |
| Independence status | OpenFootball lineage | Separate club owner | Competition authority | Upstream lineage unresolved |

No discrepancy was observed in the date, home/away order or final score among sources that state those fields. This is **not** a three-owner verification: only OpenFootball and PSV are presently established as distinct relevant score lineages, while KNVB confirms the fixture but not the score.

## Data-quality distinction

The same teams also played a KNVB Cup match on 2025-02-05 (PSV 2–0 Feyenoord). The official PSV page lists that cup fixture among previous meetings. Match identity must therefore include competition and date; a team-pair-only join would be unsafe.

The OpenFootball file's current branch is not an immutable event-time snapshot. The final-score sources inspected also do not establish when the result first became available or whether later corrections occurred. Do not use this sample to reconstruct pre-match information or historical odds.

## Next validation steps

1. Retrieve the actual WFD Zenodo CSV release, verify SHA-256, inspect the row's upstream_source, upstream_source_url and upstream_licence values, and pin the release DOI/version.
2. Retrieve the exact OpenLigaDB match row through its documented API, preserve the response and retrieval timestamp, and verify that the row is independently community-entered.
3. Identify a third score source with independently documented collection and correction lineage (preferably the competition authority or the away club's official match centre).
4. Expand to a stratified sample across multiple rounds and teams, including postponements, rescheduled fixtures, extra-time/penalty cases where applicable, and name variants.
5. Only after owner-lineage and rights checks, compute match-level agreement and discrepancy rates. Keep unqualified records out of verified history and backtests.

## Status

- Sample events examined: 1.
- Matching candidate score rows observed: 1 OpenFootball row; official PSV result page agrees.
- Independent score lineages established: 2.
- Third independent score confirmation: not established.
- OpenLigaDB row retrieved: no.
- Three-owner verified events: 0.
- Production sources approved: 0.
- Sports facts ingested: 0.
- Production writes: none.
