# MFQ live Render benchmark

The live benchmark is intentionally separate from the fast unit-test workflow.

It runs only when a push commit message contains `[live-benchmark]`, or when manually dispatched from GitHub Actions. It calls the deployed Render service at:

`GET /api/quantum/benchmark-suite?repeats=3`

The suite now contains 20 algorithm/register combinations: GHZ, QFT and Grover at 4, 6, 8, 10, 12 and 14 qubits, plus GHZ and QFT at 16 qubits. The 16-qubit Grover case remains deferred because it exceeds the current CPU work budget. Each included case is repeated three times (60 executions total). The report includes per-backend median CPU times, maximum amplitude deviation, algorithm validation, and total elapsed time.

A successful workflow validates all 20 cases and stores the JSON report as a 30-day artifact. This is a measurement of the deployed Render instance, not the GitHub runner. The two simulator backends execute sequentially on the same Render CPU.

The benchmark is bounded and serialized by the service's quantum-job semaphore. If another quantum job is active, the endpoint returns HTTP 429 and the workflow retries. Before measuring, the workflow waits for `/api/status` to advertise the new benchmark register sizes, preventing a race against an older still-live deployment.

Latest correctness pass: the Grover benchmark uses a uniform initial state, a marked-state phase oracle, and inversion about the mean for every Grover iteration. The live workflow verifies the marked-state probability against the analytical success probability.

The QFT benchmark now uses one exact controlled-phase operator per controlled phase, rather than decomposing each into five elementary gates. The 14-qubit QFT circuit uses 113 operations while retaining analytical phase-ramp validation.

Previous verified Render run (before adding 16-qubit cases): all 18 cases and all 54 repeated executions passed in 12.556887 seconds. At 14 qubits, median NumPy/Python times were 0.099735/0.911366 seconds for QFT and 0.096608/1.197532 seconds for Grover. The maximum amplitude deviation across that suite was below 3e-15. The updated 20-case live report will be generated after the 16-qubit rollout.
