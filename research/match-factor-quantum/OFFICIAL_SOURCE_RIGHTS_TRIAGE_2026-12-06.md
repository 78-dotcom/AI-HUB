# Official sports-source rights triage — 2026-12-06

## Why this check matters

Match-Factor is intended to produce betting analysis for a public channel with potential revenue. A page being public, free to view, or technically reachable does **not** mean its statistics may be systematically collected, stored, used to train a model, used for betting analysis, or republished commercially.

The current database rights gate correctly requires explicit Primary rights for collection, storage, model training, prediction generation, public output and commercial use. Control sources need collection and quality-validation rights. Do not weaken that gate to work around a provider's terms.

This is a source-screening record, not legal advice. A provider's current written permission or an applicable data license is required before ingestion.

## Findings by direction

### NBA

- Official stats archive: https://www.nba.com/stats
- Official terms: https://www.nba.com/termsofuse
- Official FAQ: https://www.nba.com/stats/help/faq
- The FAQ says NBA statistics are for viewing on NBA.com/Stats and are not available for download, including academic or personal use. It reports base stats and box scores back to 1946-47, advanced stats back to 1996-97 and lineup data back to 2008.
- The NBA terms restrict NBA statistics to legitimate news reporting or private non-commercial purposes; prohibit gambling use and commercial products; and require express prior consent for comprehensive, regularly updated statistical databases.
- **Decision:** NBA.com is retained as a manual reference/verification candidate only. Do not scrape, bulk-download, store or use its stats for betting/model/commercial output without written permission. A Kaggle or GitHub mirror does not override the underlying NBA rights.

### NHL

- Official stats: https://www.nhl.com/stats
- Official terms: https://www.nhl.com/info/terms-of-service
- NHL service materials are described as private, non-commercial use; commercial use of embedded NHL content requires express written approval.
- **Decision:** official NHL pages are useful for manual reference, but not approved for automated collection or commercial model use. Obtain written permission or identify a separately licensed open dataset.

### KHL

- Official site: https://www.khl.ru/
- Official terms document: https://www.khl.ru/upload/terms-of-use.pdf
- The terms require prior written consent for reproduction, distribution or publication of site materials. A third-party wrapper exposing KHL REST endpoints is a technical lead, not a license and not an independent upstream owner.
- **Decision:** no KHL scraping or ingestion without written permission. Continue looking for separately licensed data and an independent Control source.

### Major football

- Official Premier League statistics: https://www.premierleague.com/stats
- Official terms: https://www.premierleague.com/en/terms-and-conditions
- The terms allow reasonable private/personal use but prohibit other uses, including commercial use and creating a database from site material, without prior written approval. The statistics pages also identify Opta/Stats Perform as a data collection partner; other Opta-powered mirrors should not automatically be treated as independent owners.
- **Decision:** no bulk collection or commercial use from PremierLeague.com without written approval. Repeat this rights check separately for UEFA, LaLiga, Bundesliga, Serie A and Ligue 1 before considering any official source.

### Tennis

- ATP results archive: https://www.atptour.com/en/scores/results-archive
- ATP terms: https://www.atptour.com/en/terms-and-conditions-app
- WTA terms: https://www.wtatennis.com/terms-and-conditions
- ATP terms restrict use to individual non-commercial purposes and prohibit systematic retrieval of scores, statistics or rankings for a database, as well as commercial, gambling or wagering use, absent prior written permission.
- WTA terms prohibit automated or mass collection without separate written permission and restrict copying, reproduction, distribution and derivative use.
- **Decision:** ATP/WTA official sites are not approved ingestion sources for Match-Factor without written permission. ITF rights remain unreviewed; do not assume they are more permissive.

### American football

- NFL official statistics/game books: https://www.nfl.com/stats
- NFL terms: https://www.nfl.com/legal/terms/
- NFL terms restrict use to individual non-commercial/informational purposes, prohibit systematic retrieval for a database without prior written consent, and prohibit using the service to gamble or wager on NFL games.
- NCAA/CFBStats candidates require a separate terms and licensing review; the NCAA archive being publicly viewable is not sufficient.
- **Decision:** NFL.com game books are not approved for automated/commercial betting ingestion without written permission. Keep NFL and NCAA as competitions inside the single American-football direction.

### Volleyball

- NCAA statistics: https://www.ncaa.com/stats/volleyball
- Volleyball World: https://en.volleyballworld.com/
- Public NCAA and university archives surfaced as candidate sources, but their commercial collection, storage and model-training rights have not been established. Volleyball World terms and data rights also need a separate review.
- **Decision:** no ingestion until the relevant owner provides clear permission or an explicit open data license is verified.

### MLB

- Retrosheet: https://www.retrosheet.org/
- Data downloads: https://www.retrosheet.org/downloads/
- Data-use notice: https://www.retrosheet.org/notice.txt
- Retrosheet's notice explicitly permits any desired use, including selling or building a commercial product, subject to prominently displaying its attribution statement.
- The official homepage currently lists its latest release as 2025-11-27 and play-by-play coverage for AL/NL seasons 1910-2025; downloadable CSV daily logs and parsed play-by-play are available. The homepage shows no 2026 season release, so this is not a real-time 2026 feed. Retrosheet also disclaims accuracy guarantees and liability; an independent Control is still mandatory.
- Required attribution:
  > The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at "www.retrosheet.org".
- **Decision:** Retrosheet is the strongest current rights-compatible MLB historical Primary candidate. Preserve the required notice. It is not automatically a valid Control source: a separate, genuinely independent source with suitable event-level rights is still required.

## Additional license-compatible leads

### OpenFootball — major football, historical fixtures/results

- Repository: https://github.com/openfootball/football.json
- License: https://github.com/openfootball/football.json/blob/master/LICENSE.md (CC0 1.0).
- The repository README says the latest-season JSON files are regenerated daily from upstream Football.TXT sources; the upstream source files themselves do not receive automatic daily updates. Coverage includes the Premier League, Bundesliga, LaLiga, Serie A, Ligue 1 and other competitions.
- Production registry state: enabled, tier `B_secondary`, with a distinct upstream owner from OpenLigaDB.
- The existing import contains 3,603 matches / 7,206 team rows across five top-tier leagues, seasons 2024/25, 2025/26 and partial 2026/27. The current 2026/27 data stops at 2026-09-20. It contains final/half-time scores only—no xG, shots, lineups, player statistics, injuries or odds.
- **Decision:** rights-compatible historical result source and useful cross-check for match identity/results. It is not a current full-featured prediction feed and does not provide an independent second source by itself. Keep promoted/relegated teams and incomplete last-20 coverage tier-aware.

### OpenLigaDB — major football, match-level results

- Data license: https://www.openligadb.de/en/license
- API terms: https://www.openligadb.de/en/terms-of-use
- The data is licensed under ODbL 1.0, which permits free commercial use with attribution and share-alike if a modified database is redistributed. The license is separate from API access terms.
- API access is currently free and does not require registration. Fair-use guidance asks clients to cache centrally, use `getlastchangedate`, and limit live polling to roughly one request every 30-60 seconds per league.
- Data is entered and maintained by registered users, has no editorial review and no guarantee of accuracy, completeness or timeliness. Coverage is selective, and there is no public change history or immutable historical snapshot. The API terms explicitly warn not to use the data where an incorrect entry could cause harm; that is directly relevant to betting decisions.
- Production state checked read-only: the OpenLigaDB source is registered and enabled at reliability tier `C_community`, but `mfq.openligadb_match_staging` currently contains **0 rows**.
- **Decision:** rights-compatible candidate for fixture discovery and non-decisive match-result cross-checks, not a standalone betting/prediction source. Require an independent Control and stronger evidence before any model use. Preserve ODbL attribution and assess share-alike obligations before redistributing a modified database.

### nflverse — NFL historical play-by-play and player data

- Data repository and license: https://github.com/nflverse/nflverse-data
- nflverse states that most datasets are licensed CC-BY 4.0; FTN-provided datasets are CC-BY-SA 4.0 and must be treated separately. Its licensing guidance says commercial use is permitted with attribution for CC-BY 4.0 data.
- The `nflverse-data` release repository does not expose a single root data-license file; `nflreadpy` documents the dataset-level licensing split. Its functions draw from different upstreams, including NFL Next Gen Stats, ESPN, FTN Data, DynastyProcess and FFverse. The CC license only covers rights the dataset publisher is authorized to grant. Dataset-by-dataset provenance and any underlying third-party restrictions still need review; do not treat all nflverse fields as one upstream owner or assume the repository license clears every underlying source.
- **Decision:** promising NFL historical Primary candidate for a controlled pilot after checking the exact release, attribution, source provenance and exclusions. Do not mix FTN data into a closed commercial model unless its share-alike obligations are satisfied. This does not cover NCAA football.

### BALLDONTLIE — multi-sport API candidate

- Terms: https://www.balldontlie.io/terms
- Its current terms expressly permit lawful commercial use, betting-industry use, redistribution and AI model training for Data obtained through its API. It also says the Data may be aggregated from third-party sources and that its permission does not clear third-party rights.
- The free tier requires an account and is rate-limited; several useful endpoints (game player stats, injuries, advanced stats) are paid. Coverage and accuracy are best-effort.
- **Decision:** not a no-registration/free solution for the full model. Keep as a possible Control candidate only after BDL identifies upstream provenance and confirms the third-party rights chain for the exact sports/fields. Do not assume it is independent from another provider just because the API vendor is different.

### TennisDataset.com — tennis, limited free sample

- Site: https://tennisdataset.com/
- The Production source registry records a free rolling 30-day sample of approximately 1,500 match rows, with CC BY 4.0 attribution and commercial reuse stated for that sample. The full multi-gigabyte historical baseline and automated daily deltas require paid access.
- The registry notes that the sample binary was not fetched in the current runtime. The actual file, attribution text, field coverage, update timestamp and row-level upstream provenance have therefore not been independently rechecked in this session.
- **Decision:** potential no-cost short-window tennis candidate only. Do not treat the reported CC BY 4.0 metadata as verified until the exact sample file and license are inspected. It is not a full-history source and does not provide an independent Control by itself.

### PlayerWON — NHL, conditional commercial analysis rights

- Data-use terms: https://www.playerwon.ca/data-use/
- The Production registry records that PlayerWON permits commercial analysis of datasets it created and requests attribution for public outputs, but expressly does not grant rights to underlying third-party materials. The public CSV bytes were not retrieved in the current runtime.
- Existing rows are disabled because their row-level evidence does not establish whether the fields are PlayerWON-created or derived from third-party material.
- **Decision:** do not ingest or re-enable until exact dataset provenance, rights scope and field-level source ownership are established.

### MoneyPuck — NHL data, but non-commercial restriction

- Data downloads: https://www.moneypuck.com/data.htm
- The site provides rich game-by-game skater, goalie and line data, including shot-level/xGoals data, but its notice says the data is free for non-commercial use and journalist ad-hoc use; other purposes require contacting the provider. Unapproved scraping is blocked.
- **Decision:** technically valuable but not cleared for Match-Factor's public/commercial betting use without explicit approval. Do not ingest it under the current no-paid/no-permission policy.

## Practical consequences

1. **Do not ingest official league statistics just because Tavily found them.** NBA, NHL, KHL, Premier League, ATP/WTA and NFL terms create material restrictions for the project's betting/commercial use.
2. **Do not treat a mirror as a rights workaround.** A Kaggle, GitHub, RapidAPI or package wrapper may redistribute data derived from the same restricted source. Its own listing license may not clear underlying rights.
3. **Retrosheet is the current MLB exception worth piloting.** Use it for historical MLB data only, retain attribution and keep the missing 2026/current feed explicit.
4. **No source is promoted by this document.** No rights review has been approved and no data has been ingested.
5. The next discovery cycle should prioritize sources with explicit commercial/gambling-compatible licenses, then identify a separate Control owner for each exact field path. If no qualifying pair exists, that field and dependent prediction remain blocked.
