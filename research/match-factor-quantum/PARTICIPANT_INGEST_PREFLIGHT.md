# Participant-history Primary/Control ingest preflight

## Purpose

`participant_ingest_preflight.py` is a **dry-run-only** source-payload validator. It checks that two source payloads independently contain the same requested participant-history fields, even when the providers use different JSON structures.

It does not connect to Supabase, call external APIs, create source assignments, approve rights, insert manifests, write evidence, or enable model use.

## Checks performed

- One of the eight Match-Factor directions, with NFL and NCAA Football represented as separate competition codes within the American-football direction.
- Canonical history, event and participant identity metadata.
- Distinct Primary and Control source IDs, upstream owners, role assignments and rights-review IDs.
- HTTPS source locators, non-empty source event/participant IDs and timezone-aware publisher timestamps.
- Unique, non-root RFC 6901 feature paths; per-source payload pointers may differ.
- Exact JSON-value agreement across Primary and Control, with JSONB-like numeric semantics and strict boolean/number distinction.
- Exact SHA-256 digests of the raw input payload bytes.

The sanitized report contains hashes, metadata, checked paths and value types only. Source locators are reduced to publisher origins: URL paths, query strings and fragments are omitted because they may contain signed links or access tokens. It does not contain raw payloads or Control field values. Duplicate JSON object keys are rejected rather than silently resolved using the last occurrence.

## Example manifest

The following is a shape example only. Replace every placeholder with identifiers and timestamps returned by the approved source registry and QC process.

```json
{
  "sport": "NBA",
  "competition": "NBA",
  "history_id": "20000000-0000-0000-0000-000000000001",
  "qc_audit_id": "70000000-0000-0000-0000-000000000001",
  "canonical_event_key": "mfq:v1:event:...",
  "canonical_entity_key": "mfq:v1:entity:...",
  "as_of_utc": "2026-12-04T10:00:00Z",
  "primary": {
    "source_id": "50000000-0000-0000-0000-000000000001",
    "upstream_owner_id": "60000000-0000-0000-0000-000000000001",
    "assignment_id": "40000000-0000-0000-0000-000000000001",
    "rights_review_id": 101,
    "source_url": "https://primary.example/match/1",
    "source_event_id": "primary-event-id",
    "source_participant_id": "primary-participant-id",
    "source_published_at_utc": "2026-12-01T10:00:00Z",
    "source_updated_at_utc": "2026-12-01T10:05:00Z",
    "field_pointers": {
      "/stats/shots_for": "/statistics/shots_for"
    }
  },
  "control": {
    "source_id": "50000000-0000-0000-0000-000000000002",
    "upstream_owner_id": "60000000-0000-0000-0000-000000000002",
    "assignment_id": "40000000-0000-0000-0000-000000000002",
    "rights_review_id": 102,
    "source_url": "https://control.example/game/1",
    "source_event_id": "control-event-id",
    "source_participant_id": "control-participant-id",
    "source_published_at_utc": "2026-12-01T10:00:00Z",
    "source_updated_at_utc": "2026-12-01T10:06:00Z",
    "field_pointers": {
      "/stats/shots_for": "/boxscore/shots"
    }
  }
}
```

A separate UTF-8 JSON file contains the canonical feature paths, for example:

```json
[
  "/stats/shots_for",
  "/stats/shots_against",
  "/result",
  "/score",
  "/opponent_name"
]
```

## Run

```bash
python research/match-factor-quantum/participant_ingest_preflight.py \
  --primary-payload primary.json \
  --control-payload control.json \
  --manifest manifest.json \
  --field-paths field_paths.json
```

The command prints a sanitized report with `write_performed: false` and `model_eligible: false`.

## Important boundary

A successful preflight is **not** database acceptance. It does not prove that the source IDs, upstream owners, role assignments, rights reviews or QC audit exist or remain valid. The Supabase insert/read triggers must recheck those facts against the live registry and exact as-of cutoff. Database-side PostgreSQL JSONB canonicalization remains authoritative for field-value hashes.

No actual source payload has been ingested by this tool. Do not add a writer or enable production ingestion until source rights and the explicit approval gate are satisfied.
