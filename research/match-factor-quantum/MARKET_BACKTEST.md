# Cross-sport market backtesting

`market_backtest.py` complements the legacy football 1X2 evaluator with a
market-agnostic evaluator for binary and multiclass markets: NBA/NHL/KHL
moneylines, football 1X2, tennis match winner, totals, handicaps and player
props when represented as mutually-exclusive outcomes.

Each row represents one event + one market. Archive probabilities and optional
complete market prices before kickoff; never reconstruct missing historical
predictions or odds after the event. The evaluator rejects timezone-naive
timestamps, predictions at/after kickoff, invalid probability sums, duplicate
event-market rows and incomplete market price sets. It reports Log Loss,
multiclass Brier, top-outcome accuracy, calibration bins, and a no-vig market
baseline where complete prices were archived. Results are split by sport and
market.

`predictions_market_template.csv` contains only the header. It is intentionally
blank: no synthetic example rows are included, because fabricated historical
predictions or outcomes must never enter a real backtest. Populate it only with
genuinely archived pre-match predictions, odds snapshots and settled outcomes.

Example command (after adding real archived rows):
`python research/match-factor-quantum/market_backtest.py --csv predictions_market.csv`

JSON fields must use the same mutually-exclusive outcome keys, for example
`{"home":0.57,"away":0.43}` and
`{"home":1.72,"away":2.20}`. Do not mix different market definitions in one
row. ROI, CLV and stake performance are intentionally not inferred by this
scoring-only evaluator; those require a properly archived selection, price
timestamp, closing price and settlement rules.

Run tests:
`python -m unittest tests.test_mfq_market_backtest`
