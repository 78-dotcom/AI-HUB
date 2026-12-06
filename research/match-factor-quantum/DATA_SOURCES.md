# Match-Factor Quantum — data source register

## Current ingestion status

| Sport | Connector | Status | Notes |
|---|---|---|---|
| NHL | Normalized CSV import | Permission-gated | Automated NHL API harvesting/persistence is disabled pending written permission for the exact feed and intended use |
| Football | football-data.org v4 | Permission-gated | Adapter exists, but current published terms do not explicitly clear commercial model training or retained historical use after cancellation; no rights approval is recorded |
| NBA | Normalized CSV import | Available | Live provider not enabled until terms, fields and quota are verified |
| KHL | Normalized CSV import | Available | No undocumented/private endpoint is called |
| Tennis | Normalized CSV import | Available | Source license must be recorded before bulk import |
| American football (NFL/NCAA) | Normalized CSV import | Not source-cleared | NFL and NCAA are one Match-Factor direction; provider rights and coverage must be verified |
| Volleyball | Normalized CSV import | Not source-cleared | Provider rights, competition coverage and match-stat fields must be verified |
| MLB | Normalized CSV import | Not source-cleared | Provider rights and coverage must be verified |

The football-data.org adapter is technically implemented but must remain disabled for persistent Match-Factor use until written terms or a current licence explicitly cover collection, storage/retention, model training, derived predictions, public output and commercial use. Its published general terms require attribution and restrict use after cancellation; they do not clearly grant all required scopes. Sources: https://www.football-data.org/about and https://www.football-data.org/documentation/api.

## Source eligibility and legal-use gate

See [SOURCE_RIGHTS.md](SOURCE_RIGHTS.md) for the append-only structured review log and required scopes. The feature-branch migration adds `mfq.source_rights_reviews` and makes all three verified views depend on `mfq.prediction_eligible_sources`. A source needs an explicit, evidence-backed approval for collection, storage, model training, prediction generation, public output and commercial use; missing reviews fail closed. No approvals are preloaded. This migration is pending and has not been applied to live Supabase.

- A source with `enabled=false` is excluded from both verified Supabase views, even if it has an owner mapping and matching values.
- A follow-up feature-branch migration records restricted rights decisions and disables football-data.co.uk (free data excludes commercial/AI training), TennisMyLife (non-commercial research only without written permission), Volleyball API Free Results Feed (prohibits bulk database reconstruction/competing products), LiveScores (prohibits commercial reuse and automated extraction without a licence), Flashscore/Livesport (personal-use only; commercial use, scraping and database extraction prohibited), UEFA.com (non-commercial viewing only; database collection and AI/model training prohibited), and the three NBA-owned sources (NBA Terms of Use prohibit gambling use and commercial use of NBA Statistics without express consent). They remain audit-only. See [SOURCE_RIGHTS.md](SOURCE_RIGHTS.md).
- NBA.com Stats, the official NBA injury report and NBA.com game recaps are retained for audit/reference only and disabled for Match-Factor betting analysis pending explicit rights clearance; the official NBA terms restrict gambling-related use of NBA-owned data.
- Sportsleader Data Releases and the hosted MCP endpoint are convenience aggregators of ESPN and other providers. They are not independent upstream owners. Their source rows have no upstream owner mapping until row-level original-provider provenance is preserved. Flashscore is also a multi-provider aggregator and is blocked for commercial/automated Match-Factor ingestion under its official terms; use only as a public discovery aid outside the persistent pipeline.
- A host, mirror, aggregator or export project must never be treated as an independent upstream data owner merely because it has a separate domain or repository.

## Rights/provenance findings added 2026-12-05

The source-rights audit now distinguishes candidate publishers from true
independent upstream owners and records the applicable commercial-use limits.
New candidates: CFBD (commercial API terms cover storage, model training and
derived predictions, subject to quota and no raw-feed redistribution),
nflverse (CC BY 4.0 for most releases; feed-specific exceptions), and
Retrosheet (commercial reuse allowed with required attribution). Puck Nightly
is approved only as a candidate for its own CC BY 4.0 NHL-derived analytics,
not as an independent source for raw NHL scores or box scores.

Explicit blockers are recorded for NBA.com/Sports Reference, NHL.com,
KHL-derived IceStat, Volleyball World/Volleybox and tennis sources with
non-commercial or scraping restrictions. See
[SOURCE_RIGHTS.md](SOURCE_RIGHTS.md). No source is auto-approved and no
database ingestion or live permission change is authorized by this audit.


Additional checks narrowed the candidates further: Retrosheet is a commercially reusable MLB historical source only through its published 2025 coverage (not a current 2026 20-game/team feed); CFBD has clear commercial/model-use terms but needs row-level upstream provenance; nflverse licensing is feed-specific; Hoops Nightly and Puck Nightly license only their own derived metrics, not raw NBA/NHL feeds; Valuebetennis offers CC BY 4.0 2021–2026 results/odds but its input lineage must be resolved before independent-owner counting; Tennis Data Innovations prohibits commercial scraping/model use without a licence. See SOURCE_RIGHTS.md.

## Mandatory fact verification

Every model feature comes from exactly one assigned, rights-approved **Primary** source for its sport/competition/field-group/time scope. One genuinely independent **Control** performs a scoped QC audit of a sample or period; it is not a second feature feed and its observations are never ingested as model features. No third source is required. Material discrepancies, unclear lineage, expired audits or missing rights block the affected scope. See [PRIMARY_CONTROL_SOURCE_POLICY.md](PRIMARY_CONTROL_SOURCE_POLICY.md).

## Verified references

- NHL Terms of Service: https://www.nhl.com/info/terms-of-service. Section 2 prohibits unauthorized automated spidering, scraping or harvesting. The live NHL adapter is deliberately disabled until written permission covers the exact feed, automated collection, storage and intended use. The normalizer remains for records supplied under an independently verified license.
- football-data.org v4: https://api.football-data.org/v4/matches?dateFrom=YYYY-MM-DD&dateTo=YYYY-MM-DD. Send X-Auth-Token. Docs: https://www.football-data.org/documentation/api and https://www.football-data.org/documentation/quickstart.
- Tennis historical data is not automatically commercially reusable. A Jeff Sackmann-derived dataset is documented as CC BY-NC-SA 4.0: https://github.com/tortuga-re/tennis/blob/main/DATA_LICENSE.md.

## Match-Factor coverage contract

The analysis target is the **20 most recent completed matches for each team**, not
20 matches pooled across a league or sport. The two teams in a fixture must each
have their own independently ordered 20-match history. Keep opponent identity,
competition, event time, result and all available sport-relevant observations;
do not silently substitute fewer games. If fewer than 20 eligible matches or
required fields are available, record the exact shortfall and mark the feature
incomplete. The 20-match requirement is a target specification, not a claim
that any current source or dataset already satisfies it.

The eight directions are NHL, NBA, KHL, football, tennis, American football
(NFL/NCAA as one direction), volleyball and MLB. Importer support only enables
the common normalized event format; it does not certify source rights, full
historical coverage, player/lineup fields or a calibrated model.

## Governance

1. Preserve original response JSON and SHA-256 hash for every retrieval.
2. Store UTC capture time and event start time separately.
3. Preserve append-only source snapshots; event rows are a latest-state convenience table.
4. Never infer a missing goalie, injury, lineup, player statistic or match status.
5. Every future feature must carry source, retrieval time and missingness.
6. Never mix post-start or post-match data into a pre-match prediction snapshot.
7. Do not redistribute datasets unless source terms explicitly permit it.

## Run locally

NHL: automated ingestion is disabled. Import only a normalized dataset whose license explicitly permits the intended collection, storage and analysis.

Football: automated ingestion is permission-gated. Verify the current plan and
written terms for this application and intended public/commercial betting use,
then create a source-specific rights registry after written review and provide
both FOOTBALL_DATA_TOKEN and --rights-registry. An environment flag alone cannot
authorize collection:
python research/match-factor-quantum/data_ingest.py football --date 2026-12-03 --rights-registry source_rights.json

CSV import: python research/match-factor-quantum/data_ingest.py import-csv --sport NBA --file licensed_normalized_data.csv --rights-registry source_rights.json

Every imported row must include an exact source name, license_name, license_url,
rights_for_betting=yes, rights_for_storage=yes and
rights_for_public_commercial_use=yes. Missing or
negative declarations are rejected. These declarations are an import-time audit
check only; they do not create a database rights approval and are not a legal
determination. The importer also requires a separate approved rights-registry
entry with all six scopes. OpenLigaDB's season importer uses the same gate.
Without that record, no network fetch or persistent write is performed.

Python standard library only. Never commit API tokens.

## Historical backtesting (added)

Use `backtest.py` only with predictions that were actually archived before each
match. Required CSV columns:

`event_id,kickoff_utc,prediction_time_utc,p_home,p_draw,p_away,actual`

- Timestamps must include a timezone (UTC recommended).
- `prediction_time_utc` must be strictly earlier than `kickoff_utc`; the
  evaluator rejects rows that violate this leakage guard.
- `actual` is one of `home,draw,away`.
- Metrics: multiclass log loss, multiclass Brier score, accuracy and top-class
  calibration buckets, alongside uniform-probability baselines.
- Example: `python research/match-factor-quantum/backtest.py --csv predictions.csv`

No historical predictions are reconstructed from final scores. A valid
backtest starts only after genuine pre-match forecasts have been saved.

## Odds and market margin

The backtest module also provides proportional overround removal for a complete
mutually-exclusive market. Supply real bookmaker prices with bookmaker,
market, capture timestamp and event identifiers in your own archive. This
prototype does not connect to Pinnacle or any bookmaker and does not invent
prices. For Asian handicaps, totals with push possibilities, and correlated
markets, use market-specific settlement/probability logic rather than the
simple 1/X normalization.


## Separate NBA and tennis simulation prototypes

`sport_models.py` adds separate models rather than applying a goals-based
Poisson model to unlike sports:

- NBA: seeded score simulation from supplied pre-match point means and standard
  deviations; reports win probabilities, fair odds, point-margin and total
  distributions. It is a normal-score approximation, not yet a possession or
  player-availability model.
- Tennis: seeded point-by-point game/set/match simulation from supplied
  serve-point win probabilities, with best-of-three or best-of-five match
  formats and tiebreaks. It assumes constant serve-point probabilities and
  does not yet model surface, return strength, fatigue or injuries.

These are research prototypes only. Inputs must be estimated from verified
pre-match data, not guessed. Calibration and out-of-sample backtests are
required before using outputs for decisions.


## Candidate value and risk gate

`decision.py` evaluates only supplied, verified pre-match probabilities and
decimal prices. It reports fair odds, raw EV, a conservative EV after an
optional probability haircut, and the uncapped Kelly fraction for reference.
The actual suggested stake is a fixed cap (default 1% of bankroll) only when
conservative EV remains positive; otherwise the result is PASS. This avoids
using full Kelly as a stake recommendation and prevents negative-edge bets.
The decision module evaluates single candidates. Use the separate
`quantum_optimizer.py` portfolio layer to account for supplied pairwise
correlations and risk when selecting a group; this is not yet a full bankroll
allocation or settlement simulator.


## Quantum and quantum-inspired portfolio optimization

`quantum_optimizer.py` formulates portfolio selection as a QUBO:
maximize supplied positive conservative EV while penalizing individual
variance and pairwise correlated exposure, subject to selecting exactly K
candidates. Inputs are already-computed candidate estimates; this module does
not create or validate match probabilities.

Three solver paths are available:

- Classical exact enumeration: global optimum for up to 24 candidates; used as
  the ground-truth baseline on small instances.
- Classical simulated annealing: dependency-free heuristic baseline.
- D-Wave QPU: optional quantum annealing through `dwave-system` and
  `EmbeddingComposite(DWaveSampler)`. Requires a D-Wave Leap account, API
  token in `DWAVE_API_TOKEN`, an available QPU solver, and paid/credited
  access as applicable. Returned samples are filtered for the required
  portfolio cardinality; a run with no feasible sample fails closed.
- IBM gate-model QAOA: optional QAOA circuit using Qiskit and IBM Runtime
  Sampler V2. The QUBO is converted to an Ising Hamiltonian; COBYLA tunes
  circuit parameters from measured samples. Requires an IBM Quantum account
  and a real backend. Each objective evaluation submits a hardware job, so
  this prototype is limited to 20 candidate qubits and hardware use may incur
  charges.

Install optional dependencies separately:
- D-Wave: `pip install -r requirements-quantum.txt`; configure `DWAVE_API_TOKEN`.
- IBM QAOA: `pip install -r requirements-ibm-quantum.txt`; configure a saved IBM Quantum account or `IBM_QUANTUM_TOKEN`. Optional `IBM_QUANTUM_INSTANCE` selects the service instance.

Classical comparison:
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend compare`

QPU execution (explicitly submits a hardware job and may incur charges):
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend dwave-qpu --reads 500`

Side-by-side exact + classical annealing + D-Wave + IBM QAOA (each hardware
provider must be explicitly enabled and may incur charges):
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend compare --include-dwave --include-ibm-qaoa --reads 500`

Run only the IBM QAOA hardware path:
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend ibm-qaoa --reads 1024 --qaoa-reps 1 --qaoa-maxiter 20`

Run only the D-Wave hardware path:
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend dwave-qpu --reads 500`

Repeat the same small QUBO across independent classical seeds and, if enabled,
separate hardware runs; report best/median/mean/worst energy, feasibility,
selection frequency and wall-clock time:
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend compare --benchmark --benchmark-repeats 10 --reads 500`
Add `--include-dwave` and/or `--include-ibm-qaoa` only when intentionally
submitting chargeable hardware jobs. Benchmark mode requires exact enumeration
and is therefore limited to 24 candidates.

For more than 24 candidates, skip exact enumeration and compare heuristic
solvers instead:
`python research/match-factor-quantum/quantum_optimizer.py --input portfolio.json --backend compare --skip-exact`

Example input shape:

```json
{
  "max_picks": 2,
  "candidates": [
    {"id": "match-a", "ev": 0.08, "variance": 0.15,
     "correlations": {"match-b": 0.75}},
    {"id": "match-b", "ev": 0.10, "variance": 0.20,
     "correlations": {"match-a": 0.75}},
    {"id": "match-c", "ev": 0.06, "variance": 0.10, "correlations": {}}
  ]
}
```

This is a genuine quantum-annealing execution path, not a claim that the
hardware has been accessed or that it outperforms classical solvers. No QPU
job is submitted unless the user configures credentials and explicitly runs
the `dwave-qpu` backend. Benchmark objective energy, feasibility, wall-clock
time, provider-reported QPU timing, repeatability and solution quality against
the classical baselines on identical QUBO instances. Current quantum
advantage is unproven for this workload; exact enumeration is expected to win
on small instances. Portfolio optimization is separate from event prediction.


## Quantum platform comparison and selection

D-Wave is the direct QUBO/annealing path. IBM QAOA is the gate-model path:
the same QUBO is converted to an Ising Hamiltonian and sampled with a
parameterized QAOA circuit plus classical COBYLA optimization. Both are
optional hardware adapters and must be explicitly enabled. This is a platform
comparison, not a claim that either architecture is superior.

| Platform | Hardware approach | Fit for this portfolio QUBO | Access and caveats |
|---|---|---|---|
| D-Wave Leap | Quantum annealing QPU; Ocean SDK also exposes classical and hybrid solvers | Direct QUBO/BQM mapping; lowest translation overhead for the current formulation | Requires Leap account, token, available solver and applicable paid/credited access. QPU samples are heuristic and may be infeasible/noisy. |
| IBM Quantum | Gate-model QPUs; QAOA uses a parameterized circuit plus a classical optimizer | Implemented optional adapter: QUBO-to-Ising mapping, QAOAAnsatz, COBYLA and Runtime Sampler V2 | Requires IBM Quantum account/backend access. Each optimizer evaluation submits a hardware job; circuit depth, noise, shots and queue time matter. Limited to 20 candidate qubits in this prototype. |
| Amazon Braket | Managed access to several hardware modalities plus managed/local simulators and hybrid jobs | Useful for comparing different QPU providers and simulator baselines; QAOA/hybrid workflows are supported | AWS account, region, IAM and S3 setup; hardware, simulator and classical resources are billed separately. It is an orchestration/service layer, not a single quantum architecture. |
| Classical exact | Enumerates all feasible subsets | Ground-truth optimum for small candidate sets | Exponential growth; current implementation capped at 24 candidates. |
| Classical simulated annealing | Classical stochastic search | Dependency-free heuristic baseline | Not quantum computing and not evidence of quantum advantage. |

Official technical references:
- D-Wave Ocean software stack: https://sdk-docs.readthedocs.io/en/latest/ocean/stack.html
- D-Wave Leap setup and authorization: https://docs.dwavequantum.com/en/latest/ocean/index_get_started.html
- IBM Quantum account setup: https://qiskit.qotlabs.org/docs/guides/initialize-account
- IBM QAOA algorithm: https://qiskit.qotlabs.org/docs/tutorials/quantum-approximate-optimization-algorithm
- IBM Quantum Sampler V2 setup and execution: https://qiskit.qotlabs.org/docs/guides/get-started-with-sampler
- Amazon Braket quantum hardware, simulators and hybrid jobs: https://aws.amazon.com/documentation-overview/braket/

Future IBM and Braket adapters should not be added merely to increase the
number of providers. First define a shared benchmark contract and compare
identical QUBO instances, feasible-solution rate, objective energy, wall-clock
time, hardware execution time, shots/reads, repeatability and total cost.
A provider is useful only if it adds measurable value over the classical
baselines for the actual portfolio sizes encountered.


## Sport-specific data-rights gates

- **NBA:** NBA.com Terms of Use, Section 9, expressly prohibit using NBA Statistics in connection with gambling activity, including legal gambling. Therefore NBA.com is not an allowed source for Match-Factor betting analysis. Official terms: https://www.nba.com/termsofuse. Use a separate provider only after verifying that its contract/license expressly permits betting-related analysis, storage, and the project's commercial/public use.
- **NHL:** NHL Terms of Service, Section 2, prohibit unauthorized automated scraping/harvesting. The NHL Web API ingestion path is disabled pending written permission. A normalized CSV import is not automatically rights-cleared; source and license must be recorded before import.
- **Tennis:** Jeff Sackmann-derived data identified above is CC BY-NC-SA 4.0; non-commercial terms may not cover a revenue-generating/public betting product. Do not ingest for such use without a compatible license or permission.
- **Football:** football-data.org General Terms say an API key applies to a single registered application; its provider states free use is for non-commercial use and commercial use requires contacting the provider. Automated ingestion now requires a separate approved structured rights-registry record with all six Match-Factor scopes; an environment flag cannot bypass this gate. The API also requires visible attribution. Sources: https://www.football-data.org/about and https://www.football-data.org/documentation/faq. Football-data.co.uk is a separate source and is not interchangeable with football-data.org.
- **KHL:** no live connector is enabled. Use only a documented provider with explicit rights for the intended use.

The importer also hard-blocks rows explicitly identifying NBA.com in the source
or license URL, even if a CSV claims positive rights flags, because NBA.com
Terms of Use Section 9 prohibits gambling-related use of NBA Statistics.

The system must fail closed on missing source permission. CSV imports require
an explicit license name, terms URL, and affirmative rights declarations for
betting-related analysis, storage and public/commercial use. These are
recorded in each raw row. The importer cannot independently validate a legal
license, so a human must verify the underlying terms before marking any right
as yes. Free endpoint access is not a license to automate collection, store,
train on, or use data in a public or commercial betting product.


## Source-owner and rights review update (2026-12-05)

- **OpenFootball football.json** is mapped to the separate `openfootball_project` owner group after review of its official CC0-1.0 repository license. The mapping applies only to the OpenFootball dataset; the dataset is results/fixtures-only, and CC0 does not clear unrelated third-party materials. License: https://github.com/openfootball/football.json/blob/master/LICENSE.md. It remains one independent owner group and cannot verify itself.
- **LiveScores Football Results Archive** is disabled. Its published terms restrict use to domestic/private purposes, require a licence for commercial/business reuse, and prohibit data mining, robots or similar extraction methods. Terms: https://www.livescores.com/terms/.
- **PlayerWON NHL Game Log** is disabled pending row-level provenance. PlayerWON permits commercial analysis of PlayerWON-created datasets, but its terms explicitly do not grant rights to underlying third-party materials; see https://www.playerwon.ca/data-use/. The current stored rows do not preserve enough provenance to distinguish those categories.
- **Silasporta KHL Schedule Archive**, **TennisExplorer Results Archive**, and **Volleyball.it Results Archive** are disabled pending source-specific rights and provenance review.
- Current Supabase registry audit: 90 source records total; 20 mapped to 13 reviewed owner groups; 82 source records enabled. Enabled status alone does not establish rights for every use or prove that any event has two-source corroboration.



## OpenLigaDB football corroboration source (2026-12-05)

- Registered **OpenLigaDB Community Match Results** under its own upstream owner group, separate from OpenFootball. The official data licence is ODbL 1.0 and permits commercial use subject to attribution and share-alike obligations for redistributed modified databases: https://openligadb.de/en/license.
- Official API documentation: https://api.openligadb.de/index.html. The season endpoint returns match records including match IDs, dates, teams, finished status, results and goals. Use the low-cost last-change endpoint for polling, cache centrally, and respect the provider's fair-use limits: no more than one live request every 30–60 seconds per league, with backoff for 429/5xx: https://www.openligadb.de/en/terms-of-use.
- OpenLigaDB says records are entered and maintained by registered users, without editorial review or an accuracy warranty. Therefore it is a **secondary community source**, not a primary truth source. A match fact may enter verified history only when its canonical event/team identity and result exactly agree with another independent owner; conflicts remain blocked.
- The source is registered in Supabase under the distinct `openligadb_project` owner group. A one-request 2025/26 Bundesliga season pull was completed into local SQLite staging (306 matches; payload SHA-256 `abc7e9ca7be460232aa9a83905e6fd6d23b8151f778671a610523316e9e54876`). The full normalized match rows are not stored in the Supabase staging table yet.


## OpenLigaDB historical football pilot adapter (2026-12-05)

- `openligadb_ingest.py` fetches one explicitly selected historical league-season via the documented season endpoint and stores the original JSON payload, SHA-256 hash and retrieval timestamp through the shared append-only snapshot writer.
- Example (one historical season, not a live polling loop): `python research/match-factor-quantum/openligadb_ingest.py --league bl1 --season 2025`.
- The adapter selects the full-time regular-play score only when `resultTypeKind == After90Minutes`. It never guesses from array order, legacy result IDs or penalty scores. If that semantic field is absent or ambiguous, the match is marked `FINISHED_SCORE_UNRESOLVED` and score fields remain null.
- It rejects duplicate source match IDs, missing team names, malformed payloads and timezone-naive timestamps. It does not import logos, lineups, player statistics, odds or injury information.
- The adapter itself writes only to local SQLite staging. After the one-off reconciliation, the 294 exact-score overlaps were separately recorded as `final_score_after_90` candidate facts in `mfq.research_observations`, with both owner groups, source URLs, collection timestamps and snapshot provenance. The 12 OpenLigaDB results without an OpenFootball score were not promoted. The dedicated Supabase `openligadb_match_staging` table is append-only and access-restricted, but remains empty pending a future raw-row loader.
- The API's current documentation recommends low-frequency access, central caching, `getlastchangedate` polling before refetching changed matchdays, and exponential backoff for 429/5xx. This pilot is a one-off historical-season request; do not turn it into per-user or frequent polling. For any future active-season sync, implement per-matchday change polling and a centrally shared cache first.
- API semantics reference: https://api.openligadb.de/index.html. Full-time result semantics (`After90Minutes`) were added as the stable meaning field; `resultTypeID` must not be used as a substitute for this field.
- Source limitations remain: community-entered records, no editorial review, no immutable public historical snapshots, and no guarantee of completeness or accuracy. ODbL 1.0 attribution and share-alike obligations must be respected if redistributing a modified database.


## OpenLigaDB × OpenFootball Bundesliga 2025/26 reconciliation (2026-12-05)

- A one-request OpenLigaDB pull returned **306 finished Bundesliga fixtures** for season 2025/26. The source payload was preserved in the private GitHub Actions staging artifact (run `47446218488`, artifact `15900745218`, 7-day retention at the time of creation); SHA-256: `abc7e9ca7be460232aa9a83905e6fd6d23b8151f778671a610523316e9e54876`.
- The same-season OpenFootball `2025-26/de.1.json` dataset contains 306 fixture identities, but only 294 fixtures have a full-time score. Reconciliation matched **306/306 fixture identities**, **294/294 available full-time scores**, with **zero score conflicts**, zero ambiguous identities and zero unmatched OpenLigaDB fixtures. Twelve OpenLigaDB results remain uncorroborated because OpenFootball has no score for those fixtures.
- OpenLigaDB and OpenFootball are mapped to separate upstream owner groups (`openligadb_project` and `openfootball_project`). OpenFootball documents a volunteer-maintained Football.TXT source process and points to official Bundesliga references; OpenLigaDB documents user-entered records and no editorial review. No shared upstream feed was identified in the reviewed project documentation. Keep this provenance rationale under review; if evidence of a shared upstream provider appears, collapse the owner groups and revoke affected verification.
- The 294 exact-overlap final scores were inserted into `mfq.research_observations` under `fact_type=final_score_after_90`, initially with two source observations per event. Under the current two-owner rule, the 294 exact overlaps meet the numerical corroboration threshold, subject to rights, event-identity, row-level provenance and freshness checks. Wikipedia is not needed to meet the threshold; its 29 candidate observations remain audit-only because their match rows cite Kicker and the source is disabled pending provenance and rights review. The remaining 12 OpenLigaDB-only results lack a second score source.
- An earlier audit snapshot reported 58 score-only team-event rows across 29 three-source candidates. That snapshot is superseded: after Wikipedia was disabled, the current live verified views were measured at zero rows. The pending final migration changes the view gate to two independent owners; rerun the live count after applying the complete migration chain. The score view must continue to emit score-only metadata and must not carry forward single-source stats as verified.
- Point-in-time guard remains strict: OpenLigaDB/OpenFootball observations were collected on 2026-12-04; the Wikipedia additional Wikipedia observations were timestamped 2026-12-04 23:50:32 UTC. These 29 facts are usable only for target dates strictly after that timestamp and must not be used for earlier backtests.
- **Freshness warning:** the 2025/26 season data ends on 2026-05-16. As of 2026-12-05, that is stale for current form. The participant-history builder now reports `history_stale` and `ready_for_prediction`; a sample can have 20 matches and still be blocked from prediction when the latest verified match is too old. The current 2026/27 season must be reconciled before using this pilot for live predictions.
- The API reader uses the two-owner score-only verified view. The 29 verified score facts are not prediction-ready for current form: their latest match is 2026-05-16, more than 120 days before the 2026-12-05 target. The participant-history builder reports stale history and blocks prediction readiness. These observations were collected on 2026-12-04 23:50:32 UTC and must not be used for backtests with earlier target dates. No xG, shots, lineups, player statistics or odds are verified.


## Current-season freshness follow-up

- The 2026/27 Bundesliga freshness pilot fetched one OpenLigaDB season snapshot: 306 fixtures, 100 completed and 206 scheduled. OpenFootball has 306 fixture identities but only 33 full-time scores, all 33 matching OpenLigaDB with zero score conflicts. OpenLigaDB has 66 other completed results without a second score source and one completed fixture identity unmatched; 33 scheduled fixtures also differ. OpenFootball's latest scored match is 2026-09-20 while OpenLigaDB has completed results through 2026-12-04. 33 2026/27 results meet the numerical two-owner count, but they are not promoted until the source-rights, row-level provenance and event-identity gates are confirmed. The 66 OpenLigaDB-only completed results remain unverified.

- The 2026/27 pilot is a one-off staging audit, not a recurring CI fetch. Its evidence is retained as a short-lived artifact; do not schedule repeated season-wide polling without a cache, source permission review and a new coverage decision.


## Tavily discovery candidate audit — 2026-12-05

The initial Tavily run produced 38 candidate rows across the eight directions and 34 distinct domain strings. These are discovery leads only, not verified providers or source assignments. Domain-only mapping created false matches for generic Wikipedia and GitHub domains; exact publisher, dataset and upstream/correction lineage must be established before any role assignment. The audit classifies the candidates under the one-Primary-plus-independent-QC-Control policy and leaves all sources unapproved: [TAVILY_CANDIDATE_ROLE_AUDIT_2026-12-05.md](TAVILY_CANDIDATE_ROLE_AUDIT_2026-12-05.md).
