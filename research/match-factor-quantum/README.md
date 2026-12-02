# Match-Factor Quantum — research module

This isolated module is being developed alongside AI HUB's existing Match-Factor odds page.

## Current functionality
- Pre-match snapshot validation: odds/data capture must be strictly before event start.
- Fair odds, expected value and uncertainty-adjusted EV.
- Historical Brier score, log loss, hit rate, flat-stake ROI and closing-line value.
- Fractional Kelly sizing with a hard 1% per-pick cap and portfolio exposure cap.
- QUBO-inspired binary objective with classical simulated annealing.

## Honest terminology
The optimizer is a **classical simulated-annealing heuristic**, inspired by QUBO. It is not a quantum computer, quantum annealer, QAOA, or proof of quantum advantage. The module does not fetch live sports data and does not generate independent probabilities yet.

## Run
```bash
python research/match-factor-quantum/engine.py research/match-factor-quantum/candidates_template.csv
```

## Input contract
Required columns: event_id, event_time, captured_at, sport, market, selection, bookmaker, odds, probability.
Optional: uncertainty, outcome (1 win / 0 loss), closing_odds, correlation_group.
Timestamps must be ISO-8601 with timezone. A row is rejected if captured_at is at or after event_time.

## Experimental protocol
1. Keep raw source snapshots and capture timestamps immutable.
2. Build chronological walk-forward train/test splits; never leak post-event information.
3. Compare classical baseline, calibrated model and quantum-kernel experiment on identical fixtures.
4. Report Brier, log loss, calibration, closing-line value and ROI with uncertainty intervals.
5. Keep all selections in paper-trading until out-of-sample results are convincing.

## Next stages
- Add verified data adapters for NBA, NHL, KHL, football and tennis.
- Implement sport-specific last-10-game feature sets and outcome distributions.
- Add an optional Qiskit quantum-kernel experiment, then compare it against RBF-SVM and classical baselines.
- Connect the module to the existing Match-Factor API only after tests and review.
