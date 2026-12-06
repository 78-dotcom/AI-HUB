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
- The August 2026 release page reports play-by-play coverage for AL/NL seasons 1908-2025 and downloadable CSV daily logs for teams/players plus parsed play-by-play. The current download is historical through 2025; it is not a real-time 2026 feed.
- Required attribution:
  > The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at "www.retrosheet.org".
- **Decision:** Retrosheet is the strongest current rights-compatible MLB historical Primary candidate. Preserve the required notice. It is not automatically a valid Control source: a separate, genuinely independent source with suitable event-level rights is still required.

## Practical consequences

1. **Do not ingest official league statistics just because Tavily found them.** NBA, NHL, KHL, Premier League, ATP/WTA and NFL terms create material restrictions for the project's betting/commercial use.
2. **Do not treat a mirror as a rights workaround.** A Kaggle, GitHub, RapidAPI or package wrapper may redistribute data derived from the same restricted source. Its own listing license may not clear underlying rights.
3. **Retrosheet is the current MLB exception worth piloting.** Use it for historical MLB data only, retain attribution and keep the missing 2026/current feed explicit.
4. **No source is promoted by this document.** No rights review has been approved and no data has been ingested.
5. The next discovery cycle should prioritize sources with explicit commercial/gambling-compatible licenses, then identify a separate Control owner for each exact field path. If no qualifying pair exists, that field and dependent prediction remain blocked.
