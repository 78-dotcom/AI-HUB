# Match-Factor Quantum — research module

A research-only classical + quantum-simulation decision system for Match-Factor. The dedicated Render service is separate from the main AI HUB application.

## Current service

- Render service: `mfq-quantum-lab`
- API: https://mfq-quantum-lab.onrender.com
- Interactive API docs: https://mfq-quantum-lab.onrender.com/docs
- Deployment branch: `mfq-quantum-lab-service`
- Runtime: Render Free, Frankfurt, one instance.

## Integrated five-sport workflow

The API currently supports NHL, NBA, KHL, major football and tennis. NFL, volleyball and MLB are not yet implemented in the model/API and must not be presented as supported until sport-specific data contracts, features and tests exist.

1. `POST /api/classical/score` — six-factor diagnostic score: statistics/form 25, lineups/injuries 20, tactics/opponent 15, motivation/psychology 20, fatigue/schedule 10, odds movement 10. Every factor needs a source/evidence reference. The endpoint also scores five favorite-loss scenarios.
2. `POST /api/classical/probability` — bounded sport-specific Monte Carlo distributions from operator-supplied pre-match parameters: Poisson scores for NHL/KHL/football, normal-score approximation for NBA, and point-level serve simulation for tennis.
3. `POST /api/hybrid/analyze` — joins six-factor evidence, upset scenario, separately calibrated probability, odds, uncertainty, variance and correlations. A candidate is eligible only with complete evidence, positive conservative EV and probability provenance. Missing declarations return `NO_BET`.

### Portfolio selection

`max_picks` is a ceiling, not a required number of bets. The hybrid layer evaluates every feasible portfolio size from zero through the requested cap, including the empty portfolio. If every non-empty portfolio has worse risk-adjusted objective than passing, it returns `NO_BET`.

For the bounded hybrid request (maximum 12 candidates), exact classical enumeration chooses the final portfolio. Classical simulated annealing and local state-vector QAOA then cross-check the same QUBO at the chosen cardinality. Approximate solver outputs cannot overrule the exact optimum. Candidate variance must be supplied explicitly and must be positive; missing risk data is not silently treated as zero.

**Important:** the 0–100 diagnostic score is not a win probability. Probability inputs are not invented or altered by QAOA. The current service does not automatically collect last-10-game features, lineups, injuries, confirmed NHL goalies or bookmaker prices. Inputs must be supplied from verified, permitted sources and probability models must be calibrated out of sample.

## API endpoints

- `GET /health` — application health response.
- `GET /api/status` — capabilities and hard resource limits.
- `GET /api/quantum/self-test` — deterministic simulator/QAOA self-test.
- `POST /api/classical/score` — six-factor and favorite-loss diagnostics.
- `POST /api/classical/probability` — five-sport conditional Monte Carlo distributions.
- `POST /api/hybrid/analyze` — shared five-sport portfolio analysis.
- `POST /api/quantum/simulate` — ideal dense state-vector circuit simulation.
- `POST /api/quantum/dual-backend` — compare NumPy and pure-Python state distributions.
- `POST /api/quantum/benchmark` and `GET /api/quantum/benchmark-suite` — bounded simulator benchmarks.
- `POST /api/quantum/qaoa` — local QAOA experiment against classical baselines.
- `POST /api/optimize` — bounded classical portfolio optimizer.

## Simulator limits

- State-vector: 1–20 qubits, up to 1,000 gates and 10,000 shots.
- Local QAOA: up to 12 candidate qubits, grid size 4–16 and 5,000 shots.
- Dense state-vector memory grows exponentially; limits are deliberately conservative for the current small Render instance.
- Busy simulation requests are rejected with HTTP 429 rather than queued without bound.

This is classical simulation of quantum amplitudes, not a physical QPU. No hardware QPU job, live bet execution or paid quantum compute is triggered automatically. No quantum advantage is claimed.

## Validation and deployment status

- PR #46's GitHub Actions tests, quantum simulator/API tests and compile checks passed before merge.
- Render deployed commit `37f593a5c583e7cb73bbf01795423773495a10eb`; build and deploy both succeeded, application startup completed, and the root route returned HTTP 200.
- Application startup confirmed a Supabase archive connection. The prediction, odds-snapshot and settlement archive counts were all zero at the last startup check.
- The live smoke workflow is opt-in (workflow dispatch or a `[live-smoke]` commit tag). Tagged run #18 passed `/health`, `/api/status`, `/api/quantum/self-test`, `/api/quantum/dual-backend` and `/api/quantum/simulate`; the Bell-state NumPy/Python probability distributions matched exactly (maximum absolute delta 0.0). The smoke suite did not directly exercise `/api/hybrid/analyze`; the new at-most-K hybrid selection is covered by repository and research unit tests. The live benchmark remains opt-in and its latest run was skipped.
- No D-Wave or IBM hardware job has been submitted. Local QAOA is an ideal classical state-vector emulation.

Probability provenance is an auditable operator-supplied declaration, not independent proof that a model is genuinely calibrated. The service must still verify calibration artifacts and run chronological out-of-sample backtests before promotion. Paper mode remains mandatory.

## Data licensing guardrails

Free endpoint access is not a data license. NBA.com statistics must not be used for gambling-related analysis under NBA.com Terms of Use Section 9. Automated NHL collection remains disabled pending written permission. Football and tennis sources require source-specific rights review before public or revenue-generating use. See `DATA_SOURCES.md` and `RELEASE_READINESS.md`.

## Next engineering gates

1. Independently verify calibration artifacts and enforce a trusted registry.
2. Accumulate genuine timestamped pre-match predictions, odds and settlements in the connected Supabase archive.
3. Implement licensed sport-specific last-10-game, lineup, injury, goalie and player-prop adapters.
4. Add NFL, volleyball and MLB only after their data, probability models, market settlement rules and tests are ready.
5. Run chronological walk-forward validation and prospective paper trading; report Brier, log loss, calibration, closing-line value and ROI with uncertainty intervals.
6. Verify current Render endpoints with a live smoke test and benchmark the deployed commit.
7. Keep live betting disabled until all data-rights, model-validation, risk and operational gates pass.
