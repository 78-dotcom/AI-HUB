# Field-level provenance and immutable ingestion contract

Status: Draft engineering contract, 2026-12-06.

This document records the Draft implementation and its acceptance boundaries. All migrations remain CI-only: no Production SQL, provider assignment, rights approval, historical backfill, ingestion, or betting enablement has been performed.

## Implementation status — 2026-12-06

- Draft migration `20261206140000_mfq_field_lineage_evidence.sql` adds append-only per-field evidence for `event_fact`, with exact Primary/Control observations, assignments and DB-computed value hashes.
- Draft migration `20261206150000_mfq_verified_field_lineage_rpc.sql` adds a service-role-only, as-of RPC for `event_fact` only.
- Participant-history evidence is deliberately excluded from this table. The legacy `entity_match_history` has `UNIQUE (sport, match_id, entity_type, entity_name)`, so a second Control history row for the same event/entity cannot be inserted. The parent row's single `source_id` also cannot prove mixed-owner nested fields.
- The Python adapters consume the RPC return schemas and reject missing, duplicate, stale, rights-ineligible, same-owner, malformed-pointer, mismatched-value, and wrong-path evidence.
- `verified_history.build_verified_participant_histories()` independently requires a validated Primary/Control pair for every sport-specific model statistic in every historical row. Complete parent-row stats and parent-level QC alone cannot make a participant prediction-ready.
- This is still a Draft CI-only implementation. No Production migrations, source promotions, rights approvals, historical backfills, or ingestion have been performed.
- A schema review found that the earlier dual-history-row design was structurally impossible under the existing event/entity unique constraint. The implementation migration and pgTAP now explicitly limit this evidence table to event facts; no participant-history support is claimed.
- Draft migration `20261206160000_mfq_participant_field_lineage.sql` now adds source-homogeneous Primary/Control batch manifests tied to the same canonical history row, plus atomic per-field evidence pairs. The parent history row is not duplicated and its single `source_id` is not used to infer field ownership.
- Draft migration `20261206161000_mfq_verified_participant_field_lineage_rpc.sql` adds a service-role-only as-of RPC for one canonical history row.
- Draft migration `20261206162000_mfq_verified_participant_history_fields_rpc.sql` adds a bounded bulk reader: at most 20 recent rows per requested participant, and a row is returned only when every requested field has exactly one valid pair.
- Control field values are compared and SHA-256 hashed inside PostgreSQL, then discarded before persistence; only the Control digest remains. This avoids assuming Control storage rights while retaining evidence of exact agreement.
- `participant_field_provenance.py`, `verified_data.load_verified_participant_field_lineage()` and `verified_data.load_verified_participant_history_rows()` validate the returned field-level contract. The prediction history loader now calls the bulk RPC and reconstructs model statistics only from Primary field values; it never uses the parent JSON or a raw/SQLite fallback.
- `verified_history.build_verified_participant_histories()` independently requires exact field evidence for result, score, opponent and every sport-specific required model statistic. Parent-row provenance alone cannot make a row prediction-ready.
- A seeded mixed-owner pgTAP fixture now creates one canonical parent history row, two separate feature paths, and four actual publishers. It proves one field pair can pass while a mismatching adjacent field is rejected and a request for the missing adjacent pair fails closed. The fixture runs in a transaction and rolls back; no source-specific batch has been ingested.
- Latest Python/repository/quantum CI passed after the per-field readiness hardening. The matching isolated Supabase migration replay and pgTAP runs are in progress; no SQL pass is claimed until both finish.

## 1. Why the existing gate is insufficient

The participant-history row in `mfq.entity_match_history` has one `source_id`, while model inputs can be nested under `stats`, `lineup_context`, and `opponent_strength` JSON objects. The source registry maps one upstream owner to a source record. A distribution adapter such as Sportsleader MCP can deliver values originating from several upstream publishers.

The pending Primary + Control gate is scoped by sport, competition and broad field group. It cannot prove that each nested metric came from the owner named by the parent row. A QC pass for one metric must never confer provenance on unrelated metrics in the same JSON object.

**Required invariant:** every feature value admitted to a verified read must have an explicit, immutable lineage record for its exact field path, or be contained in a source-homogeneous row whose single-owner property is proven and enforced at ingestion. The current Sportsleader batch has not met either condition.

## 2. Proposed storage model

### 2.1 Immutable ingestion batch manifest

Add an append-only `mfq.ingest_batches` ledger. One row represents one import/retrieval batch, not one source owner. Minimum fields:

| Field | Purpose |
|---|---|
| `ingest_batch_id uuid PK` | Stable batch identity |
| `importer_repository`, `importer_commit_sha` | Exact importer code provenance |
| `workflow_run_id`, `workflow_run_url` | Reproducible automation execution |
| `retrieval_adapter`, `adapter_version`, `tool_name` | Technical retrieval path; explicitly not the upstream owner |
| `source_id`, `upstream_owner_id` | Actual upstream publisher/dataset, only when established |
| `source_url`, `source_event_or_export_id` | Exact source/export locator |
| `source_published_at_utc`, `source_updated_at_utc` | Publisher-side chronology, nullable only if unavailable |
| `retrieved_at_utc` | Server-assigned retrieval time |
| `raw_payload_sha256` | SHA-256 of exact retained response/file bytes |
| `raw_payload_uri` | Immutable storage reference, only if retention is rights-approved |
| `rights_review_id` | Rights decision covering the actual source and intended use |
| `batch_status` | `pending`, `accepted`, or `quarantined`; never a rights approval |

The adapter is metadata only. It must not be inserted as a source owner or promoted to Primary merely because it performed the retrieval.

### 2.2 Participant field lineage

Implemented in Draft migration `20261206160000_mfq_participant_field_lineage.sql`.

- `mfq.participant_history_ingest_batches` is source-homogeneous: each manifest references one canonical history row, its exact canonical event/entity keys, one source-specific participant ID, one actual source and upstream owner, one role assignment, one rights review, one source event/export ID, one payload digest, retrieval adapter/version, importer commit and workflow run metadata. Retrieval/creation timestamps are assigned by the database. The adapter is never treated as the publisher.
- `mfq.participant_history_field_evidence` stores one atomic Primary/Control pair for a single normalized feature path. Both batch FKs point to the same canonical history row, but they point to separate source-specific manifests and assignments. The existing unique constraint on `entity_match_history` remains unchanged.
- The pair records the Primary field value, both source-specific payload pointers, exact feature path, both batch IDs and the exact QC audit. `field_group` is constrained to equal the canonical feature path, so assignments and QC cannot be borrowed from a broad `participant_history` group. The Control value is transient: the insert trigger compares it to the Primary value, computes both PostgreSQL JSONB-text SHA-256 digests, and clears the Control value before storage. Only the Control digest remains.
- Competing pairs are append-only. The verified RPC does not silently select one: every requested field must have exactly one valid pair at the requested as-of cutoff.
- Primary rights require collection, storage, model training, prediction generation, public output and commercial use. Control requires collection and quality validation; raw Control payload values are not retained.
- Source/owner, assignment role/scope/event-time, rights review, exact-path QC audit, latest QC, quarantine, publisher timestamps, retrieval time and as-of constraints are enforced at insert and rechecked at read. Role-assignment creation, rights-review creation, QC audit check/creation, and quarantine event creation timestamps are server-stamped to prevent caller backdating.
- The raw payload SHA-256 is recorded as importer-supplied evidence; because raw payload bytes are not retained, the database does not claim to recompute or independently verify that raw-byte digest. The Primary field-value digest and transient Control digest are database-computed.

The Primary field value is the only value returned to model code. A passing pair for `/stats/shots_for` does not validate `/stats/goalie_save_pct`. No second parent history row is created.

### 2.3 Event-fact lineage

Add a separate append-only `mfq.research_observation_field_lineage` linked by FK to `research_observations.observation_id`. It carries the same source, owner, timestamp, hash, batch and rights-review metadata, plus a fixed field key for the observation value. Keeping a real FK is preferable to a polymorphic `record_type/record_id` pair that cannot enforce referential integrity.

Event-fact observations already have one `fact_value` per row, so this table may be populated from the observation itself at ingestion; it still binds the fact to an immutable batch payload and explicit owner evidence.

## 3. Database enforcement

Implementation must be forward-only and must not edit historical migrations.

1. Enable RLS on all new tables. Revoke all access from `PUBLIC`, `anon`, and `authenticated`; grant only the minimum `service_role` SELECT/INSERT required by the server-side importer. Do not expose the tables through the public Data API.
2. Add BEFORE INSERT validation that the `source_id` exists, is mapped to the submitted `upstream_owner_id`, and the referenced rights review belongs to that source. Require an approved rights review with the scopes appropriate to this role: Primary feature ingestion requires collection, storage, model training, prediction generation, public output and commercial use; Control-only evidence requires collection and quality validation. No migration or trigger may create a rights approval.
3. Validate that the batch manifest and child lineage agree on source, owner, source URL, timestamps and rights-review ID. Reject a child row if the batch owner is unknown or conflicts. If a batch contains multiple upstream owners, store separate batch/source segments or explicit child lineage; never assign one blanket owner to the whole adapter batch.
4. Force `ingested_at_utc` and `retrieved_at_utc` from database time. Caller-provided timestamps cannot backdate evidence.
5. Reject UPDATE and DELETE on manifests and lineage. Corrections append a superseding batch/lineage record with a reason; the old record remains auditable.
6. Verify `value_sha256` against the canonical value at ingestion. Define one canonical JSON serialization implementation and test cross-language stability before production rollout.
7. Prevent duplicate active lineage for the same history record and field path unless a documented conflict state is being represented.

## 4. Verified-read contract

The verified participant read must not return the entire `stats` or `lineup_context` object as a trusted feature bundle solely because the parent row passed the existing broad `participant_history` QC audit.

For every requested feature path:

1. Require exactly one resolved Primary/Control field-evidence pair for that history ID and field path; do not infer Control by joining a second parent history row.
2. Require the lineage source/owner to match an active Primary assignment for the exact sport, competition, field group and event-time window.
3. Require the lineage's rights review to be current and approved for every use required by the model.
4. Require the source-quality audit to cover that exact field group and event-time interval, with a different upstream owner for Control.
5. Require the latest applicable audit, not an older passing audit; warning/fail/expired or unresolved material discrepancy blocks the affected scope.
6. Require source timestamps and collection time to be strictly available at the prediction cutoff. A later correction or QC audit cannot leak into a historical backtest.
7. Require the hash of the selected value to match the hash recorded in the lineage row.
8. Return the Primary field value and its per-field provenance (lineage ID, source ID, owner ID, batch ID, timestamps and QC audit ID); retain Control only as corroboration evidence.

A pass for `/stats/shots_for` does not validate `/stats/goalie_save_pct`. A Control check for a field group does not turn the Control value into a model feature.

For rows without complete field lineage, verified readers must omit/block the affected feature. If the sport-specific model contract requires that feature, the participant history is not prediction-ready. No fallback to raw JSON, legacy `source_id`, SQLite, or an adapter's inferred owner is allowed.

## 5. Migration and compatibility strategy

- Do not backfill Sportsleader lineage by guessing from source URLs, note text, the MCP tool name, or the umbrella source record.
- Keep existing history and observation rows intact. Missing lineage means `unproven_legacy`, not a successful Primary record.
- Do not blanket-map Sportsleader MCP or Data Releases to ESPN, NHL.com, MLB Stats API, CBS, or any other publisher.
- Do not make an all-or-nothing verified-view change until callers have moved to field-aware projections. The transition should first add the manifest/lineage tables and a new field-aware RPC/view; then update Python readers and model contracts; only then retire broad JSON feature exposure.
- Keep the existing source-level Primary + Control gate as a separate necessary control, but it is not sufficient for mixed-source rows.
- The 2026-12-04 batch remains quarantined/unresolved until the original importer manifest or equivalent byte-level provenance is recovered.

## 6. Required automated tests

### Batch and lineage integrity
- Missing batch, missing source owner, owner/source mismatch, rights-review/source mismatch, or unapproved rights scope rejects insertion.
- Adapter name cannot satisfy `source_id` or `upstream_owner_id`.
- A multi-owner batch cannot be represented as one owner without per-field lineage.
- Source URL, event ID, source timestamps, retrieval timestamp and payload checksum survive a round trip.
- Caller-supplied future/backdated ingestion timestamps are overwritten by database time.
- UPDATE and DELETE fail; a superseding record can be appended.

### Field isolation
- A valid lineage and QC audit for `/stats/shots_for` does not validate `/stats/goalie_save_pct`.
- A Control check for one field group cannot validate another field group.
- A missing or hash-mismatched field lineage blocks that feature.
- Two conflicting Primary lineage candidates block until explicitly resolved.
- A row with mixed owners is accepted only when every requested feature has its own lineage and owner mapping.

### Time and quality
- QC recorded after kickoff cannot qualify the historical event.
- Source publication/update/retrieval timestamps after the cutoff block the affected feature.
- A later warning/fail supersedes an earlier pass; no fallback to the old pass.
- A same-owner mirror/wrapper cannot qualify as Control.
- A Control observation is never returned as a model feature.
- Expired rights or QC blocks the affected scope.

### Legacy quarantine and application integration
- Legacy rows without lineage never appear in field-aware verified feature results.
- The existing 20-match participant-history requirement remains intact; missing required field provenance makes the sample incomplete/not ready.
- Tests cover NHL goalie confirmation as an event-specific fact, and do not infer a future starter from historical participation.
- Existing score-only paths remain separate and cannot satisfy participant-stat requirements.

## 7. Current release boundary and next engineering gate

The bulk read path is now implemented in Draft migrations and Python, but it is not deployed to Production and no source-specific field batches have been ingested:

1. The legacy whole-row participant-history RPC remains fail-closed in `verified_data.load_verified_history()`.
2. `mfq_verified_participant_history_fields` returns at most 20 recent rows per requested participant and includes a row only when every requested field has exactly one valid pair at the requested as-of cutoff.
3. The Python adapter reconstructs `result`, `score`, `opponent_name`, `stats` and optional nested features only from Primary values in the field-evidence RPC response. It rejects missing, duplicate, extra, malformed or mismatched evidence.
4. `verified_history.load_verified_participant_histories()` now uses the bulk RPC. The history builder independently revalidates every required field path before setting `model_ready`; parent-row JSON cannot bypass it.
5. The production prediction gate and verified backtest remain blocked until the Draft migration chain is reviewed and deployed with approval, and qualifying source-specific manifests/evidence exist. Production was not changed.

**Next task:** complete CI and review the bulk RPC; then build the rights-cleared source-specific importer that produces homogeneous Primary/Control manifests and exact field pairs. Begin with a bounded non-production fixture. Do not promote sources, approve rights or ingest Production data without explicit authorization.

## 8. Acceptance gates before any migration is applied

1. Review exact existing table definitions and constraints against this contract.
2. Author a forward-only migration plus SQL integration tests on an isolated Supabase branch or disposable test database; never Production.
3. Run repository unit tests, SQL migration tests, security checks/advisors and CI.
4. Verify that new tables are not exposed to client roles and that append-only/RLS permissions match the contract.
5. Demonstrate a mixed-owner fixture where one field passes and another is blocked.
6. Recover or explicitly quarantine the Sportsleader importer batch; do not create inferred owner mappings.
7. Obtain explicit human rights decisions for each actual provider and use scope before any source can become Primary or Control.
8. Keep all PRs Draft and live betting disabled until source rights, real coverage, calibration, walk-forward backtests and paper-trading gates pass.

## 9. Current scope and safety boundary

This document is a design proposal only. No Supabase migration was applied, no Production row or schema was changed, no provider was approved or assigned, no raw payload was ingested, and no deployment was triggered.
