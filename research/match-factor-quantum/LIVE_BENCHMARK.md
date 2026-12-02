# MFQ live Render benchmark

The live benchmark is intentionally separate from the fast unit-test workflow.

It runs when a push commit message contains `[live-benchmark]`, or when manually dispatched from GitHub Actions. It calls the deployed Render service at:

`GET /api/quantum/benchmark-suite?repeats=3`

The suite contains 22 algorithm/register combinations: GHZ, QFT and Grover at 4, 6, 8, 10, 12 and 14 qubits, plus GHZ/QFT at 16 and GHZ at 18 and 20 qubits. The 16-qubit Grover, 18-qubit QFT/Grover and 20-qubit QFT/Grover cases remain deferred. The 20-qubit GHZ case uses sparse-output validation and runs once; the other 21 cases run three times (64 executions total). The report includes per-backend median CPU times, maximum amplitude deviation, algorithm validation, and total elapsed time.

A successful workflow validates all 22 cases and 64 executions and stores the JSON report as a 30-day artifact. This measures the deployed Render instance, not the GitHub runner. The NumPy and pure-Python simulator backends execute sequentially on the same Render CPU.

The benchmark is bounded and serialized by the service's quantum-job semaphore. If another quantum job is active, the endpoint returns HTTP 429 and the workflow retries. Before measuring, the workflow waits for `/api/status` to advertise the expected benchmark register sizes, preventing a race against an older still-live deployment.

The Grover benchmark uses a uniform initial state, a marked-state phase oracle, and inversion about the mean for every Grover iteration. The live workflow verifies the marked-state probability against the analytical success probability.

The QFT benchmark uses one exact controlled-phase operator per controlled phase, rather than decomposing each into five elementary gates. The 14-qubit QFT circuit uses 113 operations while retaining analytical phase-ramp validation.

## Historical baseline before the 20-qubit stage

The earlier 18-qubit Render run passed all 21 then-enabled cases and 63 executions in 52.122612 seconds. At 18 qubits, GHZ median NumPy/Python times were 1.302327/3.385277 seconds. The 16-qubit GHZ medians were 0.493560/0.806145 seconds; 16-qubit QFT medians were 0.400862/5.105456 seconds. Maximum amplitude deviation across the full-distribution suite was below 4e-15. Render memory peaked around 151 MB on the 512 MB instance and CPU reached the allocated 0.15 core limit.

## Post-optimization verification gate

The lazy NumPy index-allocation optimization was merged in PR #41 and deployed. Unit and simulator CI passed, but those checks establish correctness rather than a speedup. A new live run of the complete 22-case suite is required to measure the post-change result. Compare identical cases, per-backend medians and total elapsed time against the historical baseline; do not claim a performance gain unless the measured result supports it. The live production smoke workflow must also pass after the deployment.
