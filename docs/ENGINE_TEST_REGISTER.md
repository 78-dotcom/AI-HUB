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
| Live dual-backend API smoke | PASSED | GitHub Actions run 47344703212, 2026-12-04: quantum simulator tests including dual-backend API passed. |
| Live Render smoke | PASSED | GitHub Actions run 47344703139, 2026-12-04: public health and Supabase bridge checks passed. |
| External D-Wave / IBM QPU execution | NOT CONFIRMED | Do not conflate local simulators, local QAOA/statevector or CI with paid/account-backed hardware jobs. |

### Quantum test interpretation

- The two state-vector backends are NumPy and pure-Python implementations; agreement is cross-validation, not evidence of quantum hardware execution.
- The 20-qubit GHZ test is intentionally sparse: only `000...000` and `111...111` have non-zero amplitude. It checks those two states, not every possible basis state.
- The 20-qubit register is supported by the state-vector simulator and benchmark API. Resource-intensive 20-qubit QFT and Grover cases remain deferred.
- Never describe the simulator as a QPU or claim quantum advantage.

## Sports Intelligence / classical probability + portfolio optimizer

| Stage | Status | Verified evidence |
|---|---|---|
| Classical probability -> Sports Intelligence -> optimizer integration | PASSED (synthetic smoke fixture) | PR #48 merged; live Render smoke workflow exercises the NHL classical probability endpoint and sends its output into Sports Intelligence. |
| Portfolio solver comparison | PASSED (synthetic smoke fixture) | Smoke verifies exact classical, classical simulated annealing and local QAOA statevector diagnostics on the same candidate. Exact classical remains authoritative; QAOA does not modify match probabilities. |
| Real-match forecast quality / profitability | NOT VALIDATED | Synthetic smoke is integration coverage, not sports model accuracy or betting performance. |
| Data rights / complete multi-sport feeds | NOT READY | Provider permissions and licensed coverage remain release blockers. |

## CI and deployment

- Current main commit `9e0992790cbd4ed0961e48b35800bc4f2daf3070`: repository Tests and Python checks passed on 2026-12-04.
- Tests workflow: run `47344703212`, successful.
- Python checks workflow: run `47344703202`, successful.
- Quantum simulator tests workflow: run `47344703159`, successful; its job included repository tests, quantum simulator tests including dual-backend API, and compilation of quantum service/research modules.
- Production smoke workflow: run `47344703139`, successful.
- A successful deployment or HTTP 200 self-test is not, by itself, a performance benchmark.

## Logging rules

1. Keep test status, evidence recovery and deployment status as separate fields.
2. Record register size, algorithm/circuit, backend pair, compared-state count, tolerance, repeats, runtime and memory when available.
3. Distinguish full-distribution checks from sparse-output checks.
4. Distinguish CI/unit tests, live service smoke tests, performance benchmarks and external QPU jobs.
5. Never infer real-match model accuracy from synthetic fixtures.
6. Never downgrade a completed user-confirmed test merely because a report is not immediately visible.
