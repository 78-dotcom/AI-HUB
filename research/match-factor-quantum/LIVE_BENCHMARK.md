# MFQ live Render benchmark

The live benchmark is intentionally separate from the fast unit-test workflow.

It runs only when a push commit message contains `[live-benchmark]`, or when manually dispatched from GitHub Actions. It calls the deployed Render service at:

`GET /api/quantum/benchmark-suite?repeats=3`

The suite now contains 21 algorithm/register combinations: GHZ, QFT and Grover at 4, 6, 8, 10, 12 and 14 qubits, plus GHZ and QFT at 16 qubits and GHZ at 18 qubits. The 16-qubit Grover case and 18-qubit QFT/Grover cases remain deferred to respect the current CPU work budget. Each included case is repeated three times (63 executions total). The report includes per-backend median CPU times, maximum amplitude deviation, algorithm validation, and total elapsed time.

A successful workflow validates all 21 cases and stores the JSON report as a 30-day artifact. This is a measurement of the deployed Render instance, not the GitHub runner. The two simulator backends execute sequentially on the same Render CPU.

The benchmark is bounded and serialized by the service's quantum-job semaphore. If another quantum job is active, the endpoint returns HTTP 429 and the workflow retries. Before measuring, the workflow waits for `/api/status` to advertise the new benchmark register sizes, preventing a race against an older still-live deployment.

Latest correctness pass: the Grover benchmark uses a uniform initial state, a marked-state phase oracle, and inversion about the mean for every Grover iteration. The live workflow verifies the marked-state probability against the analytical success probability.

The QFT benchmark now uses one exact controlled-phase operator per controlled phase, rather than decomposing each into five elementary gates. The 14-qubit QFT circuit uses 113 operations while retaining analytical phase-ramp validation.

Verified 16-qubit Render run: all 20 cases and all 60 repeated executions passed in 39.3127 seconds. At 16 qubits, median NumPy/Python times were 0.498613/0.699780 seconds for GHZ and 0.499035/6.110983 seconds for QFT. Maximum amplitude deviation across the full suite was below 4e-15. Render memory samples during the run were approximately 86 MB on the 512 MB instance. The 18-qubit GHZ case is the next bounded stage; its live timing and memory will be recorded after deployment.
