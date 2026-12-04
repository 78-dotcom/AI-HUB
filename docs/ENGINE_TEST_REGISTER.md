# AI HUB — Engine Test Register

Last updated: 2026-12-04

This register separates completed test stages from deployment checks and external hardware runs.

## Quantum engine

| Stage | Status | Record |
|---|---|---|
| 16-qubit stage | PASSED | Historical project record dated 2026-12-02: 93 project tests and 64 quantum-module tests passed, including dual-engine 16-qubit checks. GHZ/QFT 16-qubit benchmarks were included. |
| 20-qubit stage | REPORTED PASSED BY PROJECT OWNER | The project owner confirms that 20-qubit tests were already run and passed. Related development branches exist: `mfq/qubits-20-full-probabilities` and `mfq/qubits-20-ghz-sparse-stage`. The detailed run output/metrics were not recovered during the 2026-12-04 audit; attach the original run ID/report when located. |
| External D-Wave / IBM QPU execution | NOT CONFIRMED | Do not conflate simulator/CI tests with paid or account-backed external hardware jobs. |

## Other engine / deployment checks

- Render service `mfq-quantum-lab`: latest listed deployment succeeded on 2026-12-04.
- A successful deployment or HTTP 200 self-test is not, by itself, a performance benchmark.
- Keep numerical benchmark results (runtime, memory, fidelity/quality, repeats, backend) alongside each future test result.

## Logging rule

Never downgrade a previously completed test merely because its report is not immediately visible. Preserve the historical pass status and separately mark whether the raw evidence/metrics have been recovered. Do not claim external QPU execution unless a provider job/result is recorded.
