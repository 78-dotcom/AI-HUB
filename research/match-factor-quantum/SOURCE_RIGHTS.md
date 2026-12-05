# Match-Factor source-rights clearance

This is a mandatory gate separate from source ownership, source reliability and
the two-owner corroboration threshold. A source may be technically public,
enabled in the registry, or owned by an official league and still be ineligible
for a particular use.

## Required scopes for the prediction pipeline

A source is eligible for the Match-Factor prediction views only when its latest
explicit rights review is **approved** and includes every scope below:

- `collection` — the planned retrieval method and frequency are permitted.
- `storage` — retaining the fields and snapshots in the project is permitted.
- `model_training` — using the data to train or update models is permitted.
- `prediction_generation` — using the data to calculate forecasts is permitted.
- `public_output` — publishing derived prediction outputs is permitted.
- `commercial_use` — the intended commercial context is permitted.

`redistribution` is tracked separately and is not required by the prediction
views; raw provider data must not be redistributed unless that scope is also
explicitly approved.

An approval for only some scopes is valid review metadata but does not make the
source eligible for the prediction pipeline. Missing review records are
`unreviewed`, not approved. No source is auto-approved by migration or by its
`enabled` flag.

## Evidence required for each decision

Each append-only review record contains:

- source ID;
- decision: `approved`, `restricted` or `rejected`;
- exact permitted-use scope list;
- timezone-aware review timestamp;
- reviewer identity;
- direct HTTPS terms, licence or written-permission evidence URL;
- concise review notes describing covered dataset/fields, collection method,
  storage, derived use, public output and commercial context.

A URL or a public webpage is evidence to inspect, not proof by itself that the
specific project use is lawful. If the terms are ambiguous, conflicting,
outdated, prohibit the use, or do not cover the actual fields and collection
method, do not approve the source. Seek written permission or use another
provider. Do not infer permission from free access, robots.txt, API availability,
a CC0 label on unrelated material, or an upstream aggregator's claims.

## Database enforcement

Migration
`20261205241000_mfq_enforce_structured_source_rights_gate.sql` creates
`mfq.source_rights_reviews` as an append-only, RLS-enabled, service-role-only
review log. A later review supersedes earlier reviews; historical decisions
remain intact. `mfq.source_rights_current` exposes the latest decision for
audit, while `mfq.prediction_eligible_sources` contains only enabled sources
with a mapped upstream owner and all six required scopes.

The verified facts, participant-history and score-history views join
`prediction_eligible_sources`. The two-independent-owner threshold and all
existing identity/value agreement checks remain in force. A source cannot
qualify merely because another source agrees with it.

The migration is pending in the feature branch and has **not** been applied to
live Supabase. Until it is applied and every required source receives an
individual, evidence-backed review, the live database is not rights-gated by
this new mechanism and the prediction pipeline remains blocked.

## Offline audit registry

The offline `source_audit.py` command requires a separate rights JSON file in
addition to the source-owner registry:

```json
{
  "Example Provider": {
    "status": "approved",
    "scopes": [
      "collection",
      "storage",
      "model_training",
      "prediction_generation",
      "public_output",
      "commercial_use"
    ],
    "reviewed_at_utc": "2026-12-05T12:00:00Z",
    "reviewed_by": "reviewer identity",
    "basis_url": "https://provider.example/terms"
  }
}
```

The example is a schema illustration, not a real approval. The rights registry
must be independently reviewed; the tool validates its structure and required
scopes but cannot determine legal entitlement. Missing records or scopes are
excluded from corroboration.

Run:

```bash
python research/match-factor-quantum/source_audit.py \
  --csv observations.csv \
  --registry source_ownership.json \
  --rights-registry source_rights.json \
  --output audit.json
```
