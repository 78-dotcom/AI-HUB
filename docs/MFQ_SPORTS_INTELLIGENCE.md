# MFQ Sports Intelligence — first integration slice

The mfq/sports-intelligence-v1 branch adds a strict coordinator endpoint to the
existing MFQ Quantum Lab service.

## Endpoint

POST /api/sports-intelligence/analyze

It composes the existing:
- six-factor evidence score and favorite-loss scenario diagnostics;
- sport/market probability input contract;
- conservative EV gate;
- exact classical, simulated-annealing and local-QAOA portfolio comparison.

The public selector caps output at one primary recommendation and two backups.
If no candidate passes both the evidence and positive conservative-EV gates,
the result is NO_BET.

## Important boundaries

- Probabilities, odds, event data and evidence references are supplied by the
  caller. This endpoint does not claim to fetch live odds or complete match data.
- The quantum simulator is used only for portfolio optimization and solver
  comparison. It does not modify match probabilities.
- The endpoint is not connected to automatic bet placement.
- A high six-factor score is not a probability.
- A forecast must be archived before kickoff and later settled independently
  before it can count toward calibration, Brier score, log loss, ROI or CLV.

## Next integration stages

1. Multi-sport read-only source adapters with provenance and freshness checks.
2. Sport-specific feature pipelines and calibrated probability models.
3. No-vig market comparison, closing-line capture and prospective archive writes.
4. Walk-forward validation and calibration reports.
5. Controlled live candidate generation only after tests demonstrate reliable
   data coverage and out-of-sample performance.
