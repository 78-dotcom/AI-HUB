# Match-Factor Quantum — research module

A research-only classical + quantum-simulation decision system for Match-Factor. The Render service is deployed separately from the main AI HUB application.

## Current service

- Render service: `mfq-quantum-lab`
- API: https://mfq-quantum-lab.onrender.com
- Interactive API docs: https://mfq-quantum-lab.onrender.com/docs
- Branch: `mfq-quantum-lab-service`
- Current deployment target: Render Free, Frankfurt, 512 MB RAM / 0.1 CPU / one instance.

## Integrated five-sport workflow

The same pipeline accepts NHL, NBA, KHL, major football and tennis candidates. It does not force a selection: incomplete evidence, negative conservative EV, or an empty qualifying set returns a pass / `NO_BET`.

1. `POST /api/classical/score` — six-factor diagnostic score: statistics/form 25, lineups/injuries 20, tactics/opponent 15, motivation/psychology 20, fatigue/schedule 10, odds movement 10. Every factor must have a source/evidence reference. The endpoint also scores five favorite-loss scenarios.
2. `POST /api/classical/probability` — bounded, sport-specific Monte Carlo distributions from operator-supplied pre-match parameters: Poisson scores for NHL/KHL/football, normal-score approximation for NBA, and point-level serve simulation for tennis. Supports 1,000–50,000 iterations.
3. `POST /api/hybrid/analyze` — joins six-factor evidence, upset scenario, separately calibrated probability, odds, uncertainty, variance and correlations. A candidate is eligible only with complete evidence, positive conservative EV, and probability provenance: source, model version, calibration method, at least 100 validation samples, a dated validation window, calibration no older than 180 days at snapshot time, market-specific validation metadata, a SHA-256 checksum for the calibration artifact, and bounded Brier/log-loss values. Missing declarations return `NO_BET`.
4. Eligible candidates enter one shared QUBO portfolio across all five sports. Exact enumeration, classical simulated annealing and local state-vector QAOA are compared on the same objective. The API reports agreement, disagreement and sport coverage.

**Important:** the 0–100 diagnostic score is not a win probability. Probability inputs are not invented or altered by QAOA. The current service does not automatically collect live sports data, last-10-game features, lineups, injuries, confirmed NHL goalies or bookmaker prices. Inputs must be supplied from verified, permitted sources and probability models must be calibrated out of sample.

## API endpoints

- `GET /health` — readiness.
- `GET /api/status` — capabilities and hard resource limits.
- `GET /api/quantum/self-test` — deterministic simulator/QAOA self-test.
- `POST /api/classical/score` — six-factor and favorite-loss diagnostics.
- `POST /api/classical/probability` — five-sport conditional Monte Carlo probability distributions.
- `POST /api/hybrid/analyze` — shared five-sport portfolio analysis.
- `POST /api/quantum/simulate` — ideal dense state-vector circuit simulation.
- `POST /api/quantum/dual-backend` — compare complete NumPy and pure-Python state distributions.
- `POST /api/quantum/benchmark` and `GET /api/quantum/benchmark-suite` — GHZ, QFT and Grover tests through 14 qubits, GHZ/QFT at 16, GHZ at 18, and sparse-output GHZ validation at 20 qubits. Full-distribution dual-backend validation remains capped at 18 qubits.
- `POST /api/quantum/qaoa` — local QAOA experiment against classical baselines.
- `POST /api/optimize` — bounded portfolio optimizer.

## Simulator limits

- State-vector: 1–20 qubits, up to 1,000 gates, 10,000 shots, and a per-request amplitude-work budget.
- Local QAOA: up to 12 candidate qubits, grid size 4–16, and 5,000 shots.
- Noisy channels, mid-circuit measurement/reset and higher QAOA depth are not implemented.
- Dense state-vector memory grows exponentially; limits are deliberately conservative for the current 512 MB / 0.1 CPU instance.
- Busy simulation requests are rejected with HTTP 429 rather than queued without bound.

This is classical simulation of quantum amplitudes, not a physical QPU. No hardware QPU job, live bet execution or paid quantum compute is triggered automatically. No quantum advantage is claimed.

## Validation status and next gates

- GitHub Actions currently runs the full repository suite and the dedicated quantum simulator suite on every branch update; the live Render smoke workflow separately checks the deployed API. The bounded live benchmark now covers 22 cases: GHZ/QFT/Grover at 4–14, GHZ/QFT at 16, and GHZ at 18 and 20. The 20-qubit GHZ case uses sparse-output validation and one repeat; full-distribution cross-validation remains capped at 18. Higher-work 16-qubit Grover and 18/20-qubit QFT/Grover are deferred.
- The latest Render deployment is live and application startup completed successfully.
- Application startup now performs a read-only authenticated Supabase archive health check; the current live connection is confirmed.
- API behavior is covered by automated in-process tests, including all five sports in one hybrid portfolio, five-sport probability endpoint coverage, duplicate IDs, pre-match timestamp rejection, incomplete evidence and no-bet conditions.
- Latest GitHub Actions validation: 93 repository tests and 64 quantum-simulator tests passed (157 total), plus compile checks.
- The live Render smoke test passed `/health`, `/api/status`, `/api/quantum/self-test`, `/api/quantum/dual-backend` and `/api/quantum/simulate`; its report is retained as an artifact.
- The latest live Render benchmark passed all 21 cases and 63 executions through 18 qubits in 52.12 seconds. The 18-qubit GHZ NumPy/Python medians were 1.302/3.385 seconds. Observed memory was about 151 MB on the 512 MB instance; CPU reached the 0.15-core allocation. The 20-qubit GHZ stage will use sparse-output comparison and one repeat. The workflow waits for the deployed capability marker before measuring, avoiding stale-version races.

Probability provenance is an auditable operator-supplied declaration, not independent proof that a model is genuinely calibrated. The system must still verify calibration artifacts and run chronological out-of-sample backtests before promotion. Paper mode remains mandatory.\n\nBefore any public betting use: obtain data rights for each source; build immutable timestamped datasets; implement verified last-10-game and lineup/goalie adapters; calibrate probabilities by sport and market using chronological walk-forward tests; measure Brier score, log loss, calibration, closing-line value and ROI with uncertainty intervals; and complete operational/security review. Keep paper trading until those gates are met.

## Data licensing guardrails

Free endpoint access is not a data license. NBA.com statistics must not be used for gambling-related analysis under NBA.com Terms of Use Section 9. Automated NHL collection remains disabled pending written permission. Football and tennis sources require source-specific rights review before public or revenue-generating use. See `DATA_SOURCES.md` and `RELEASE_READINESS.md`.

## Quantum backends

The separate research module includes an optional D-Wave quantum-annealing adapter and an IBM gate-model QAOA adapter. Hardware execution requires credentials and explicit opt-in; it has not been run as part of this Render deployment. Compare hardware and classical solvers on identical QUBO instances and report feasibility, objective energy, repeated-run distribution and runtime. Do not claim quantum advantage without reproducible evidence.

## Legacy research workflow

The earlier `engine.py` shortlist is a classical simulated-annealing heuristic. The portfolio optimizer formulates selection as QUBO and includes exact enumeration and classical simulated annealing baselines. Preserve raw source snapshots and timestamps, use chronological train/test splits, and never leak post-event information into pre-match features.
