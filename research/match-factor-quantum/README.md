# Match-Factor Quantum — research module

This isolated module is being developed alongside AI HUB's existing Match-Factor odds page.

## Current functionality
- Pre-match snapshot validation: odds/data capture must be strictly before event start.
- Sport-neutral last-20 participant history builder (`team_history.py`) for all eight directions, with independent per-participant samples, chronological Elo context and strict pre-event leakage guards. It is a history layer, not a calibrated prediction model.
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
- Add licensed provider adapters for all eight directions: NHL, NBA, KHL, football, tennis, American football (NFL/NCAA), volleyball and MLB, including verified player availability, lineups, confirmed goalies and market prices.
- Use `team_history.py` to build each participant's 20 most recent completed events separately. Keep sport-specific feature sets and calibrated outcome distributions isolated by direction; never treat the shared history layer as a prediction engine.
- Evaluate a gate-model QAOA adapter (e.g. IBM Quantum) against D-Wave annealing and classical baselines on identical QUBO instances before selecting another quantum provider.
- Connect the module to the existing Match-Factor API only after source-rights checks, out-of-sample validation, tests and review.


## Quantum optimizer quick start

See `DATA_SOURCES.md` for the QUBO formulation, platform comparison, example
input, and commands for classical benchmarking and explicitly enabled D-Wave
QPU runs. Install the optional adapter with
`pip install -r requirements-quantum.txt`. A Leap token and applicable QPU
access are required for hardware execution; no hardware job runs by default.

## Data licensing guardrails

See [SOURCE_RIGHTS.md](SOURCE_RIGHTS.md) for the structured, source-by-source
rights review, six mandatory prediction scopes, append-only evidence log and
offline audit registry format. No source is eligible merely because it is
public or marked enabled.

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


## Last-20 history research prototype (not production)

The generic `team_history.py` command is a local research utility. It does
not read the verified Supabase views and does not enforce the two-owner
provenance gate. It may be used for development experiments only; it must not
feed model predictions, backtests or published picks. The approved history
path is `verified_history.py` through the authenticated API below. Until that
path returns 20 complete, pre-event, two-owner matches for each participant,
the decision is NO BET.

## Supabase verified-history reader (integration foundation)

`verified_data.py` is a fail-closed, read-only adapter for
`mfq.verified_entity_match_history`, accessed through the two-argument
server-only `public.mfq_verified_history` RPC. Final-score-only rows use a
separate `public.mfq_verified_score_history` RPC and are never substituted for
participant statistics.
These RPC changes and the structured source-rights gate are defined in pending
feature-branch migrations and are not yet applied to the live Supabase project. Live Supabase still has the legacy
three-argument score-only `public.mfq_verified_history` function. Do not deploy
the updated participant adapter until the migrations run: they drop the legacy
overload before creating the two-argument participant RPC, then create the
distinct score-only RPC. Both RPCs use `SECURITY INVOKER`, an empty `search_path`, an explicit
`current_user = service_role` guard, and EXECUTE granted only to `service_role`;
it does not bypass row-level security or expose the private `mfq` schema. `verified_history.py` builds a separate
last-20 sample for each requested canonical participant key from those verified
rows only, checks the two-owner evidence again, rejects conflicting duplicate
events and post-cutoff rows, and reports exact sample shortfalls. The authenticated
`GET /api/match-factor/verified-history` route exposes this reader to signed-in
AI HUB sessions; it accepts `sport`, `before_date`, repeated `entity_keys`, and
an optional `last` value up to 20. The service-role key remains server-side. It never falls
back to SQLite or raw tables. The participant adapter calls only the two-argument participant RPC and independently checks the two-owner
threshold, distinct corroborating source names, canonical keys, required
payload shapes, and both event-date and collection-time cutoffs on every row.

## Verified walk-forward backtest

`verified_backtest.py` runs chronological fixtures through the production
prediction gate and scores only outputs whose history and target-event facts
passed. It obtains the final result from the same rights-filtered Supabase
verified-facts RPC, requiring two independent owners and a post-kickoff
observation; callers cannot supply or override the settlement label. It never
loads SQLite/raw match history, never passes the actual result to the engine,
and reports blocked fixtures separately so low data coverage cannot be hidden.
It reports multiclass Brier score, log loss and accuracy; it deliberately does
not report ROI/EV/CLV without archived bookmaker prices and explicit settlement
rules. The evaluator is an orchestration/evaluation layer, not a source of
predictions or evidence of model quality.

## Verified prediction gate (integration seam)

`prediction_gate.py` is the single fail-closed orchestration seam between the
verified participant-history reader and any future sport/market engine. It
requires two to four canonical participants, a timezone-aware target kickoff,
a canonical event key, a market identifier, every sport-specific target fact,
and 20 fresh verified matches per participant with every required normalized
statistic. Target facts are loaded only through the server-side
`mfq_verified_event_facts` RPC from `mfq.verified_research_facts`; each fact
must have at least two independent upstream owner groups, two distinct source
IDs, and an observation timestamp strictly before kickoff. Callers cannot
inject target-check claims or a history loader. Missing/stale/short/conflicting/
unavailable history or target facts block execution; there is no SQLite,
raw-table, score-only, or unverified fallback.

The module is a gate, **not a calibrated prediction engine**. Its injected
engine must still be a separately reviewed, sport/market-specific model with
validated inputs and walk-forward calibration. The current NBA/tennis Monte
Carlo routines remain research simulators and must not be treated as production
engines merely because they can be called behind this gate. The RPC and source
IDs are defined in pending migration
`20261205242500_mfq_verified_event_facts_rpc.sql`; do not deploy the updated
reader until the coordinated migration chain is applied.

Tests: `tests/test_mfq_prediction_gate.py` exercises successful dispatch and
fail-closed behavior for missing or single-owner target facts, post-kickoff
observations, stale or short history, missing model statistics, invalid
targets, and unavailable Supabase history. `tests/test_mfq_verified_event_facts.py`
covers RPC filters, credentials, source provenance and point-in-time windows.

`ready_for_prediction` is stricter than `history_complete`: it requires the full
20-match sample, a fresh latest match, and every normalized field in
`MODEL_REQUIRED_STATS` for that sport on every selected row. A score-only row,
a missing metric or a shorter research lookback cannot pass the model gate.
The current target-match lineup, injury, confirmed-goalie, pitcher and other
pre-event checks remain separate inputs and must also be verified before a
market-specific engine is run.
HTTP errors, missing credentials, malformed responses, and invalid rows stop
the request; there is no SQLite or raw-table fallback.

Configure `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` only in a trusted
server environment. The service-role key must never be embedded in a browser,
mobile app, client bundle, CSV, or repository. The private `mfq` schema does not need to be exposed through the Data API;
the RPC reads the verified view under the calling `service_role` privileges.

Example:
```python
from verified_data import load_verified_history

rows = load_verified_history("NBA", "2026-12-03")
```

This remains a verified-history integration foundation, not a complete
production switch. The authenticated API route is now available, but existing
prediction and backtest entry points still need to consume this fail-closed
history before the project can claim end-to-end enforcement. The score-only view currently exposes zero rows: the OpenLigaDB/OpenFootball overlap has only two owner groups, and the provisional Wikipedia candidate is disabled pending provenance and rights review. The detailed participant-history view also currently returns zero rows. The participant-history API never falls back to score-only data. Do not enable live predictions from the local research prototype.
