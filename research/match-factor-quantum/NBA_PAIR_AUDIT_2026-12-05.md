# NBA independent-owner and rights audit — 2026-12-05

## Decision

**No NBA source pair is admitted to verified research, backtests, or predictions in this pass.** NBA.com terms sharply restrict use of NBA statistics for gambling, commercial products, and comprehensive regularly updated statistical databases. Sportradar is the NBA's official data provider and collects on-venue statistics under the league relationship. SportsDataIO offers commercial licences that can cover storage, model inputs and betting analytics, but public materials do not disclose the upstream origin of its NBA facts. Goalserve aggregates data from several channels, including third-party exchanges. No second independent NBA event/statistics owner has been proven with full rights.

No API keys, free trials, subscriptions, sales enquiries, or imports were initiated. No Supabase migration or source-rights decision was made.

## Required gate

For every factual input, Match-Factor requires two genuinely independent upstream owner groups. Multiple brands, official league pages and official licensees of the same underlying NBA data do not count as separate owners. Rights are evaluated separately for collection, storage, model training, prediction generation, public derived outputs and commercial use.

## Provider findings

### NBA.com / NBA official statistics

NBA.com Terms of Use identify NBA Media Ventures, NBA TV and NBA Properties as NBA Entities. NBA Statistics may be used only for legitimate news reporting or private non-commercial purposes; the terms expressly prohibit gambling-related use, fantasy/commercial products, and comprehensive regularly updated statistical databases absent express prior consent. General Basketball Content is also restricted from reproduction and commercial reuse without written permission.

- Terms (last updated 2026-07-13): https://www.nba.com/termsofuse
- Owner group: NBA Entities / NBA league and team rights holders.
- Decision: **not eligible on public terms** for Match-Factor betting analytics, model training or commercial publication. The official NBA stats site and API are one owner group.

### Sportradar NBA API

Sportradar identifies itself as the official NBA statistics data provider. Its NBA API documentation says data collection is supported by the NBA as official source and carried out by on-venue statisticians, monitored by Sportradar's in-house data-entry team. Its API offers schedules, real-time scores, player/team stats, injuries, advanced metrics and play-by-play.

The Official Media Data Addendum states that the applicable league remains the sole owner of Official Data and Advanced Statistics; customer rights depend on the specific customer agreement and licensed feed. The public addendum does not by itself establish the exact Match-Factor rights to persist snapshots, train models, generate betting predictions and publish commercial derived outputs.

- NBA API overview: https://developer.sportradar.com/basketball/reference/nba-overview
- NBA API basics / collection: https://developer.sportradar.com/basketball/docs/nba-ig-api-basics
- Official Media Data Addendum: https://developer.sportradar.com/sportradar-updates/page/official-media-data-addendum
- Owner group: Sportradar as official licensee / NBA as underlying data rights holder.
- Decision: **not independent from NBA.com for NBA event facts**. A custom order form would need to expressly authorize each Match-Factor scope; no standard right inferred.

### SportsDataIO

SportsDataIO's public Data Rights FAQ says commercial licences can allow API storage/caching, statistical and machine-learning models, projections, analytics, betting-related products and derived outputs, with post-termination retention governed by the individual agreement. This is a strong candidate on use rights, provided a commercial agreement expressly covers the exact feeds and uses.

However, public materials do not establish NBA field-level upstream provenance or whether the relevant facts are collected independently, licensed from the NBA/Sportradar, or sourced from another vendor. The separate operator name alone is not proof of an independent upstream owner.

- Rights FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- Pricing / licensing: https://sportsdata.io/pricing
- Owner group: SportsDataIO; NBA feed-level source chain unverified.
- Decision: **rights-capable candidate; not proven independent**. Request field-by-field upstream provenance and an NBA-specific commercial order form.

### Goalserve

Goalserve advertises NBA scores, stats, historical data and odds. Its FAQ says feeds are aggregated through stadium/TV reporting, statistics collection and data exchange with other providers. No NBA field-level source map is published in the reviewed material. Therefore Goalserve cannot be treated as an independent NBA owner without a source map identifying which facts are directly collected and which are exchanged from third parties.

- Provider / collection methodology: https://www.goalserve.com/en/
- Decision: **candidate only; provenance and exact API rights unresolved**.

### Other public NBA statistics aggregators

NBA Stat's public FAQ states that its data is for personal non-commercial entertainment and that commercial use requires a prior written agreement and any third-party rights. Its API IDs are internal identifiers; it does not publish an upstream source map sufficient to establish independence. Public basketball reference sites and community APIs likewise do not become independent owners merely by reformatting NBA data.

- NBA Stat FAQ: https://nbastat.io/faq
- Decision: **not admitted**.

### Genius Sports

Genius Sports' public materials identify official NCAA and NFL partnerships and a broad range of other sports rights, but the reviewed public sources do not establish that it is an independent NBA game-statistics provider. NCAA basketball data does not corroborate NBA events. Do not count Genius as an NBA source absent a specific NBA feed and source-rights statement.

- Official sports data API: https://www.geniussports.com/engage/official-sports-data-api/
- Developer Centre: https://developer.geniussports.com/
- Decision: **not counted for NBA**.

## Pair assessment

| Candidate pair | Independent upstream evidence | Rights for Match-Factor | Result |
|---|---|---|---|
| NBA.com + Sportradar | Same NBA official data rights ecosystem | NBA.com prohibits gambling/commercial use absent consent; Sportradar order-form scope required | Reject |
| Sportradar + SportsDataIO | SportsDataIO NBA field-level source chain unknown; Sportradar official NBA source | SportsDataIO can license model/betting use; Sportradar agreement-specific | Not proven |
| SportsDataIO + Goalserve | Goalserve mixes collection and third-party data exchange; SportsDataIO provenance unknown | SportsDataIO commercial terms possible; Goalserve API scopes unresolved | Not proven |
| NBA.com + Goalserve | Goalserve may relay official NBA data; no field-level source map | NBA.com restrictions apply to NBA content; Goalserve rights unclear | Reject |
| NBA.com + NBA Stat | NBA Stat source chain not independently documented | NBA Stat public terms non-commercial | Reject |

## Coverage and data-quality requirements

Before any future admission, require NBA-specific proof of:
- regular season, preseason, play-in and playoffs coverage;
- stable canonical game/team/player identifiers;
- play-by-play and event corrections with point-in-time versions;
- box scores, player minutes, starts, substitutions, injuries and lineup status;
- shot location/type, rebounds, assists, turnovers, fouls and possession metrics where licensed;
- player availability timestamps and injury-report update history;
- historical coverage by season and missingness by field;
- capture timestamps, source-specific IDs, raw payload hashes and revision history.

Do not infer missing values as zero. Distinguish DNP, inactive, suspended, injury, rest and unknown. Historical player/team form and opponent strength must be computed as of each game date, without future information.

## Required next evidence

1. Request SportsDataIO's NBA field-by-field upstream provenance, including which facts are independently collected and which originate from NBA/Sportradar or other providers.
2. Request an NBA-specific commercial order form expressly covering collection, storage/retention, model training, betting prediction generation, public derived outputs and commercial use.
3. If SportsDataIO confirms NBA/Sportradar as upstream for a field, count that field as the NBA owner group only.
4. Ask Goalserve for an NBA field-level source map and API licence covering the six Match-Factor scopes; do not infer independent collection from general provider claims.
5. Do not use NBA.com data for betting analysis unless written permission expressly overrides the public restrictions.
6. Only after written evidence, reconcile exact NBA game/fact/value observations between two proven independent upstream owner groups. Do not seek a third source.
7. Keep all current NBA sources excluded from verified research, backtests and predictions pending authorized human rights review.

## Final status

**NBA: no approved pair. No data admitted. No imports run. No rights decision entered.** This is a research assessment of published materials, not legal advice or a formal rights approval.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
