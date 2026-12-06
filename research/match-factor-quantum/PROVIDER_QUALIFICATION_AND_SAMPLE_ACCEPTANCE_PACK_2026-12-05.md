# Provider qualification pack and sample acceptance protocol — 2026-12-05

## Status and boundary

Internal preparation only. This document is not sent to any provider and does not authorize outreach, account creation, trial activation, API keys, payment, download or ingestion.

Current branch: mfq/primary-control-source-gate. The eight-sport source readiness matrix remains the controlling status document.

## 1. Priority qualification sequence

Do not contact every candidate at once. Qualify only providers with the best combination of documented depth and potentially usable rights:

1. **SportsDataIO** — first commercial qualification target for NHL/NBA/MLB and selected NFL/CFB/football feeds. Its current public FAQ says commercial licences can cover storage, statistical/ML models, derived analytics and betting analytics/decision support. Post-termination retention is contract-specific. Its Vault product is positioned for historical research, backtesting and model training. Real-data validation is separate from its scrambled integration trial.
2. **CollegeFootballData (CFBD)** — NCAA football rights-capable candidate under published terms. Request endpoint-specific lineage, revision history, completeness and QC-disclosure clarification; terms alone do not approve data quality.
3. **MySportsFeeds (MSF)** — potential independently collected control for NHL/NBA/NFL/MLB. Public website terms are not a sufficient API commercial licence. Require a signed API schedule expressly covering commercial model use, betting decision-support, QC comparisons, raw evidence retention and revision history.
4. **TennisData.App / Sportradar** — qualify only after selecting exact tours and tiers. TennisData.App commercial-use terms do not resolve third-party rights or independent QC disclosure. Sportradar ATP/TDI restrictions require exact product/order-form review.
5. **Goalserve / Statorium / volleyball candidates / Opta** — do not spend time on further generic sales qualification until they can provide written rights and field-level provenance. Wyscout/Hudl remains excluded absent an express written exception to published AI/data restrictions.

## 2. Required written licence schedule

The agreement or binding order form must explicitly identify:

- Contracting legal entity and the Match-Factor product/service.
- Exact sports, competitions, seasons, endpoints, fields and delivery mode.
- Private storage, caching, backups and historical retention of raw API records.
- Statistical analysis, feature engineering, model training, validation, calibration, walk-forward backtesting and evaluation.
- Commercial derived predictions, ratings, analytics and user-facing outputs.
- Betting analytics, wagering decision-support and related commercial use.
- Whether internal employees/contractors and a separately contracted QC auditor may inspect the data.
- Permission to compare selected records with an independent control source and retain discrepancy evidence, hashes, timestamps and audit reports.
- Whether raw sample payloads may be disclosed to a separate QC provider; if not, what controlled audit mechanism is permitted.
- Post-termination retention of raw records, derived features, trained model parameters, audit evidence and backups; distinguish each category.
- Attribution wording/placement, permitted display, prohibited redistribution and user-facing limitations.
- Correction/revision obligations, service-level commitments, rate limits, outage policy, retention/deletion obligations and applicable licence version.
- Any third-party league, federation, player, image, likeness, betting or database rights not granted by the provider.

A generic statement that data is “for betting”, “commercial”, “AI-ready” or “from official sources” is not a substitute for this rights schedule.

## 3. Field-level provenance schedule

For each field and competition, require a machine-readable or signed table with:

| Required attribute | What must be disclosed |
|---|---|
| Field identity | Stable field name, definition, units, null semantics |
| Original observation | Who first records/observes it and how |
| Upstream owner | League, federation, venue crew, data vendor or rights-holder |
| Provider path | Direct collection, licensed feed, reseller, aggregator or exchange |
| Correction authority | Who may revise the field and who supplies the correction |
| Revision semantics | Insert/update/delete, old and new values, reason and timestamp |
| First-seen time | Provider observation/ingestion timestamp, not just event time |
| Event time | Actual event time and timezone/precision |
| Point-in-time support | Whether an as-of query or immutable revision log is available |
| QC permission | Whether independent audit and retention of evidence are permitted |

A provider must disclose shared upstreams and common correction feeds. If two vendors converge on the same official corrected value, that does not make their final values independent observations.

## 4. Real-data sample acceptance — no production ingest

A sample is requested only after the user authorizes provider interaction and the provider confirms the relevant licence scope in writing.

### Sample scope

- Start with one pilot competition per provider, not all eight sports.
- Provide at least 20 completed events for each selected team/player, strictly before a defined prediction cutoff.
- Include the exact model-critical fields for that sport and participant type.
- Include event IDs, participant IDs, competition/season, event timestamps, first-seen timestamps, last-updated timestamps, source metadata and all available revision/correction records.
- Include historical pre-match lineup/injury/starter/goalie/odds snapshots only if the provider claims they are historically reconstructible.
- Supply control-source records only within the independently licensed scope; an official final score does not prove independent QC for player-level fields.

### Automated acceptance checks

1. Event identity and participant mapping are stable and unambiguous.
2. The 20 events are the latest 20 completed matches before the cutoff, not an arbitrary sample.
3. No opponent, participant, competition or season pooling fills missing history.
4. Required fields have documented definitions, units and null semantics.
5. Duplicate, postponed, abandoned, rescheduled, walkover and retirement cases are represented correctly.
6. All pre-match features have a defensible timestamp earlier than the prediction cutoff.
7. Historical revisions are inspectable; if only the latest corrected value exists, mark the field as final-only with no point-in-time reconstruction.
8. Source lineage is disclosed for every audited field.
9. Control-source independence is established for the exact field and correction state.
10. Material discrepancies are quarantined; missing control coverage is not_checked, not pass.

### Required output states

- candidate_only — public claims/docs reviewed; no contractual approval.
- rights_blocked — licence does not expressly cover one or more required uses.
- lineage_unknown — upstream/collector/correction chain incomplete.
- pit_unavailable — historical as-of state cannot be reconstructed.
- sample_incomplete — fewer than 20 complete prior events or required fields missing.
- qc_incomplete — independent control unavailable, unauthorised, stale or undersampled.
- qualified_for_pilot — rights, lineage, PIT, 20-event sample and scoped QC all pass for named competition/fields only.
- production_approved — separate explicit human approval after pilot, calibration and walk-forward gates.

No automatic promotion from one state to the next.

## 5. Provider-specific clarification questions

### SportsDataIO

- Quote a narrowly scoped commercial pilot for NHL and NBA first, with Vault/historical access and exact box-score, play-by-play, lineup, injury, goalie/starting-player and odds feeds.
- Confirm in the order form: commercial model training/backtesting, betting analytics/decision-support, derived commercial outputs, raw-data retention after termination, QC comparison and audit evidence retention.
- Identify original collector/upstream and official correction path for every requested field in NHL/NBA; distinguish first-observed records from final league-corrected records.
- Demonstrate whether any historical endpoint preserves immutable revisions or pre-event as-of snapshots. Public historical guide limitations must be reflected in the quote/schedule.
- Provide real-data sample access after scope agreement. The public scrambled trial is useful only for parser/integration testing; it is not evidence of accuracy or historical coverage.

### MySportsFeeds

- Provide the actual API commercial licence, not only website Terms of Use.
- Confirm rights for internal commercial models, betting decision-support, long-term raw storage, QC comparisons with another licensed provider and retention of discrepancy evidence.
- For NHL/NBA, provide first-observed play records and all later edits/corrections with source, actor and timestamps.
- Identify which fields are initially entered by MSF staff/subscribers and which are later replaced or reconciled to league/official data.
- Supply feed-tier/field matrix: CORE is not sufficient for game-level player/team histories; specify STATS and DETAILS requirements.

### CollegeFootballData

- Identify upstream source/collector by endpoint and field, including scores, PBP, player/team box scores, rosters and game metadata.
- Supply immutable revision history or explain exactly which historical values are latest-corrected only.
- Confirm whether an independent QC auditor may inspect raw API records or whether a provider-controlled evidence protocol is required under published API key/data restrictions.
- Provide sample coverage by FBS competition and season; do not extrapolate FBS coverage to FCS or NFL.

### TennisData.App / Sportradar

- Split rights and data coverage by ATP, WTA, Challenger, WTA 125, ITF, Grand Slam, qualification rounds and doubles.
- Identify upstream licensors and original collectors per event/field.
- Confirm point-by-point and match-stat coverage for requested event rounds, plus retirement/walkover and post-match correction handling.
- Confirm historical as-of queries, immutable revisions, QC sharing and audit retention.
- For Sportradar ATP/TDI, identify whether the exact purchased product is subject to ATP addendum restrictions on third-party sharing, collation, retention and termination.

### Goalserve / Statorium / Volleyball feeds

- Require exact competition × season × field coverage, not a global sports/leagues count.
- Identify source owner and original collector for each field; disclose official league/federation feed dependencies and correction paths.
- Demonstrate historical lineups, player availability, starting goalie/pitcher, set/rally events and match-level player stats where claimed.
- Provide written rights for commercial model training/backtesting, betting decision-support, long-term storage and independent QC.
- For volleyball, distinguish schedule/score coverage from actual set-by-set, rally, lineup and player-stat depth.

### Opta / Stats Perform

- Request competition-by-competition coverage, event definitions, collection method, historical depth, correction history and point-in-time lineup/availability snapshots.
- Obtain express rights for Match-Factor commercial model training/backtesting, betting analytics/decision-support, internal raw retention and independent QC/audit evidence.
- Identify fields whose event/correction path is aligned with FIFA or another official distributor; exclude those fields from any claim of independent QC against that source.

## 6. Current evidence anchors

- SportsDataIO data rights FAQ: https://sportsdata.io/help/data-rights-and-licensing-questions
- SportsDataIO pricing/licence scope: https://sportsdata.io/pricing
- SportsDataIO access methods, scrambled trial vs real data and Vault: https://sportsdata.io/developers
- SportsDataIO historical archive limitations: https://sportsdata.io/help/historical-data-integration-guide
- MySportsFeeds website terms (not an API licence): https://www.mysportsfeeds.com/terms-use/
- MySportsFeeds feed tiers/pricing: https://www.mysportsfeeds.com/feed-pricing/
- CFBD terms: https://collegefootballdata.com/terms
- TennisData.App terms: https://tennisdata.app/terms/
- Sportradar ATP addendum: https://sportradar.com/official-atp-addendum/?lang=en-us

## 7. Release decision

Until the user explicitly authorizes external provider contact and the relevant provider supplies written answers and a real-data sample under permitted terms:

- no outreach or quote request;
- no registration, API key, free trial or paid subscription;
- no downloading or ingesting provider data;
- no source approval or backtest inclusion;
- no production migration, deployment or merge.

The next decision is narrowly scoped: whether to authorize provider contact and quote/sample requests for the listed qualification targets. This authorization would not authorize accepting terms, paying, subscribing, downloading, ingesting, or changing production systems; each remains a separate decision.
