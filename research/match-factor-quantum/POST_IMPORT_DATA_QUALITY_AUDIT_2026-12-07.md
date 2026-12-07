> **Historical snapshot — superseded by the live audit.** Counts, table names and coverage status in this document describe an earlier import stage and must not be used as current production figures or active source policy. The current production inventory and exact 1+1 evidence contract are documented in `docs/mfq-research-data-qc-2026-12-07.md`. The active rule is exactly one primary source plus one independent control source per fact across all eight directions.

# Match-Factor — post-import database quality audit (2026-12-07)

## Scope and method

This audit is based on read-only SQL queries against the connected Supabase project after the historical imports recorded in PR #74. It changes no data, schema, RLS policy, grants, source assignment, or production deployment.

The fixed eight directions remain: NHL, NBA, KHL, major football, tennis, American football (NFL + NCAA Football), volleyball, and MLB.

## Verified historical corpus

The database contains **5,466 `historical_match_result` observations**:

| Direction / competition | Rows | Source status |
|---|---:|---|
| Chinese Super League 2025 | 240 | `single_source`, Football Charts, CC BY 4.0 |
| English Premier League 2025–26 | 380 | `single_source`, OpenFootball, CC0 1.0 |
| NCAA Division I Women indoor volleyball 2019 | 4,846 | `single_source`, CC0 source dataset |
| **Total** | **5,466** | |

The database also contains **332** separate `historical_team_season_stats` observations for NCAA Division I women's volleyball. They are aggregates, not additional match results.

No historical match-result observations are currently stored for NHL, NBA, KHL, tennis, NFL/NCAA Football, or MLB. Current fixtures, schedules, standings, injury reports, and form snapshots do not count as historical match-result archives.

## Post-insert validation

### Football

Read-only checks on the 620 imported match results found:

- 620 unique canonical event keys; no duplicate event keys.
- No missing source URLs.
- No missing home/away goal values.
- No negative goal values.
- No mismatch between the stored result label and the home/away score.
- No mismatch between the full-time score string and the numeric goal fields.

Timestamp semantics remain source-specific:

- The 240 Chinese Super League rows have a published UTC kickoff and populated `valid_for_utc`.
- The 380 English Premier League rows preserve the published local kickoff clock, but the source file does not establish a timezone. Their `valid_for_utc` remains NULL intentionally. Do not invent a UTC conversion or treat the local clock as UTC.

### NCAA women's volleyball

Read-only checks on all 4,846 match results found:

- 4,846 unique canonical event keys; no duplicate event keys.
- All rows retain source URLs and the pinned dataset commit/blob provenance.
- 4,831 rows have non-empty set-score arrays and no set-score validation flag.
- 14 rows have missing set-score arrays and are explicitly flagged `missing`.
- 1 row has set scores but is flagged `inconsistent_with_sets_won`.
- The 15 flagged rows retain their match outcome, but must be excluded from set-level training/features unless corrected from an authorised source. Do not silently discard the result or fill missing sets.

The 332 team-season aggregates remain a separate fact layer. They must not be mixed with match-level observations as if they were match records.

## Discovery and schedule baseline

- Tavily ledger: 62 candidates across all eight directions — NHL 11, NBA 6, KHL 12, football 5, tennis 5, American football 7, volleyball 10, MLB 6. These are discovery leads, not accepted facts.
- The 7 December schedule capture contains 48 event-card observations: NHL 4, NBA 4, football 5, tennis 19, American football 1, volleyball 15.
- KHL, NCAA FBS and MLB have separate schedule-coverage observations indicating no listed event on the date / competition break. These are schedule observations, not missing-result errors.
- The source catalogue contains 107 records; source enablement does not itself constitute rights approval or model eligibility.

## Sportsleader MCP status — important distinction

The Render service `match-factor-sports-data` is deployed and live on the Free plan at:

- `https://match-factor-sports-data.onrender.com/mcp`
- Repository: `https://github.com/WalrusQuant/sports-leader-mcp`
- Current documented tool count: 43 (not 54).

However, the private ChatGPT plugin `Match-Factor Sports Data` is **not installed/connected in the current ChatGPT session**. The plugin package exists as a technical artifact, but its tools are not available to this conversation. Render request logs for 2026-12-06 returned no requests.

More importantly, the helper's data is chiefly ESPN-derived. The Sportsleader data repository grants no replacement licence to underlying feeds, and the Disney/ESPN terms restrict automated extraction, database compilation, AI model development/testing/validation, and commercial use absent express permission. The MIT licence covers the connector software, not the underlying sports data.

**Disposition:** do not call the helper for Match-Factor data ingestion, model training, validation, or automated betting research until express upstream rights covering the intended use are obtained. Do not mistake a live Render endpoint for an authorised or connected data source.

## Next historical acquisition queue

### 1. Tennis — Valuebetennis

- Published dataset: 481,953 settled ATP/WTA singles matches from 2021-01-01 onward; six annual CSVs (2021–2026), generated 2026-12-05.
- Published licence: CC BY 4.0, including commercial reuse with attribution.
- Fields include stable match ID, UTC timestamp, tour/category, surface, round, player IDs, opening and last pre-match Pinnacle odds, winner, final score, and duration.
- Limitations: singles only; no pre-2021 matches; no full serve/return box-score history; odds are one provider-recorded Pinnacle feed and may differ by capture time.
- Source: https://www.valuebetennis.com/en/donnees.htm
- Next: retrieve exact annual files, pin byte sizes and SHA-256, validate schema, unique match IDs, winner/score consistency, timestamp semantics, and per-season coverage. Keep match results and odds as distinct feature groups with field-level provenance. Use only pre-match odds observations and enforce as-of cutoffs.

### 2. Indoor volleyball — volleystat

- Repository: https://github.com/bozhinvi/volleystat
- Declared licence: CC0.
- Scope: German men's and women's first division, seasons 2013/14–2018/19.
- Documented datasets: 3,392 team-perspective match rows (each match represented from both teams' perspectives), 12,660 set-perspective rows, 32,755 match-player statistic rows, 1,853 player-season player rows, and 1,214 staff rows.
- Source documentation identifies official Volleyball Bundesliga archives and match reports.
- Next: retrieve exact package/data files, pin commit and file hashes, deduplicate home/away perspectives using season + league_gender + match_id, validate set totals and match-player joins, then stage/import with explicit indoor, gender, competition and season identifiers. Keep beach volleyball separate.

### 3. NFL — pinned nflverse schedule release

- Release: https://github.com/nflverse/nflverse-data/releases/tag/schedules
- Asset: `games.csv`, 2,193,433 bytes.
- Pinned SHA-256: `509fa922cbc879922b7e443c31eba50ff66b07c640d2010ca96d12190d60e262`.
- Most nflverse data excluding FTN is stated to be CC BY 4.0 with attribution. FTN assets remain excluded unless share-alike obligations are accepted.
- The file is not yet downloaded or ingested. It is a schedule/results asset, not a complete NFL player-stat archive. NCAA FBS remains separate.

### 4. Other directions

- NHL: validate the Hockey Summary Project historical archive and its attribution/usage conditions before any import.
- MLB: pin exact Retrosheet files, notices, missing-game lists and checksums before import.
- KHL: do not ingest the discovered GitHub CSV archive until its upstream owner and reuse rights are established.
- NBA: do not use NBA.com-origin statistics for gambling/commercial modelling absent express consent; continue qualifying alternative data with field-level upstream and rights evidence.
- Major football: broaden the 620-row sample with validated, rights-cleared CC0/CC BY datasets, without displacing the missing seven-direction work.

## Training eligibility

- A historical result archive alone does not provide lineups, injuries, player logs, advanced metrics, or odds.
- League/competition identity, season, phase, gender/category, event ID, source owner, source version/hash, licence, retrieval timestamp and event-time semantics must be preserved.
- Keep missing timestamps NULL. Never backfill with assumed midnight or timezone.
- Preserve the last-20 completed-match requirement and opponent pregame context. Do not use future information.
- Train and calibrate separately by league/competition and market. Cross-league transfer may provide a prior, never substitute for missing target-league history.
- Keep the 15 volleyball set-score exceptions out of set-level modelling until corrected.

## Change boundary

This audit is documentation-only. No Production migration, schema change, RLS/grant change, data mutation, source promotion, provider account/key creation, paid API call, Render configuration change, deployment, or PR merge was performed.
