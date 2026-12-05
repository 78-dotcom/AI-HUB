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

## Current source triage

The feature branch includes a follow-up migration that records explicit
`restricted` decisions and disables three sources whose published terms do
not cover the planned Match-Factor use:

- **NBA Official Injury Report, NBA.com Game Recaps and NBA.com Stats** — NBA.com
  Terms of Use restrict NBA Statistics to legitimate news reporting or private
  non-commercial use and expressly prohibit use in gambling activity, commercial
  products and regularly updated statistics databases without express consent.
- **LiveScores Football Results Archive** — published terms restrict the service
  to domestic/private use and prohibit commercial reuse without a licence and
  data mining/automated extraction.
- **football-data.co.uk** — its fair-use notice limits the free files to private
  individual personal betting or academic research and excludes commercial and
  AI data-training projects. No permission is assumed.
- **TennisMyLife Match Database** — its public terms restrict use to personal,
  educational and non-commercial research; commercial model training,
  validation and monetized predictions require prior written permission.
- **Volleyball API Free Results Feed** — its terms prohibit bulk downloads to
  rebuild its database or build a competing product. That does not fit the
  current persistent-history/model-training pipeline.

These sources are disabled and their restricted decisions are recorded in the
append-only review log when the pending migration chain is applied. The reviewer
field explicitly marks these as conservative AI-assisted triage with human
sign-off pending; they are precautionary blocks, not a legal opinion. They remain
audit/reference only until an authorized reviewer resolves the restrictions.

**OpenLigaDB — strong approval candidate, but not yet approved in the project registry.**
Its official data-license page states ODbL 1.0 and explicitly permits commercial
use, including paid products. Public attribution is required. Share-alike applies
if a modified database is publicly redistributed; the provider's FAQ says
internal storage alone does not trigger share-alike and that models, parameters
and forecasts calculated from the data are the application's own work. The
license does not cover club logos, crests or externally hosted icons. The English
license page is a courtesy translation; the German version is authoritative.
The separate API terms currently allow free, unauthenticated access (the API Swagger states no API key or registration and a 60-requests/minute/IP ceiling, which is not a target rate), but require
conservative retrieval: use `getlastchangedate` for cheap polling, fetch full
data only after changes, cache responses, use exponential backoff for 429/5xx,
send a meaningful User-Agent, and keep live polling to at most one request every
30–60 seconds per league (much less often outside live matches). The API Swagger
currently states 60 requests/minute/IP, but that ceiling is not a target rate.
OpenLigaDB says results are user-entered, not imported from third-party
databases, with no editorial review, no accuracy warranty and no public
immutable change history. Its API terms also warn against using the feed where
an incorrect entry could cause harm; applying that clause to betting-related
analysis requires explicit human review, so this source remains unapproved. Our importer stores raw payloads and capture timestamps, does not fetch logos,
now sends a contact-bearing User-Agent and retries 429/5xx responses with
exponential backoff. It remains a one-off historical-season importer, not a
scheduled live poll. Any future recurring/incremental sync must use
`getlastchangedate`, cache responses and maintain per-league request pacing.
Collection remains blocked until the six-scope rights review is recorded. Sources: [ODbL license](https://www.openligadb.de/en/license),
[API terms](https://www.openligadb.de/en/terms-of-use),
[API Swagger](https://api.openligadb.de/index.html).

**OpenFootball — CC0 candidate, but row-level provenance remains to be reviewed.**
The official repositories state that their data and scripts are dedicated to
the public domain under CC0-1.0. The `football.json` README says its generated
JSON is built from upstream Football.TXT datasets in the country repositories;
those generated JSON files and their Football.TXT source repositories are one
OpenFootball owner group, not independent sources. CC0 permits commercial use
to the extent the affirmer holds the relevant rights; the exact provenance of
individual Bundesliga records still needs review. Sources:
[football.json README](https://github.com/openfootball/football.json),
[Germany dataset](https://github.com/openfootball/deutschland),
[CC0 license](https://github.com/openfootball/football.json/blob/master/LICENSE.md).

**Football pair and owner independence.** OpenLigaDB states that its match data
is entered by its own registered users and that it imports nothing from
third-party databases. OpenFootball maintains its own Football.TXT contribution
repositories. This supports treating OpenLigaDB and OpenFootball as distinct
upstream owner groups, while still requiring exact event matching and
row-level provenance checks; it does not make two OpenFootball mirrors or
generated files separate owners. The existing 294 exact 2025/26 score overlaps
and 33 exact 2026/27 overlaps remain candidate-only until the individual source
rights reviews and event-identity checks are completed. Do not seed an
`approved` review automatically: an authorized human reviewer must record the
six scopes and attribution/rate-limit implementation decision.

KHL.ru and KHL Webcaster map to the same owner and no unrestricted bulk-reuse
licence has been confirmed. They remain unapproved.

## Rights-review queue by sport

The live source registry currently maps 21 source records to 15 upstream-owner
groups. These mappings are not rights approvals. The first review queue is:

| Direction | Mapped source groups | Current blocker |
|---|---|---|
| Football | OpenFootball; OpenLigaDB | OpenFootball's CC0 declaration needs upstream Football.TXT provenance review; OpenLigaDB needs ODbL attribution/share-alike and API fair-use implementation review. |
| Tennis | ATP Tour; WTA; ITF | Separate official owners exist, but collection, retention, model use and commercial prediction scopes have not been approved. Match-level coverage also varies. |
| KHL | KHL.ru and KHL Webcaster | Both map to the same owner group; they are not independent corroboration. No unrestricted bulk-reuse licence is recorded. |
| NHL | NHL.com Stats and NHL EDGE | Both map to the same owner group; they are not independent corroboration. Automated collection permission remains unresolved. |
| MLB | MLB Official Stats and Baseball Savant | Both map to the same owner group; they are not independent corroboration. Rights for automated collection and commercial prediction use remain unreviewed. |
| Volleyball | FIVB VIS and Volleyball World | Both map to the same owner group; they are not independent corroboration. Public-field access and intended use require review. |
| NBA | NBA-owned sources | Disabled for Match-Factor betting analysis; no eligible alternative owner group is currently mapped. |
| NFL / NCAA | NFL official source; NCAA.com / CFP sources | Different owner groups exist, but coverage is not equivalent: CFP rankings are not a second game-stat/results feed. Source-use rights and second-owner match coverage remain incomplete. |

Priority is to review the two football source licences and actual row-level
provenance, then identify genuinely independent licensed match-data providers
for NHL, NBA, KHL, tennis, volleyball, MLB and American football. Do not treat
multiple brands under one owner as separate sources and do not seek a third
owner.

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

## Ingestion enforcement

The local ingestion paths also fail closed. Normalized CSV imports require an
exact source name and a separate approved rights-registry record; self-declared
CSV flags such as `rights_for_betting=yes` are not sufficient. The
football-data.org adapter and OpenLigaDB season importer check the same
six-scope approval before making a network request or persisting data. The old
`FOOTBALL_DATA_USE_APPROVED` environment flag no longer grants access and
cannot bypass the registry. NHL automated collection remains hard-disabled
pending written permission.

## Legacy rows and retention gap (live audit, 2026-12-05)

A read-only count of the live raw tables found existing records from sources
that are now restricted or still lack a rights decision:

| Source | Research observations | Participant-history rows |
|---|---:|---:|
| LiveScores Football Results Archive | 0 | 42 |
| NBA Official Injury Report | 6 | 0 |
| NBA.com Stats | 5 | 44 |
| KHL Webcaster Keyless API | 22 | 813 |
| KHL.ru | 3 | 4 |
| OpenFootball Public Domain Results and Fixtures | 415 | 7,206 |
| OpenLigaDB Community Match Results | 294 | 0 |

No rows were found for football-data.co.uk, TennisMyLife or Volleyball API Free
Results Feed. NBA Game Recaps also had no rows.

The pending rights migration and BEFORE INSERT/UPDATE triggers do **not** delete
or rewrite these legacy records. The new verified views will exclude every
source without current approval, but raw rows remain in their original tables.
This is intentional: no destructive live cleanup was authorized. A separate
retention review must determine which legacy rows may lawfully remain stored,
which must be quarantined or deleted, and whether provider-specific retention
or attribution conditions apply. Until that review is completed, legacy
unreviewed/restricted rows are audit-only and must not be used for training,
prediction generation, publication or commercial output.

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
