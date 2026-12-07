# Match-Factor Quantum — research module

This isolated module is being developed alongside AI HUB's existing Match-Factor odds page.

## Current functionality
- Pre-match snapshot validation: odds/data capture must be strictly before event start.
- Fair odds, expected value and uncertainty-adjusted EV.
- Historical Brier score, log loss, hit rate, flat-stake ROI and closing-line value.
- Fractional Kelly sizing with a hard 1% per-pick cap and portfolio exposure cap.
- Separate QUBO portfolio optimizer: exact enumeration and classical simulated annealing baselines, plus optional D-Wave quantum-annealing QPU execution. The hardware path has not yet been run.

## Honest terminology
The legacy `engine.py` shortlist remains a **classical simulated-annealing heuristic**. The separate `quantum_optimizer.py` formulates portfolio selection as QUBO and includes an optional, genuine D-Wave quantum-annealing QPU adapter. No QPU job has yet been submitted; no quantum advantage is claimed. The quantum optimizer selects from supplied EV, variance and correlation estimates; it does not predict matches. The module does not generate independent probabilities yet. The local leakage-aware team-form prototype defaults to the last 20 completed matches strictly before kickoff; the stricter verified-history builder and read-only `/api/research/last20` route are on PR #76 and remain research-only.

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
- Obtain written permissions or use clearly licensed datasets before automated collection. Restricted source records have been disabled: Sportsleader/ESPN, NHL.com/NHL EDGE/MoneyPuck, NBA.com, KHL.ru/Webcaster, MLB Official Stats/Statcast, NCAA.com and NFL official feeds. FIVB VIS and BallDontLie were already disabled. OpenFootball and OpenLigaDB are two distinct football data owners. Their 294 event-level groups pass the exact 1+1 rule and remain verified. The former 588-row team-score projection was removed because event-level agreement alone does not establish each team's perspective; no matching team-entity 1+1 history is available yet. The other seven directions currently have no verified event facts.
- Find rights-cleared, genuinely independent source pairs for all eight directions, including verified player availability, lineups, confirmed goalies, tennis surface and market prices. nflverse is licensed CC BY 4.0 but shares the NFL upstream owner and cannot independently corroborate NFL official data.
- Complete rights-cleared current-season last-20 history for all eight directions, then add sport-specific feature sets and calibrated outcome distributions. The 294 event-level 1+1 Bundesliga facts remain verified; the old team-score projection is excluded until two independent team-perspective entity rows agree on the same team's score and result. A last-20 sample requires exactly one primary source plus exactly one independent control source per match and exact team/player-entity agreement; no current verified last-20 sample exists in any direction.
- Evaluate a gate-model QAOA adapter (e.g. IBM Quantum) against D-Wave annealing and classical baselines on identical QUBO instances before selecting another quantum provider.
- Connect the module to the existing Match-Factor API only after source-rights checks, out-of-sample validation, tests and review.


## Quantum optimizer quick start

See `DATA_SOURCES.md` for the QUBO formulation, platform comparison, example
input, and commands for classical benchmarking and explicitly enabled D-Wave
QPU runs. Install the optional adapter with
`pip install -r requirements-quantum.txt`. A Leap token and applicable QPU
access are required for hardware execution; no hardware job runs by default.

## Data licensing guardrails

Free endpoint access is not a data license. NBA.com statistics must not be
used for gambling-related analysis under NBA.com Terms of Use Section 9.
Automated NHL.com and MoneyPuck ingestion is disabled pending written permission. Sportsleader/ESPN, KHL Webcaster/KHL.ru and FIVB VIS calls also require explicit rights-clearance flags; their source records are disabled where rights are restricted.
Tennis and football datasets also require source-specific rights review before
use in any public or revenue-generating product. See `DATA_SOURCES.md`.


## Release readiness

See [RELEASE_READINESS.md](RELEASE_READINESS.md) for the current production
gate register. The project is research-only until every data-rights,
validation, model, portfolio-risk, integration and operations gate is met.


## Quantum backends and fair benchmarking

- D-Wave quantum annealing QPU: `requirements-quantum.txt`, token via
  `DWAVE_API_TOKEN`.
- IBM gate-model QAOA: `requirements-ibm-quantum.txt`, saved IBM Quantum account
  or `IBM_QUANTUM_TOKEN`. Uses Qiskit QAOAAnsatz and Runtime Sampler V2.
- Run a reproducible 10-trial classical benchmark:
  `python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --benchmark --benchmark-repeats 10`
- Explicitly add D-Wave and/or IBM hardware with `--include-dwave` and
  `--include-ibm-qaoa`. These submit real hardware jobs and may incur charges.
  Do not enable until credentials, access and budget are configured.
- The benchmark compares identical QUBO objective energy, feasibility,
  repeated-run distribution, selection frequency and elapsed time against an
  exact optimum for small cases. No quantum advantage is claimed; hardware
  results are not yet available.


The QUBO now derives a sufficiently large cardinality penalty from the input
objective coefficients and rejects correlations referencing unknown candidates
or conflicting reverse entries. These checks protect the hardware formulation
from malformed or under-penalized portfolio inputs.
