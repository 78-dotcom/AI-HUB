# Match-Factor — schedule capture and Sportsleader integration status (2026-12-07)

## Database changes completed

### Evidence model
- Added `single_source` to the allowed confidence values in `mfq.research_observations`.
- Dependency-tolerant source policy is in effect: one suitable source can be recorded; source-family/upstream dependencies are preserved rather than mislabelled as independent.
- Existing RLS and access policies were not changed.

### Daily schedule snapshot — 2026-12-07
Inserted 48 event-card observations into `mfq.research_observations`, all with `confidence='single_source'`, source URL, capture time, competition and canonical event key:
- NHL: 4
- NBA: 4
- Major football: 5
- Tennis: 19 (Monastir 3 and Nonthaburi 3; listed local times retained without timezone conversion)
- American football: 1 NFL fixture
- Volleyball: 15

Three additional schedule-coverage observations:
- KHL: official KHL notice says the Channel One Cup break runs 7–14 December; league resumes 15 December.
- NCAA FBS: the NCAA scoreboard showed no FBS game listed for 7 December.
- MLB: MLBDB weekly calendar showed no MLB games scheduled in the week beginning 7 December; this is a third-party calendar observation, not an official MLB statement.

These are calendar observations, not betting picks, settled results or a claim that every fixture was independently confirmed. Unknown time zones are not converted to UTC.

### Source-stack reviews
Added one source-stack metadata observation for each of the eight fixed directions:
1. NHL — Hockey Summary Project historical archive, 1917-18 to 2008-09; required attribution.
2. NBA — BoxScore Lab candidate; upstream provenance and rights still require review; NBA.com-origin statistics remain restricted for gambling/commercial modelling absent express consent.
3. KHL — IceStat as a dependent KHL.ru-derived context source; same KHL source family.
4. Major football — WFD historical results candidate, CC BY 4.0, local file validation pending.
5. Tennis — Valuebetennis ATP/WTA singles dataset candidate, CC BY 4.0; field-level upstream rights remain under review.
6. American football — nflverse exact release assets as the historical NFL candidate; keep NCAA records separately labelled within the same direction.
7. Volleyball — Live Score Today fixture aggregator for daily schedule; timezone and historical coverage limitations recorded.
8. MLB — Retrosheet historical archive with required attribution; file validation pending.

## Sportsleader MCP — existing Render service

The deployed service was inspected without changing or redeploying it:
- Render service: `match-factor-sports-data`, free plan, Frankfurt.
- Endpoint: `https://match-factor-sports-data.onrender.com/mcp`.
- Repository: `https://github.com/WalrusQuant/sports-leader-mcp`.
- Current README documents **43 tools**, 4 resources, 7 resource templates, 5 prompts and 30 verified leagues across 11 sports. The earlier count of 54 was incorrect and has been corrected.
- Historical exports cover MLB, NBA, NFL, NHL, NCAA football and men's college basketball from 2021 onward. The live catalogue also includes soccer and tennis.
- It does not cover KHL or volleyball. Historical exports do not include soccer or tennis.
- The server's live and historical data are chiefly ESPN-derived. The wrapper/repository MIT licence is a code licence, not a licence for upstream ESPN data.
- The sportsleader-data README expressly states that no additional data licence is granted and underlying source terms remain applicable.
- Disney Terms of Use §2 restrict automated extraction, dataset/database compilation, AI tool/model development/testing/validation and commercial/business use absent express permission. Because Match-Factor is a betting-model/commercial project, ESPN-origin data is blocked for ingestion/use until the relevant written permission is obtained.
- A private ChatGPT plugin package named `Match-Factor Sports Data` (version 0.1.0) exists as a technical artifact. Connection state is not confirmed. No MCP calls were made; do not connect/use it for Match-Factor collection pending rights clearance.
- Render request logs for `/mcp` returned no calls during this inspection. No data is claimed to have been fetched from the hosted MCP.
- Initial Render build logs reported 10 npm audit vulnerabilities (4 moderate, 4 high, 2 critical). No dependency remediation, configuration change, deploy or restart was performed.

## New pinned NFL release

- Source: nflverse/nflverse-data, release tag `schedules`.
- Asset: `games.csv`, 2,193,433 bytes.
- SHA-256: `509fa922cbc879922b7e443c31eba50ff66b07c640d2010ca96d12190d60e262`.
- Asset updated: 2026-12-06T21:26:50Z.
- Release URL: `https://github.com/nflverse/nflverse-data/releases/tag/schedules`.
- nflverse states that most datasets (excluding FTN) are CC BY 4.0 for commercial and noncommercial use with attribution; FTN data is CC BY-SA 4.0 and excluded unless share-alike obligations are accepted.
- Release metadata is pinned in `mfq.research_observations`. File has not been downloaded or ingested yet. NCAA FBS is not included in this schedule asset.

## Current database counts (after the 2026-12-07 schedule capture)

| Direction | Source records | Enabled source records | Total observations | Schedule events | Schedule coverage statuses | Source-stack reviews |
|---|---:|---:|---:|---:|---:|---:|
| NHL | 34 | 31 | 240 | 4 | 0 | 1 |
| NBA | 33 | 27 | 90 | 4 | 0 | 1 |
| KHL | 17 | 14 | 37 | 0 | 1 | 1 |
| Major football | 40 | 34 | 763 | 5 | 0 | 1 |
| Tennis | 34 | 30 | 33 | 19 | 0 | 1 |
| American football | 14 | 12 | 80 | 1 | 1 | 1 |
| Volleyball | 9 | 6 | 20 | 15 | 0 | 1 |
| MLB | 10 | 9 | 35 | 0 | 1 | 1 |

Observation totals include earlier research records, not just this schedule capture. Source-record counts may include multi-sport entries, so they are not mutually exclusive.

## Not yet completed

- No bulk historical match dataset was downloaded or ingested in this pass.
- WFD, Retrosheet, nflverse, HSP and Valuebetennis remain registered historical dataset candidates pending file retrieval, hash/schema checks, field mapping and intended-use review.
- NBA, NHL, KHL and FIVB source-specific terms still apply. The user's approval of dependent sources does not waive provider terms.
- No Render deployment, paid API, account/key creation, source promotion to production, or PR merge occurred.

## Next implementation sequence

1. Download and validate the pinned nflverse schedule CSV through a permitted file-transfer path; recompute SHA-256 and inspect schema, duplicates, date range and missing values.
2. Pin WFD, Retrosheet, HSP and Valuebetennis exact versions/hashes; validate each before ingestion.
3. Build a dry-run importer mapping event IDs, dates, scores, team/player identifiers, source IDs, hashes, timestamps and dependency metadata to the existing MFQ history tables.
4. Keep ESPN/Sportsleader data blocked from model collection unless express rights are obtained.
5. Keep all eight directions in the coverage matrix. Do not silently substitute CBB for volleyball or KHL.
