# Match-Factor — immutable historical dataset pinning and validation notes (2026-12-06)

## Scope and safety boundary

This is a metadata-only qualification pass for the four bounded historical candidates in the eight-direction audit: major football (WFD), NFL (nflverse), MLB (Retrosheet), and tennis (ATP 2015 sample). It does not approve any source for production.

No dataset payloads were downloaded. No API calls were made to sports data endpoints. No accounts, keys, subscriptions, paid services, database writes, Render changes, deployments, or merges were performed. The work uses published repository/dataset metadata and official documentation only.

The fixed eight-direction scope remains unchanged:
1. NHL
2. NBA
3. KHL
4. Major football
5. Tennis
6. American football (NFL + NCAA Football)
7. Volleyball
8. MLB

## 1. Major football — WFD v1.0.0 can now be pinned at metadata level

Canonical dataset card:
- https://huggingface.co/datasets/mattcrawford/world-football-match-results
- Dataset build/version: v1.0.0, build date 2026-11-21.
- Repository upload commit: `4ad335e69bb3b8abe2e01a563486a5c399f9e1dd`.
- Canonical archive: `wfd-match-results-v1.0.0.zip`.
- Hugging Face LFS pointer advertises SHA-256: `cdaa881c3e5816bc729d7e0f2050644899f4092f007099f55aa418ec11eaddb8`.
- Advertised archive size: 1,394,931 bytes.
- Zenodo record DOI: `10.5281/zenodo.24420784`.
- Dataset licence claim: CC BY 4.0.
- Dataset card reports 114,654 completed results across 57 competitions, 1888-89 through 2025-26.

The LFS object hash and byte size are metadata advertised by the repository pointer, not a locally recomputed checksum: the archive was not downloaded. Treat them as a reproducible pin target, not as proof that the payload was independently verified.

Published schema fields include match, competition, country, season, round, date, home/away team names, full-time/half-time scores, penalty scores, notes, and per-row upstream source, URL and licence. Dataset documentation says only rows from CC0 upstream sources are included; football-data.co.uk, commercial API-Football, Wikipedia and undocumented sources are excluded.

**What this resolves:** unlike a floating `main` branch, WFD v1.0.0 has an identifiable release/build, upload commit, archive filename, advertised LFS SHA-256 and size. This is sufficient to define a future offline validation target without downloading it now.

**What remains unverified:** actual ZIP bytes, recomputed SHA-256, CSV delimiter/quoting, row count, exact schema, null patterns, duplicate keys, date validity, team/competition key stability, and the per-row upstream registry. The previously observed Hugging Face viewer parser error is not proof of corruption; it remains a reason to validate the raw CSV parser independently.

**Model boundary:** historical result features only. No lineups, injuries, suspensions, shots, xG, event timeline, live score, odds or line movement. WFD rows sourced from openfootball are not independent from openfootball; both belong to the same upstream family for those rows. No independent Control is qualified.

## 2. NFL — nflverse release family is technically richer, but pin per asset

Official project metadata:
- Data release repository: https://github.com/nflverse/nflverse-data
- Releases: https://github.com/nflverse/nflverse-data/releases
- Project README documents manual release downloads and nflreadr/nflreadpy loaders.
- The repository package metadata declares CC BY 4.0; the repository provides the corresponding licence text.

The release catalogue is not one homogeneous dataset. It contains distinct release families such as schedules, teams, player summaries, team summaries, weekly rosters, ESPN data and FTN charting. The README documents different update cadences, including post-game PBP/stat refreshes, daily rosters, and periodic snap-count/advanced-stat polling. The release page shows each family has its own release identifier and asset set.

**Required pinning rule:** do not cite the repository-wide licence as sufficient evidence for every attached data asset. Pin the exact release tag, asset filename, asset URL, asset hash/size, release notes, and any source-specific terms for every field family. Exclude FTN charting/participation assets from the default candidate set unless the exact CC BY-SA 4.0 share-alike obligations are explicitly accepted. Separate ESPN-derived, NFL Shield, PFR-derived, and nflverse-calculated fields by provenance; do not assume one licence or one upstream for all.

**NCAA Football remains separate:** CFBD/NCAA fields need their own upstream rights and field-level provenance qualification. NFL rights findings do not transfer to NCAA.

**Model boundary:** potentially useful historical NFL schedules, PBP, rosters and stats, depending on exact release and source. No independent Control pair has been qualified. No production promotion.

## 3. MLB — Retrosheet scope is now anchored to the official 2026 release pages

Official pages:
- https://www.retrosheet.org/
- https://www.retrosheet.org/downloads/csvdownloads.html
- https://www.retrosheet.org/game.htm

The official homepage reports a 2026-08-09 semi-annual release. It describes:
- Play-by-play/event files for AL/NL seasons 1908-2025, plus Federal League 1914-1915; some early accounts are deduced from newspapers and box scores.
- Box-score coverage including NL 1897-2024, AL 1901-2025 and Federal League 1914-1915, with additional earlier seasons/Negro Leagues as documented.
- Seven main CSV families: player master, game information, team statistics/lineups, batting, pitching, fielding, and parsed plays.
- CSV summaries for games with compiled information from 1897-2025.
- Official event-file notes state that most seasons before 1969 are missing some event files; pre-1910 event data are box-score format only.
- Official terms permit commercial products/resale/redistribution subject to a prominently displayed Retrosheet copyright/attribution notice.
- Retrosheet disclaims accuracy guarantees and says data may be corrected as additional information arrives.

**Validation requirements:** pin the exact semi-annual release date and archive; record each archive checksum after a future authorised download; maintain per-season and per-game coverage manifests; retain missing-game/discrepancy lists; distinguish full event files from deduced files and box-score-only records; record correction/revision dates. Never infer that a missing PBP record means a game was not played.

**Model boundary:** strong historical MLB research candidate, with explicit attribution condition. It is not a live injury, confirmed lineup, weather, odds or market-movement feed. Retrosheet itself is one source family; independent Control is still missing.

## 4. Tennis — ATP 2015 remains a narrow fixture, not a sport-wide source

The previously identified ATP 2015 sample is limited to one season and men's singles. Keep it as a parser/feature-test fixture only after pinning the canonical repository commit and verifying the exact CC BY 4.0 licence file. It does not cover current ATP/WTA, Challenger, ITF, live point-by-point, injury/availability, or odds. It does not supply an independent Control.

Do not substitute larger non-commercial tennis archives into a commercial betting pipeline merely because they are downloadable.

## 5. Impact on all-eight readiness

| Direction | Updated decision | What changed in this pass |
|---|---|---|
| NHL | BLOCKED | No rights or independent-Control change |
| NBA | BLOCKED | No rights or independent-Control change |
| KHL | BLOCKED pending written rights + independent Control | No rights or independence change |
| Major football | CONDITIONAL historical results only | WFD v1.0.0 now has an immutable metadata pin target; payload still not validated |
| Tennis | CONDITIONAL narrow ATP 2015 test fixture only | No broader coverage or Control discovered |
| American football | CONDITIONAL NFL historical candidate; NCAA BLOCKED | nflverse release families and per-asset pinning requirement clarified |
| Volleyball | BLOCKED | No rights or independent-Control change |
| MLB | CONDITIONAL historical candidate | Official 2026 release scope, coverage caveats and commercial attribution condition restated |

## 6. Next validation sequence

1. Obtain explicit approval before any data payload download or external sports-data request. This pass intentionally stops at metadata.
2. If approved, download only the pinned WFD v1.0.0 archive and independently recompute SHA-256 before parsing.
3. For nflverse, select exact non-FTN release assets individually; capture each release tag, source lineage, licence, hash and update timestamp.
4. For Retrosheet, choose a dated semi-annual archive, preserve its notice, hash it locally, and generate season/game coverage plus missing-event manifests.
5. For ATP 2015, pin the exact commit and licence; run schema/duplicate/identifier checks only on that limited sample.
6. For each of the four candidates, continue discovery of a genuinely independent Control for the same metric. A different mirror, wrapper, file format or endpoint from the same upstream does not qualify.
7. Update all eight directions in the readiness matrix after every audit.

**No candidate is promoted by this document.** Rights, technical validation, and independent Primary/Control remain separate gates.
