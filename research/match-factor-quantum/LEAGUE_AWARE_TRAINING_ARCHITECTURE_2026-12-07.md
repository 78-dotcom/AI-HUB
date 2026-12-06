# Match-Factor: league-aware historical data and model-training architecture
Date: 2026-12-07
Status: research design; no production model or deployment change

## Decision

Match-Factor uses transfer learning only as a controlled aid. Every competition/league must have its own historical data layer and its own evaluation/calibration. A model trained on another league may provide a prior or initialize shared parameters, but it must never be treated as a substitute for missing target-league observations.

The eight project directions remain fixed:
1. NHL
2. NBA
3. KHL
4. Major association football
5. Tennis
6. American football (NFL and NCAA Football are competition families inside this one direction)
7. Volleyball
8. MLB

## Data hierarchy

Use four levels of model/data scope:

- **Sport-wide representation:** reusable concepts within one sport only (e.g. hockey shot quality, football possession efficiency, tennis serve/return structure). It learns general relationships, not target-league probabilities.
- **League/competition model:** trained on that league's own historical matches and statistics. It captures league scoring environment, rules, competitive depth, schedules and team/player effects.
- **Season/regime adaptation:** adjusts for season-specific rule changes, format changes, expansion, roster churn, scoring environment and other structural breaks.
- **Market-specific probability calibration:** separate calibration for each league and market (moneyline, totals, handicaps, player props, etc.). No calibration is inherited blindly from another league.

Cross-sport transfer is limited to generic engineering methods, data-quality methods and carefully defined meta-learning. Raw sport features and probability parameters are not pooled across unrelated sports.

## Competition identity must be explicit

A row must carry a stable sport, competition/league, season, phase, gender/category where relevant, and event identifier. Examples:

- NHL: NHL regular season and playoffs; rule/era changes are versioned.
- NBA: NBA regular season and playoffs; do not silently mix other basketball leagues.
- KHL: KHL regular season and playoffs; do not substitute NHL observations.
- Major football: each country league and cup/UEFA competition remains separately identifiable.
- Tennis: ATP, WTA, Challenger, ITF, tour level, surface, singles/doubles, round and best-of format remain explicit.
- American football: NFL and NCAA Football remain distinct competition families under one project direction; NCAA subdivision/conference/season are explicit.
- Volleyball: indoor is the primary track; men/women, club/national team, league and competition are explicit. Beach volleyball is a separate supplementary track.
- MLB: regular season, postseason, rules/era and park context are explicit.

## Required historical layers per league

Track coverage separately; do not collapse these into one generic "history available" flag:

1. Match/event results and scores.
2. Team-level match statistics.
3. Player-level match statistics.
4. Event-level detail (play-by-play, point-by-point, rally/set/drive/shot data as appropriate).
5. Rosters, lineups, starting players and availability/injury information with point-in-time timestamps.
6. Team/player season aggregates and ratings.
7. Context: venue, surface/park, rest, travel, schedule density, format and rule regime.
8. Historical odds/market snapshots, only where the data source and timestamp semantics permit lawful use.

For each layer store source owner, upstream lineage, exact file/release/version and hash when available, licence/attribution, retrieval time, event-time semantics, completeness, validation state and known gaps. A source may be reused even when it shares upstream lineage; lineage is recorded rather than falsely calling it independent.

## Transfer-learning rules

- Pretraining may use other leagues in the same sport to learn generic feature representations.
- Fine-tuning and probability calibration must use the target league's own historical observations.
- Cross-league conversion factors (for example player translation factors) require observed transitions between leagues and must be estimated with time-aware validation; never assume a fixed universal conversion.
- When target-league history is sparse, shrink estimates toward a sport-wide prior and expose the uncertainty. Do not silently fill missing target-league facts with another league's data.
- When target-league history is absent, do not issue a fully qualified league-specific forecast. A clearly labelled exploratory estimate may be shown only if the product explicitly permits it; it is not eligible for official picks or backtests.
- Each league and each market gets its own calibration diagnostics and probability reliability report.

## Training and validation controls

- Use chronological walk-forward validation. Never randomly mix future matches into training folds.
- Construct all features as-of the prediction timestamp. Injury, lineup, starting-goalie, odds and roster updates must not leak backward.
- Fit normalization and imputation only on the training fold.
- Keep seasons and rule regimes identifiable; report drift and revalidate after material changes.
- Evaluate log loss, Brier score, calibration slope/intercept, reliability curves and market-specific ROI/EV only where historical odds are valid and timestamped.
- Compare league-specific model, sport-wide prior, and transfer model on the same chronological holdout. Retain transfer only if it improves out-of-sample performance and calibration.
- Keep a baseline and model version for every league/market. Record feature definitions, training window, source snapshot hashes and code commit.
- Results, team-season aggregates, player stats and event-level data are separate fact layers; one cannot stand in for another.

## Current historical import baseline (verified database state before this design)

- Major football: 620 historical match results imported (240 Chinese Super League 2025 + 380 English Premier League 2025-26).
- Volleyball: 4,846 NCAA Division I women's indoor match results from 2019 plus 332 team-season aggregates. Fifteen match results have missing/inconsistent set-score details and are excluded from set-level modelling.
- NHL, NBA, KHL, tennis, American football (NFL/NCAA), and MLB: no bulk historical match-result archive has yet been imported into the research observations corpus in this workstream.
- These figures describe imports made so far, not complete league coverage. Current schedules, form snapshots and event cards are not historical training archives.

## Tavily discovery ledger: current baseline

The existing Tavily discovery ledger contains 62 candidates across all eight directions:
- NHL 11
- NBA 6
- KHL 12
- Major football 5
- Tennis 5
- American football 7
- Volleyball 10
- MLB 6

These are search leads, not accepted data. Search snippets and ranking do not establish completeness, accuracy, point-in-time validity, licence or model eligibility. Resolve each candidate to the publisher/upstream owner, inspect the actual data and terms, pin a version/hash, validate schema and coverage, then import only after rights and data-quality review. Do not count mirrors or search results as historical facts.

## Immediate acquisition priority

1. KHL and tennis: acquire usable historical results first, then match/player/event-level statistics.
2. Volleyball: extend beyond the 2019 NCAA women's sample; pursue the CC0 German indoor archive and additional rights-cleared NCAA/club/national-team archives. Keep beach separate.
3. NHL, NBA, American football and MLB: pin and validate suitable historical archives; do not mistake source discovery for import.
4. Major football: broaden the imported 620 results across competitions and seasons, but do not let football expansion displace missing history in the other seven directions.

## Release gate

A league/market model is not eligible for official prediction output until its own historical coverage, point-in-time feature availability, chronological holdout performance and calibration are documented. Missing or weak target-league data must be visible in the output and lower the model's confidence; it must never be hidden by cross-league transfer.


## Additional Tavily-lead screening (2026-12-07)

The following leads were opened for preliminary qualification after the existing discovery ledger was inspected. They remain candidates, not ingested facts:

- **KHL — Kaggle "Kontinental Hockey League (KHL) player performance":** advertises season- and match-level player performance across KHL history. The available discovery trail does not establish a clear data licence, exact upstream owner, version/hash or completeness. Keep on rights/provenance hold; do not ingest yet. Lead: https://www.kaggle.com/datasets/darkhobbit/kontinental-hockey-league-khl-player-performance
- **Tennis — Cito API:** current docs advertise a very large tennis archive, but current Free tier gives only 30 days of in-depth match history and 500 calls/month; older detailed history is outside the free window. Its terms also prohibit using the service to build a competing service. This is not a zero-cost historical training source for Match-Factor; do not create an account/key or ingest it. Leads: https://dashboard.citoapi.com/docs/api/tennis/ and https://docs.citoapi.com/terms/
- **Indoor volleyball — University of Michigan Athletics archive:** public season pages expose results, rosters and stats in XML/PDF, with seasons listed back to 1990 and some earlier history pages. This may provide a route to extend NCAA women's indoor coverage beyond the 2019 sample. Exact machine-readable season files, terms, row-level coverage and hashes still need inspection. Lead: https://mgoblue.com/sports/2017/6/16/volleyball-archive
- **Indoor volleyball — Ursuline College Athletics archive:** public archive lists season results, statistics, rosters and some player-match logs/season box scores, extending back to 2000. Division/competition scope and data-use terms still need qualification. Lead: https://ursulinearrows.com/sports/2011/10/20/WVB_1020110152.aspx

These findings reinforce the source-selection rule: Tavily is useful for discovering specific archive endpoints, but its search result must be followed to the actual data owner and actual terms. A promising title or large advertised archive is not a licence and is not an import.
