# Football sample-level provenance audit — 2026-12-06

## Scope and decision

Research-only sample check for the 2024/25 Dutch Eredivisie. It tests the OpenFootball upstream used by WFD against separately maintained official home/away club match centres and additional public result indexes.

**One of the two tested events is displayed by three separately operated publishers (OpenFootball, PSV, FC Twente), but the collection/correction lineage of OpenFootball and the club match-centre feeds has not been proven independent. Therefore neither event is accepted as meeting the strict three-independent-source rule. OpenLigaDB's row was not retrieved. No data was written to Supabase.**

## Sample event

| Field | Candidate value |
|---|---|
| Competition | Netherlands Eredivisie |
| Season | 2024/25 |
| Date | 2024-12-22 |
| Home | PSV |
| Away | Feyenoord |
| Full-time score | 3–0 |
| Half-time score | 2–0 |
| Match identity | PSV–Feyenoord league match; distinguish from the separate 2025-02-05 KNVB Cup fixture |

## Evidence inspected

### Event A — PSV 3–0 Feyenoord, 2024-12-22

1. **OpenFootball source file** — repository openfootball/football.json, file 2024-25/nl.1.json, retrieved from branch master. It contains PSV vs Feyenoord, 2024-12-22, HT 2–0, FT 3–0. Retrieved Git blob SHA: 668124659dac4fe9ab3a956a7b72b8b91b7c7bbb. The branch name is mutable; future ingestion must pin a commit SHA and file checksum.
   - https://github.com/openfootball/football.json/blob/master/2024-25/nl.1.json
2. **PSV official match centre** — club-hosted match page reports PSV 3–0 Feyenoord; timeline records PSV goals at 19', 27' and 63'.
   - https://www.psv.nl/match-center/wedstrijd/psv-feyenoord-22-12-2024?toplevel=timeline
3. **KNVB competition programme** — official schedule identifies PSV–Feyenoord as a league fixture on 22 December 2024. This confirms fixture identity/date, not final score.
   - https://www.knvb.nl/downloads/bestand/28902/najaarsprogrammaeredivisiepublicatie#page=6
4. **Sportaurus** — season results index reports PSV Eindhoven 3–0 Feyenoord Rotterdam on 22 December; upstream collection lineage is unresolved.
   - https://sportaurus.com/league/eredivisie/2024-2025
5. **TopscorerVoetbal** — season results page; upstream collection lineage relative to other indexes is unresolved.
   - https://www.topscorervoetbal.nl/eredivisie/standen-en-wedstrijden-2024/2025

### Event B — PSV 6–1 FC Twente, 2024-12-06

1. **OpenFootball source file** — the same pinned-by-blob OpenFootball file contains Matchday 15, 2024-12-06, PSV vs FC Twente '65, HT 3–1, FT 6–1. Git blob SHA: 668124659dac4fe9ab3a956a7b72b8b91b7c7bbb.
   - https://github.com/openfootball/football.json/blob/master/2024-25/nl.1.json
2. **PSV official match centre** — club page reports PSV 6–1 FC Twente and provides the match timeline and statistics.
   - https://www.psv.nl/match-center/wedstrijd/psv-fc-twente-06-12-2024?toplevel=timeline
3. **FC Twente official site** — the away club's own results index records PSV 6–1 FC Twente on 6 December 2024. Its historical club article also identifies this as the previous season's away defeat at PSV.
   - https://fctwente.nl/teams/eerste-selectie/uitslagen
   - https://fctwente.nl/nieuws/terug-in-de-tijd-psv-fctwente

## Source-lineage assessment

- WFD's published release states that its included Dutch Eredivisie rows come from OpenFootball's football.json. Therefore **WFD and the OpenFootball file are one upstream lineage**, not two confirmations.
- The inspected OpenFootball file confirms the event row and score. Its README says JSON files are generated from upstream Football.TXT sources and updated through community contributions, but does not document the original evidence/collection lineage for each score (https://github.com/openfootball/football.json/blob/master/README.md). This pass did not download and inspect the WFD CSV row itself.
- PSV's official match centre is a separate first-party club source for the result.
- KNVB independently confirms the scheduled fixture identity/date, but the inspected document does not confirm the final score.
- Sportaurus and TopscorerVoetbal both display the result, but their underlying collection lineages were not proven independent. They are leads, not counted as separate independent owners.
- OpenLigaDB states that records are community-entered and not imported from third-party databases, and that data is licensed under ODbL 1.0 (commercial use allowed with attribution; share-alike applies to a publicly redistributed modified database). It also states that there is no editorial review or public immutable change history. The documented API supports discovery of leagues by season and match retrieval, but the live JSON endpoint could not be retrieved through the current research interface in this pass. Its actual 2024 Eredivisie league shortcut and match row are therefore still unverified; OpenLigaDB is **not counted as a confirmation**. Do not assume it covers the Dutch Eredivisie merely because it exposes a generic league API: coverage is selective and community-maintained.

## Provisional comparison

| Event | OpenFootball | Home club | Away club / authority | Independent score lineages |
|---|---|---|---|---:|
| PSV–Feyenoord, 2024-12-22 | 3–0 (HT 2–0) | PSV: 3–0 | KNVB schedule confirms fixture only; secondary indexes show 3–0 but lineage unresolved | 2 |
| PSV–FC Twente, 2024-12-06 | 6–1 (HT 3–1) | PSV: 6–1 | FC Twente: 6–1 | 3 |

Event B is displayed by three separately operated publishers for the same date, home/away order and final score: OpenFootball, PSV and FC Twente. However, the OpenFootball README says the JSON is generated from Football.TXT sources and invites community updates; it does not document the original evidence/collection lineage for each score. The two club match centres may also consume a shared match-data provider. Separate domains and publishers do not prove independent observation. Event A has the same limitation; KNVB confirms the scheduled fixture but not the final score, and the other result indexes have unresolved upstream lineage.

This is not a production approval and neither event is currently counted as three-source verified. The WFD CSV row itself has not yet been downloaded and checked for its row-level upstream_source, upstream_source_url and upstream_licence fields; OpenLigaDB has not been fetched; and this tiny, PSV-centred sample is not a representative QC audit.

## Data-quality distinction

The same teams also played a KNVB Cup match on 2025-02-05 (PSV 2–0 Feyenoord). The official PSV page lists that cup fixture among previous meetings. Match identity must therefore include competition and date; a team-pair-only join would be unsafe.

The OpenFootball file's current branch is not an immutable event-time snapshot. The final-score sources inspected also do not establish when the result first became available or whether later corrections occurred. Do not use this sample to reconstruct pre-match information or historical odds.

## Next validation steps

1. Retrieve the actual WFD Zenodo CSV release, verify SHA-256, inspect the row's upstream_source, upstream_source_url and upstream_licence values, and pin the release DOI/version. Resolve the current WFD site terms requiring prior contact for bulk/commercial reuse against the Zenodo catalogue's CC BY 4.0 label before production use.
2. Query OpenLigaDB's 2024 league catalogue, confirm whether the Netherlands Eredivisie is actually present, then retrieve the exact match row only if covered. Preserve the raw response and retrieval timestamp; verify the community-entry lineage. If the Eredivisie is absent, move the OpenLigaDB sample to a competition it does cover (for example Bundesliga) rather than forcing a Dutch comparison.
3. Establish collection lineage for OpenFootball and both club match centres; identify whether they rely on a common live-score/statistics provider. Add a competition-authority or independently collected score source with documented correction lineage.
4. Expand to a stratified sample across multiple rounds and teams, including postponements, rescheduled fixtures, extra-time/penalty cases where applicable, and name variants.
5. Only after owner-lineage and rights checks, compute match-level agreement and discrepancy rates. Keep unqualified records out of verified history and backtests.

## Status

- Sample events examined: 2.
- OpenFootball rows inspected: 2.
- Events displayed by three separately operated publishers: 1 (PSV–FC Twente, 2024-12-06).
- Independently documented score-collection lineages: not yet established for either event.
- Events meeting strict three-independent-source verification: 0.
- OpenLigaDB row retrieved: no; actual Eredivisie coverage/shortcut not yet verified.
- WFD bulk/commercial rights: pending clarification because the first-party WFD licensing page requires prior contact for bulk extraction/commercial use despite the Zenodo catalogue's CC BY 4.0 label.
- Production-qualified events: 0; representative QC sample and rights gates remain incomplete.
- Production sources approved: 0.
- Sports facts ingested: 0.
- Production writes: none.
