# Field-level provenance schema gap — 2026-12-06

## Executive finding

The proposed Primary + Control assignment model is directionally correct, but it does not by itself solve the Sportsleader legacy-lineage problem. Production's current participant-history table stores one `source_id` for an entire row while storing multiple performance values in `stats jsonb` and context in `lineup_context jsonb`. The source registry stores one `upstream_owner_id` per source record. The proposed assignment and QC tables scope roles by sport, competition and broad `field_group`, not by individual statistic or JSON field.

This is safe only when every field in a participant-history row has the same upstream owner and the row's source record accurately identifies that owner. The Sportsleader source record does not meet that condition: it is a mixed distribution/adapter label, its owner is null, and its rows span several upstream datasets.

**No Production change is recommended in this note.** This is a schema-design review for the pending Draft migration chain.

## 1. Production schema evidence

Read-only inspection of `information_schema.columns` confirms:

### `mfq.entity_match_history`

The relevant columns are:

- `source_id uuid`
- `source_url text`
- `collected_at_utc timestamptz`
- `stats jsonb`
- `lineup_context jsonb`
- `opponent_strength jsonb`
- `notes text`
- canonical event/entity keys

There is no dedicated per-stat source owner, source event ID, source-published timestamp, source-updated/correction timestamp, raw-payload hash or raw-response reference on this table.

### `mfq.research_sources`

The source registry has one `upstream_owner_id uuid` per `source_id`. It cannot directly express that one umbrella source record contains ESPN game logs, official NHL API lineup/goalie facts, MLB Stats API transactions, NBA official injury reports and NWS weather fields.

### `mfq.research_observations`

This table is better normalized for provenance because each observation row has one `source_id`, `source_url`, `observed_at_utc`, `valid_for_utc`, and one canonical fact key. It still lacks a source payload hash and explicit source-published/source-corrected timestamps.

## 2. Pending Primary + Control migration review

The Draft PR #52 schema defines:

- `source_quality_audits`: one Primary source, one Control source, two upstream-owner IDs and a broad `field_group`;
- `source_role_assignments`: one `source_id` and one `upstream_owner_id` per assignment, scoped by sport, competition, field group, role and validity interval.

The later Draft read-gate migrations enforce these assignments on verified reads. This is a strong fail-closed control, but the unit of provenance remains the source row / field group.

It does **not** make a mixed `stats jsonb` object independently attributable at each key. If one participant row combines metrics from multiple upstream owners, a single `source_id` and one Primary assignment could incorrectly confer provenance on all metrics in that object.

## 3. Required ingestion invariant

Before any participant-history row is eligible for verified reads, ingestion must prove:

1. All model-relevant fields in that row have the same upstream owner; or
2. The row is split into source-homogeneous records, each with its own `source_id`; or
3. A field-level provenance child record explicitly identifies the owner and evidence for each metric / JSON path.

A broad provider or adapter name is never an acceptable substitute for this invariant.

For the Sportsleader batch, do not set its current source record's `upstream_owner_id` to ESPN as a blanket repair. That would be wrong for any fields sourced from official NHL API, MLB Stats API, NBA official reports, NWS or Daily Faceoff. First classify each row and field family from the import manifest, then split/re-key only where the evidence supports it.

## 4. Recommended minimal path

### Option A — source-homogeneous rows (preferred if proven)

Keep the existing history table and Primary + Control schema if the ingestion contract guarantees one upstream owner per participant-history row.

- Create separate `research_sources` records for each actual upstream dataset/owner and distribution path.
- Preserve the original MCP/export adapter in a separate `retrieval_adapter` or `distribution_path` field rather than treating it as the data owner.
- Assign `source_id` on each row to the verified upstream-specific source record.
- Keep source URL, import timestamp and a payload/file checksum in an immutable import manifest.
- Reject any row whose owner cannot be established.

This path requires evidence that every row's `stats` and `lineup_context` values share one owner.

### Option B — mixed-source rows (required if Option A cannot be proven)

Add an append-only child lineage table keyed to `history_id` and a stable JSON path / metric key. Each lineage record should carry:

- upstream `source_id` and `upstream_owner_id`;
- metric key / JSON pointer and field group;
- source event ID and source URL;
- source-published, source-updated/corrected and Match-Factor observed timestamps (nullable only when the source does not expose them);
- raw-response or immutable file SHA-256 and a storage reference;
- rights-review reference and import-run/commit identity.

The verified-read gate must then require complete, non-conflicting lineage for every model feature selected from the participant row. Missing lineage blocks only the affected metric/field group; it must not be silently inherited from the row's generic source label.

## 5. QC design consequence

Control audits should be scoped to the same metric/field group and event-time window that the Primary feature uses. The QC audit must compare the exact metric definition, units, entity identity, event identity and correction state. A Control observation may not be used as a model feature.

For any composite participant row, a QC pass on one field group must not validate unrelated fields in the same `stats` JSON object. The application and database must carry the QC scope down to the actual metric selection.

## 6. Decision

- Keep PR #52 / #58 / #60 Draft until the field-provenance invariant is explicitly documented and tested.
- Do not apply migrations to Production as part of this audit.
- Do not map the Sportsleader MCP umbrella source to ESPN or assign Primary/Control roles.
- Recover the 2026-12-04 import manifest first. If it proves one owner per row, Option A is the smallest change. If it does not, design Option B before any historical reclassification.
- Add tests proving that an unproven field cannot become a verified feature merely because another field in the same row passed QC.

## References

- Production schema: read-only `information_schema.columns` query on project `qklegntwetagsgdctrlr`.
- PR #52 Primary + Control QC schema: https://github.com/78-dotcom/AI-HUB/pull/52
- PR #58 event-time read gate: https://github.com/78-dotcom/AI-HUB/pull/58
- PR #60 UTC-day assignment and matching-Control constraints: https://github.com/78-dotcom/AI-HUB/pull/60
- Sportsleader provenance trace: [SPORTSLEADER_PROVENANCE_TRACE_2026-12-06.md](SPORTSLEADER_PROVENANCE_TRACE_2026-12-06.md)

## Audit boundary

No Production rows, schema, source mappings, rights reviews, source assignments or deployments were changed. This document proposes no automatic source promotion.
