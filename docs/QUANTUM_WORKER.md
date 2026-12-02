# MFQ Quantum Lab background worker

The authenticated Quantum Lab page is available at `/quantum-lab` from the AI HUB navigation. It offers Bell-pair, GHZ, and Hadamard examples, shows worker/queue health, and displays sampled results. The web app submits bounded circuit-simulation jobs to the PostgreSQL-backed
`quantum_jobs` queue. A separate worker claims jobs with PostgreSQL
`FOR UPDATE SKIP LOCKED`, runs the NumPy statevector simulator, and stores
sampled results. Each job is scoped to the submitting individual account.

## API

- `POST /api/quantum/jobs` — submit a circuit simulation (202 Accepted).
- `GET /api/quantum/jobs/{job_id}` — poll one owned job.
- `GET /api/quantum/jobs` — list the latest 20 jobs for the signed-in user.
- `GET /api/quantum/status` — worker heartbeat, queue depth, and running-job count.

The preview/shared-workspace session cannot submit jobs: an individual account
and configured `DATABASE_URL` are required. The API accepts only an allowlist
of gates, 1–20 qubits, up to 200 gates, and 1–10,000 measurement shots. Each account may have at most three queued/running jobs at a time. Submission is rejected with HTTP 503 while the worker heartbeat is offline, so jobs are not silently left waiting. The worker
has a 256 MiB estimated peak-memory budget for a single circuit. It returns sampled
counts, not an exponentially large full probability dictionary.

## Run a worker

Build the dedicated worker image using `Dockerfile.quantum-worker` and start
`python quantum_worker.py`. Configure `DATABASE_URL` with the same private
PostgreSQL connection string used by the web service. Optional
`QUANTUM_WORKER_POLL_SECONDS` defaults to 2 seconds. SIGTERM/SIGINT stops
claiming new work and allows the current job to finish. A heartbeat is refreshed
while the worker is active; jobs abandoned by a dead worker are requeued once
after three minutes without a heartbeat, then marked failed if abandoned again.

## Render deployment and cost

The existing AI-HUB web service is on Render Free (512 MiB memory / 0.15 CPU).
A continuously running Render Background Worker requires a separately provisioned
worker instance and may incur charges. This change deliberately does **not** add
a worker service to `render.yaml`, change the live service plan, or deploy
anything. To enable hosted processing, import the optional [`render.quantum-worker.yaml`](../render.quantum-worker.yaml)
blueprint (or create a worker manually) with the same private `DATABASE_URL`.
The optional blueprint uses a paid Starter worker plan. It has deliberately not
been imported or applied; do so only after choosing/approving the worker plan and
its cost. Until then, the queue/API and
worker are implemented in the repository but no hosted worker is running.

## Reliability notes

Jobs are durable in PostgreSQL and claimed transactionally. A worker crash is detected through the heartbeat; the queue retries an abandoned
job once and then marks it failed. Production still needs retention controls,
alerting, and a tested backup/restore procedure. The existing AI-HUB-DB is noted
in the repository setup guide as a Render Free database scheduled to expire on
December 4, 2026; migrate/upgrade or otherwise preserve it before that date, or
queued jobs and account data may be lost. Keep the queue private,
monitor failed jobs, and add retention controls before public launch.
