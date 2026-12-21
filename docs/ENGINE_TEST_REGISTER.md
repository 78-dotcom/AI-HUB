# AI HUB — Engine Test Register

Last updated: 2026-12-04

This is the durable register for completed validation. Preserve a historical PASS even when raw logs are temporarily unavailable; track evidence recovery separately.

## Quantum simulator

| Stage | Status | Verified evidence |
|---|---|---|
| 16-qubit dual-backend cross-validation | PASSED | `test_sixteen_qubit_cross_validation`: NumPy and Python state-vector backends matched across all 65,536 basis-state probabilities. Tolerance is 1e-9. |
| 20-qubit GHZ sparse cross-validation | PASSED | `test_twenty_qubit_ghz_uses_sparse_validation`: both backends matched the two non-zero GHZ support states; sparse mode deliberately does not compare the full 1,048,576-state distribution. |
| 20-qubit full distribution | NOT CLAIMED | Current bounded test is sparse-output validation, not exhaustive distribution comparison. |
| 20-qubit QFT / Grover | DEFERRED | Explicitly deferred by CPU work-budget guard. |
| 18-qubit GHZ full cross-validation | PASSED IN RECORDED BENCHMARK | Prior live Render benchmark record: 21 cases / 63 executions passed; 18-qubit GHZ compared 262,144 states. |
| Quantum simulator CI | PASSED | Service branch workflow run `47340849794`, 2026-12-04. Repository tests, quantum simulator tests including dual-backend API, and compilation all passed. |
| Live Render smoke | PASSED | Service branch workflow run `47340849931`, 2026-12-04; artifact `mfq-live-production-smoke` retained until 2027-01-03. |
| External D-Wave / IBM QPU execution | NOT CONFIRMED | Do not conflate local simulators, local QAOA/statevector or CI with paid/account-backed hardware jobs. |

### Quantum test interpretation

- The two state-vector backends are NumPy and pure-Python implementations; agreement is cross-validation, not evidence of quantum hardware execution.
- The 20-qubit GHZ test is intentionally sparse: only `000...000` and `111...111` have non-zero amplitude. It checks those two states, not every possible basis state.
- The 20-qubit register is supported by the state-vector simulator and benchmark API. Resource-intensive 20-qubit QFT and Grover cases remain deferred.
- The 20-qubit live performance benchmark workflow was present but its latest run was skipped by its opt-in condition; do not report a fresh 20-qubit performance timing until that benchmark is deliberately run.
- Never describe the simulator as a QPU or claim quantum advantage.

## Sports Intelligence / classical probability + portfolio optimizer

### Required coverage contract (project scope, not completion claim)

- Eight directions: NHL, NBA, KHL, football, tennis, American football
  (NFL/NCAA together), volleyball and MLB.
- Each team requires its own 20 most recent completed matches. Do not treat
  20 league-wide matches or a combined two-team sample as satisfying this.
- Preserve source, capture timestamp, event time, opponent, result and
  sport-relevant statistics. Missing data stays missing and is flagged.
- Existing quantum and synthetic integration passes below do not establish
  sports-data coverage, model calibration or real-match prediction quality.

| Stage | Status | Verified evidence |
|---|---|---|
| Classical probability -> Sports Intelligence -> optimizer integration | PASSED (synthetic live smoke) | Live Render workflow run `47340849931` checked the classical NHL probability endpoint and passed its result into Sports Intelligence. |
| Portfolio solver comparison | PASSED (synthetic live smoke) | The same live smoke verified exact classical, classical simulated annealing and local QAOA statevector diagnostics on one candidate. Reported selected candidate: `live-smoke-nhl`. |
| Probability model in smoke | INTEGRATION ONLY | `independent Poisson score Monte Carlo` was run on synthetic rates. This does not validate real-match probabilities. |
| Real-match forecast quality / profitability | NOT VALIDATED | Synthetic smoke is integration coverage, not sports model accuracy or betting performance. |
| Data rights / complete multi-sport feeds | NOT READY | Provider permissions and licensed coverage remain release blockers. Live API status currently advertises NHL, NBA, KHL, FOOTBALL and TENNIS only; NFL/NCAA, volleyball and MLB are not yet exposed by this service endpoint. |

## Live smoke report details

The archived JSON report for run `47340849931` confirms:
- health check passed;
- safety flags passed: hardware QPU disabled and live betting disabled;
- quantum self-test passed, including NumPy/Python Bell-state comparison with 0.0 maximum probability delta (tolerance 1e-9);
- 3-qubit GHZ simulation passed (counts 253 / 259 for `000` / `111`);
- synthetic classical-probability -> Sports Intelligence -> optimizer flow passed;
- exact classical, simulated annealing and local QAOA statevector diagnostics were present;
- `all_passed: true`.

## CI and deployment

- Current main commit `9e0992790cbd4ed0961e48b35800bc4f2daf3070`: repository Tests and Python checks passed on 2026-12-04.
- Service branch head `60bf546b2e023f1e7f55a4f7f8e983f27f559936`: quantum simulator CI and live Render smoke passed.
- The separate 22-case / 64-execution live performance benchmark is opt-in; its run was skipped, so no new full-suite performance measurement is claimed.
- A successful deployment or HTTP 200 self-test is not, by itself, a performance benchmark.

## Logging rules

1. Keep test status, evidence recovery and deployment status as separate fields.
2. Record register size, algorithm/circuit, backend pair, compared-state count, tolerance, repeats, runtime and memory when available.
3. Distinguish full-distribution checks from sparse-output checks.
4. Distinguish CI/unit tests, live service smoke tests, performance benchmarks and external QPU jobs.
5. Never infer real-match model accuracy from synthetic fixtures.
6. Never downgrade a completed user-confirmed test merely because a report is not immediately visible.
