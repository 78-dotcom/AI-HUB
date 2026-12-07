> **Historical snapshot — superseded by the live audit.** Counts, table names and coverage status in this document describe an earlier import stage and must not be used as current production figures or active source policy. The current production inventory and exact 1+1 evidence contract are documented in `docs/mfq-research-data-qc-2026-12-07.md`. The active rule is exactly one primary source plus one independent control source per fact across all eight directions.

# Match-Factor — historical coverage gap audit (2026-12-07)

## Database reality check

The live Supabase query now finds **5,466 historical_match_result observations**: 620 football and 4,846 volleyball. Volleyball rows are all NCAA Division I women's indoor matches from the 2019 season. No historical match-result observations are yet stored for NHL, NBA, KHL, tennis, American football (NFL/NCAA) or MLB.

The existing 620 football rows remain:
- Football Charts CSL 2025: 240.
- OpenFootball EPL 2025-26: 380.

## New leads reviewed

### Tennis — Valuebetennis (qualified archive candidate; not yet imported)
- Source page: https://www.valuebetennis.com/en/donnees.htm
- Published coverage: ATP/WTA singles from 2021-01-01; six annual CSV files (2021–2026).
- Latest page snapshot checked: 481,953 settled matches, generated 2026-12-05; individual season files report 63,728 (2021), 83,381 (2022), 89,826 (2023), 79,910 (2024), 80,412 (2025), 84,696 (2026). Totals may differ slightly across page regeneration dates.
- Published licence: CC BY 4.0, commercial reuse permitted with attribution.
- Fields: stable match ID, UTC date/time, tournament/category, tour, surface, round, player IDs, opening and last pre-match Pinnacle odds, winner, final score, duration.
- Limits: singles only; no matches before 2021; no doubles; no aces/break-point/shot-level match statistics; one provider-recorded odds source. The broader methodology names tennis-data.co.uk, Jeff Sackmann, ATP/WTA rankings and Pinnacle as source categories. Preserve Valuebetennis as one source family; do not claim independent confirmation.
- Next: download exact season files, record byte size and SHA-256, validate row counts/unique match IDs/score-winner consistency/date-time semantics, then import as `single_source` with CC BY attribution. Results and odds should be separable fields; review the odds-field provenance before using as a redistributed commercial odds product.
- Status: source already exists in `mfq.research_sources` as enabled candidate; **zero tennis rows imported**.

### KHL — historical GitHub CSV lead (rights hold; not imported)
- Repository: https://github.com/AllGreat/KHL_parser
- Files visible in repository: `khl_2008_09.csv`, `khl_2009_10.csv`, `khl_2010_11.csv`, `khl_2011_12.csv`, `khl_2012_13.csv`.
- Sampled `khl_2008_09.csv` content contains dates, team names and period/OT/shootout scores; `khl_2012_13.csv` also contains match rows.
- README says the files were created in 2023 by parsing match-result tables from a website. Repository has no visible licence file or reuse grant. Upstream website and original rights are not specified.
- Status: useful discovery lead, **not approved for copying, redistribution or database ingestion** until the original data owner/licence is established. This is not a source-independence issue; it is a rights/provenance issue.
- Existing SportsDataverse documentation describes KHL REST endpoints and warns that published data releases/hosted mirrors/redistribution need owner and sanctions/legal sign-off. KHL REST and its Webcaster share identifiers and must be treated as one upstream family.
- Next: pursue a rights-cleared results archive or obtain explicit permission; if using official KHL API, keep the access/use boundary and legal sign-off explicit.

### Volleyball — two archive leads reviewed; neither cleared for commercial Match-Factor ingestion

1. **BigTimeStats AVP/FIVB beach-volleyball database**
   - Repository: https://github.com/BigTimeStats/beach-volleyball
   - Describes broad match results and player/match statistics from AVP and FIVB tours; data last updated 2022-01-08.
   - Explicit licence: CC BY-NC-SA 4.0 — non-commercial only, attribution and share-alike. Not compatible with a product that may be monetized. Do not import into the commercial pipeline without separate permission.
2. **FIVB beach volleyball historical project**
   - Repository: https://github.com/tyler-widdison/Data-Analysis-of-Beach-Volleyball-Matches-per-Court-and-Hour
   - README describes scraped FIVB beach schedule/results from 753 tournament pages, 2001–2019, with rankings.
   - No repository licence file was found in the checked paths; data were scraped from FIVB pages. No commercial reuse grant established. Not approved for ingestion.
3. **Openvolley / ovdata**
   - Package licence is MIT, but its bundled volleyball scout files are contributed third-party examples (including courtesy of named contributors / odbojka.si). Package code licence does not automatically license the underlying match records for commercial reuse. It is a useful parser/tooling lead, not a broad historical archive.

- Status: **zero volleyball historical match-result rows imported**.
- Next: search for a rights-cleared indoor volleyball archive and obtain permission for any FIVB/CEV/league match data. Keep beach and indoor volleyball distinguishable under the single volleyball direction.



### Additional indoor-volleyball archive leads (rights review holds)

4. **ncaavolleyballr — NCAA men’s and women’s indoor volleyball, 2020–2025**
   - Repository: https://github.com/JeffreyRStevens/ncaavolleyballr
   - Package documents pre-scraped data for 2020–2024 and functions for 2020–2025 team/player season, team/player match and play-by-play records across NCAA Divisions I, II and III, for men and women.
   - Package code is MIT-licensed, but the data are extracted from NCAA Stats. The code licence does not grant NCAA data rights; NCAA commercial/gambling restrictions remain unresolved. Registered in `mfq.research_sources` as **disabled**; no import.
5. **Olympic indoor volleyball set scores, 1964–2024**
   - Source: https://www.volleyballscores.com/articles/indoor-volleyball-olympic-set-score-distribution
   - CSV is advertised as 1,062 men's and women's indoor Olympic matches across 16 Games, with set scores and round labels.
   - No explicit dataset licence or commercial reuse grant was identified on the checked page. Registered in `mfq.research_sources` as **disabled pending rights review**; no import.
6. **Volleyball API archive**
   - Provider advertises 299,631 indoor matches, international coverage from 2001 and national leagues from 2009, with some rally/player data.
   - The free tier only allows today/yesterday and 50 calls/day; archive access and commercial betting-product use require paid plans. Bulk rebuilding a database is prohibited on the free tier. Not usable under Match-Factor's zero-budget constraint.


7. **volleystat — German indoor 1st Division, men and women, 2013/14–2018/19 (priority import candidate)**
   - Repository: https://github.com/bozhinvi/volleystat
   - Package declares **CC0** and describes data collected from the official Volleyball Bundesliga archive and official match-report PDFs.
   - Available tables: match-level results, set-level scores and durations, match-player statistics, player-season records and team staff. Package documentation reports 3,392 team-perspective match rows (each match is represented twice, home and away), 12,660 set-perspective rows, 32,755 match-player statistic rows and 1,853 player-season rows.
   - Scope is men's and women's German first division indoor volleyball for six seasons, 2013/14 through 2018/19. This is the strongest newly found licensed detailed indoor archive for expanding beyond the 2019 NCAA women's sample.
   - Registered in `mfq.research_sources` as enabled for research/import preparation. The repository distributes datasets as R binary files; conversion and parsing are still pending. Before import, deduplicate home/away perspectives using season + league_gender + match_id, validate match/set/player row counts and score consistency, and pin exact file hashes. No rows from this source have yet been imported.

These leads confirm that indoor volleyball has materially broader historical/statistical coverage than the first 2019 NCAA women's slice. The German volleystat archive is the next import priority; it is CC0 but conversion and validation are still pending.

## Eight-direction historical coverage status

| Direction | Historical match-result rows in Supabase | Current state |
|---|---:|---|
| NHL | 0 | HSP archive candidate; rights/attribution scope needs pinning |
| NBA | 0 | NBA-origin stats restricted for commercial/gambling use absent consent; search rights-cleared source |
| KHL | 0 | GitHub CSV lead found, rights unresolved; official API redistribution gate |
| Major football | 620 | Two bounded imports; continue deeper coverage |
| Tennis | 0 | Valuebetennis CC BY 4.0 archive identified; download/validation/import pending |
| American football (NFL + NCAA) | 0 | nflverse release candidate; NCAA/CFBD rights review still needed |
| Volleyball | 4,831 | Indoor NCAA Division I women 2019 imported; expand seasons, men and professional leagues; beach remains supplementary |
| MLB | 0 | Retrosheet historical archive candidate; pin exact release and import |

## Sports Data helper connection

- Render service `match-factor-sports-data` (`srv-dc9hg1ui0phs73ao083g`) is configured on the free plan and the latest recorded deploy is `live`; app logs show the MCP HTTP server listening on port 10000.
- Private ChatGPT plugin `match-factor-sportsleader` exists at https://chatgpt.com/plugins/plugins_6b15d35e13048191961fa11e087d80c6.
- ChatGPT plugin management currently reports this plugin as **not installed**. Therefore its 43 tools are not yet available to this conversation; a user-side open/connect action is required. Do not describe the helper as connected until the plugin status changes and its tools are exposed.
- No new Render deploy, environment-variable change, paid API call, PR merge or production configuration change was made during this audit.

## Next execution order

1. Connect the private Sports Data plugin in ChatGPT, then use its discovery/status/export tools for every direction it supports. It currently documents six historical export sports (MLB, NBA, NFL, NHL, NCAA football, men's college basketball); it does not document KHL or volleyball. Its ESPN-derived data remains one upstream family and is subject to ESPN rights.
2. Download and validate Valuebetennis annual CSV files; import tennis results first, with odds separated and attributed.
3. Pursue a rights-cleared KHL archive; do not ingest the unlicensed CSV lead.
4. Expand indoor volleyball history beyond NCAA women 2019; beach volleyball is optional and separately tagged. Do not bulk ingest FIVB/CEV restricted feeds.
5. Continue Retrosheet, nflverse and permitted football imports, without leaving any of the eight directions untracked.
