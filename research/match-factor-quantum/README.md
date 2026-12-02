# Match-Factor Quantum — research module

This isolated module is being developed alongside AI HUB's existing Match-Factor odds page.

## Current functionality
- Pre-match snapshot validation: odds/data capture must be strictly before event start.
- Fair odds, expected value and uncertainty-adjusted EV.
- Historical Brier score, log loss, hit rate, flat-stake ROI and closing-line value.
- Fractional Kelly sizing with a hard 1% per-pick cap and portfolio exposure cap.
- Separate QUBO portfolio optimizer: exact enumeration and classical simulated annealing baselines, plus optional D-Wave quantum-annealing QPU execution. The hardware path has not yet been run.

## Honest terminology
The legacy `engine.py` shortlist remains a **classical simulated-annealing heuristic**. The separate `quantum_optimizer.py` formulates portfolio selection as QUBO and includes an optional, genuine D-Wave quantum-annealing QPU adapter. No QPU job has yet been submitted; no quantum advantage is claimed. The quantum optimizer selects from supplied EV, variance and correlation estimates; it does not predict matches. The module does not generate independent probabilities yet.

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
- Obtain source licenses/permissions for each sport before enabling automated collection. NHL live ingestion is disabled pending written permission; football-data.org collection is gated until the plan and terms are approved for the application's use; NBA.com statistics are prohibited for gambling-related use under NBA.com Terms of Use Section 9.
- Add licensed provider adapters for NBA, NHL, KHL, football and tennis, including verified player availability, lineups, confirmed goalies and market prices.
- Implement sport-specific last-10-game feature sets and calibrated outcome distributions.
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
Automated NHL collection is disabled until written permission is obtained.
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

## MFQ Quantum Lab simulator (current stage)

The isolated MFQ Quantum Lab service now includes a native ideal dense state-vector simulator and a local QAOA experiment.

### Circuit API

POST /api/quantum/simulate

Example Bell pair:

```json
{
  "qubits": 2,
  "gates": [
    {"gate": "H", "target": 0},
    {"gate": "CNOT", "control": 0, "target": 1}
  ],
  "shots": 1024,
  "seed": 7
}
```

Supported single-qubit gates: I, X, Y, Z, H, S, T, RX, RY, RZ.
Supported two-qubit gates: CNOT/CX, CZ, SWAP.
Qubit 0 is the least-significant bit and appears on the right of output bitstrings.

### Local QAOA API

POST /api/quantum/qaoa

Example:

```json
{
  "max_picks": 1,
  "candidates": [
    {"id": "A", "ev": 0.08, "variance": 0.01},
    {"id": "B", "ev": 0.10, "variance": 0.02}
  ],
  "risk_aversion": 0.25,
  "grid_size": 10,
  "shots": 2048,
  "seed": 7802
}
```

The endpoint compares ideal p=1 state-vector QAOA with exact classical enumeration and classical simulated annealing on the same QUBO. It reports a solution gap against the exact optimum when a feasible sample is found.

### Current resource limits

- State-vector: 1–20 qubits, up to 1,000 gates, 10,000 shots, and a per-request amplitude-work budget.
- Local QAOA: 1–12 candidate qubits, grid size 4–16, and 5,000 shots maximum.
- Noisy channels, mid-circuit measurement/reset, and higher QAOA depth are not implemented yet.
- This is classical simulation of quantum amplitudes, not a physical QPU. Dense state-vector memory grows exponentially; limits are deliberately conservative for the current 512 MB / 0.1 CPU Render Free instance.
- No QPU, paid compute, or live betting is triggered automatically.


## Integrated Match-Factor classical + hybrid API

The Render service exposes one paired decision flow for NHL, NBA, KHL, football and tennis:

1. `POST /api/classical/score` computes the user's six-factor diagnostic score:
   statistics/form 25, lineups/injuries 20, tactics/opponent 15,
   motivation/psychology 20, fatigue/schedule 10, odds movement 10.
   Each factor is rated 0–10 and must have an evidence reference. It also
   calculates an explicit favorite-loss scenario score covering opponent
   scoring routes, reaction after conceding, counterattack vulnerability,
   bench depth and the risk of not scoring first.
2. `POST /api/hybrid/analyze` accepts the same six-factor evidence and
   upset-scenario inputs together with a separately calibrated
   sport/market probability, timestamped odds, uncertainty, variance and
   correlations. A candidate is eligible only when its six-factor evidence
   is complete and its conservative EV is positive.
3. Eligible candidates enter one shared QUBO portfolio across all five sports.
   Exact enumeration, classical simulated annealing and local state-vector
   QAOA are compared on the same objective. The API reports solver agreement,
   disagreement and coverage; no forced pick is produced.

Important: the 0–100 classical score is a diagnostic score, **not a probability**.
The QAOA layer does not change or generate match probabilities. No probabilities
are inferred from incomplete data. The probability still must come from an
independently calibrated sport/market model; current Render deployment does
not automatically collect and calculate all live five-sport features, lineups,
injuries, goalie confirmations or bookmaker odds.

### Endpoints

- `GET /health` — service readiness.
- `GET /api/status` — active capabilities and hard limits.
- `GET /api/quantum/self-test` — deterministic simulator/QAOA smoke test.
- `POST /api/classical/score` — six-factor score and favorite-loss diagnostics.
- `POST /api/hybrid/analyze` — joint evidence gate, conservative-EV gate and portfolio solver comparison.
- `POST /api/quantum/simulate` — bounded ideal state-vector simulation.
- `POST /api/quantum/qaoa` — QAOA experiment against classical baselines.

The system remains research/paper-only. No live bet execution, no real QPU job,
no claim of quantum advantage and no production betting recommendation is enabled.
