# Match-Factor Quantum — data source register

## Current ingestion status

| Sport | Connector | Status | Notes |
|---|---|---|---|
| NHL | NHL Web API schedule | Implemented | Public schedule endpoint; not yet player/goalie history |
| Football | football-data.org v4 | Implemented | Requires token; free-plan coverage and quotas apply |
| NBA | Normalized CSV import | Available | Live provider not enabled until terms, fields and quota are verified |
| KHL | Normalized CSV import | Available | No undocumented/private endpoint is called |
| Tennis | Normalized CSV import | Available | Source license must be recorded before bulk import |

## Verified references

- NHL schedule endpoint: https://api-web.nhle.com/v1/schedule/YYYY-MM-DD. Schema is community-documented; validate fields against live responses.
- football-data.org v4: https://api.football-data.org/v4/matches?dateFrom=YYYY-MM-DD&dateTo=YYYY-MM-DD. Send X-Auth-Token. Docs: https://www.football-data.org/documentation/api and https://www.football-data.org/documentation/quickstart.
- Tennis historical data is not automatically commercially reusable. A Jeff Sackmann-derived dataset is documented as CC BY-NC-SA 4.0: https://github.com/tortuga-re/tennis/blob/main/DATA_LICENSE.md.

## Governance

1. Preserve original response JSON and SHA-256 hash for every retrieval.
2. Store UTC capture time and event start time separately.
3. Preserve append-only source snapshots; event rows are a latest-state convenience table.
4. Never infer a missing goalie, injury, lineup, player statistic or match status.
5. Every future feature must carry source, retrieval time and missingness.
6. Never mix post-start or post-match data into a pre-match prediction snapshot.
7. Do not redistribute datasets unless source terms explicitly permit it.

## Run locally

NHL: python research/match-factor-quantum/data_ingest.py nhl --date 2026-12-03

Football: set FOOTBALL_DATA_TOKEN in the environment, then run:
python research/match-factor-quantum/data_ingest.py football --date 2026-12-03

CSV import: python research/match-factor-quantum/data_ingest.py import-csv --sport NBA --file normalized_import_template.csv

Python standard library only. Never commit API tokens.

## Historical backtesting (added)

Use `backtest.py` only with predictions that were actually archived before each
match. Required CSV columns:

`event_id,kickoff_utc,prediction_time_utc,p_home,p_draw,p_away,actual`

- Timestamps must include a timezone (UTC recommended).
- `prediction_time_utc` must be strictly earlier than `kickoff_utc`; the
  evaluator rejects rows that violate this leakage guard.
- `actual` is one of `home,draw,away`.
- Metrics: multiclass log loss, multiclass Brier score, accuracy and top-class
  calibration buckets, alongside uniform-probability baselines.
- Example: `python research/match-factor-quantum/backtest.py --csv predictions.csv`

No historical predictions are reconstructed from final scores. A valid
backtest starts only after genuine pre-match forecasts have been saved.

## Odds and market margin

The backtest module also provides proportional overround removal for a complete
mutually-exclusive market. Supply real bookmaker prices with bookmaker,
market, capture timestamp and event identifiers in your own archive. This
prototype does not connect to Pinnacle or any bookmaker and does not invent
prices. For Asian handicaps, totals with push possibilities, and correlated
markets, use market-specific settlement/probability logic rather than the
simple 1/X normalization.


## Separate NBA and tennis simulation prototypes

`sport_models.py` adds separate models rather than applying a goals-based
Poisson model to unlike sports:

- NBA: seeded score simulation from supplied pre-match point means and standard
  deviations; reports win probabilities, fair odds, point-margin and total
  distributions. It is a normal-score approximation, not yet a possession or
  player-availability model.
- Tennis: seeded point-by-point game/set/match simulation from supplied
  serve-point win probabilities, with best-of-three or best-of-five match
  formats and tiebreaks. It assumes constant serve-point probabilities and
  does not yet model surface, return strength, fatigue or injuries.

These are research prototypes only. Inputs must be estimated from verified
pre-match data, not guessed. Calibration and out-of-sample backtests are
required before using outputs for decisions.


## Candidate value and risk gate

`decision.py` evaluates only supplied, verified pre-match probabilities and
decimal prices. It reports fair odds, raw EV, a conservative EV after an
optional probability haircut, and the uncapped Kelly fraction for reference.
The actual suggested stake is a fixed cap (default 1% of bankroll) only when
conservative EV remains positive; otherwise the result is PASS. This avoids
using full Kelly as a stake recommendation and prevents negative-edge bets.
The module does not account for correlated positions or portfolio-level
exposure yet; candidates must not be combined as if independent.
