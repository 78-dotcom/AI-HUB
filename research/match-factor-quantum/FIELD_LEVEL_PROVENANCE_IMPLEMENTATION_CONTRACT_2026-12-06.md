# Field-level provenance and immutable ingestion contract

Status: Draft engineering contract, 2026-12-06.

This proposal is intentionally separate from the pending Primary + Control migration chain. It does not apply SQL, write to Supabase, assign providers, approve rights, import data, or enable betting. Its purpose is to define the minimum safe contract before an implementation migration is authored.

## Implementation status — 2026-12-06

- Draft migration `20261206140000_mfq_field_lineage_evidence.sql` adds append-only per-field evidence for `event_fact`, with exact Primary/Control observations, assignments and DB-computed value hashes.
- Draft migration `20261206150000_mfq_verified_field_lineage_rpc.sql` adds a service-role-only, as-of RPC for `event_fact` only.
- Participant-history evidence is deliberately excluded from this table. The legacy `entity_match_history` has `UNIQUE (sport, match_id, entity_type, entity_name)`, so a second Control history row for the same event/entity cannot be inserted. The parent row's single `source_id` also cannot prove mixed-owner nested fields.
- The Python adapter consumes the RPC's actual return schema and rejects missing, duplicate, stale, rights-ineligible, same-owner, or non-event-fact evidence.
- This is still a Draft CI-only implementation. No Production migrations, source promotions, rights approvals, historical backfills, or ingestion have been performed.
- A schema review found that the earlier dual-history-row design was structurally impossible under the existing event/entity unique constraint. The implementation migration and pgTAP now explicitly limit this evidence table to event facts; no participant-history support is claimed.
- Next implementation gate: add immutable, source-homogeneous ingest-batch manifests and a participant field-evidence pair table. Primary and Control values must be stored as separate role-tagged field records tied to the same canonical history row, not as duplicate `entity_match_history` rows. The new RPC must return Primary field values only and require exactly one valid independent Control pair for each requested field. Prove a mixed-owner fixture where one metric passes and an adjacent metric is blocked.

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

Add append-only participant field evidence linked by FK to the canonical `entity_match_history.history_id`. Store separate role-tagged Primary and Control field records (or an equivalently enforced pair) against that same canonical history row. Do not require a second `entity_match_history` row: the existing event/entity unique constraint forbids it.

Required columns:

- `lineage_id uuid PK`, `history_id uuid FK`, `ingest_batch_id uuid FK`, `evidence_role` (`primary` or `control`), and a stable pair key;
- `field_path text`: canonical JSON Pointer, e.g. `/stats/shots_for`, `/lineup_context/starting_goalie`;
- `field_group text` and `metric_key text`: controlled taxonomy used by role assignments and model contracts;
- `source_id uuid`, `upstream_owner_id uuid`, `assignment_id uuid`, `qc_audit_id uuid`: actual publisher and exact role/QC assignment, not adapter;
- `source_event_id text`, `source_url text`;
- `source_published_at_utc timestamptz NULL`, `source_updated_at_utc timestamptz NULL`;
- `observed_at_utc timestamptz`, `ingested_at_utc timestamptz` (server-assigned);
- `value_sha256 char(64)`: hash of the canonical serialized field value, not the whole parent JSON;
- `rights_review_id bigint`.

Each Primary/Control pair must share `(history_id, field_path, pair_key, qc_audit_id)` while having different evidence roles, source IDs and upstream owners. Keep competing candidates append-only; the verified RPC blocks zero or multiple valid pairs instead of silently choosing one. The returned model value always comes from the Primary record; Control is QC evidence only.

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

## 7. Acceptance gates before any migration is applied

1. Review exact existing table definitions and constraints against this contract.
2. Author a forward-only migration plus SQL integration tests on an isolated Supabase branch or disposable test database; never Production.
3. Run repository unit tests, SQL migration tests, security checks/advisors and CI.
4. Verify that new tables are not exposed to client roles and that append-only/RLS permissions match the contract.
5. Demonstrate a mixed-owner fixture where one field passes and another is blocked.
6. Recover or explicitly quarantine the Sportsleader importer batch; do not create inferred owner mappings.
7. Obtain explicit human rights decisions for each actual provider and use scope before any source can become Primary or Control.
8. Keep all PRs Draft and live betting disabled until source rights, real coverage, calibration, walk-forward backtests and paper-trading gates pass.

## 8. Current scope and safety boundary

This document is a design proposal only. No Supabase migration was applied, no Production row or schema was changed, no provider was approved or assigned, no raw payload was ingested, and no deployment was triggered.
