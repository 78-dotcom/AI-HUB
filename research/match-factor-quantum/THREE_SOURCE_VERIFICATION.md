# Three-independent-source verification standard

## Mandatory threshold

Every individual fact used by a Match-Factor feature, model input, prediction,
backtest or published pick must be corroborated by **at least three genuinely
independent upstream source owners**.

Three URLs, APIs, source IDs, brands or mirrors do not automatically mean three
independent sources. Sources that repackage, mirror, license or derive from the
same underlying provider count as one owner group. Ownership and upstream
provenance must be reviewed and recorded before a source can count.

## Fact-level requirements

Each source observation must retain:
- canonical event identity and canonical fact identity;
- exact value and fact type;
- source name and direct source URL;
- reviewed upstream owner group;
- timezone-aware UTC collection timestamp;
- original payload/snapshot provenance where available.

All three or more independent owners must agree on the same canonical fact,
event identity and relevant metadata. Any disagreement, ambiguous identity,
missing provenance, stale source snapshot or unresolved conflict blocks
verification. There is no majority-vote override.

## Audit outcomes

- `verified_3plus`: at least three distinct reviewed upstream owner groups
  agree on the exact fact and all required identity fields.
- `unverified`: fewer than three independent owner groups corroborate it.
- `conflict`: source values or identity metadata disagree.

The audit utility must not permit a configured minimum below three. Missing or
unreviewed sources fail closed.

## Database and application enforcement

The Supabase views `mfq.verified_research_facts`,
`mfq.verified_entity_match_history`, and `mfq.verified_score_history` require
at least three distinct enabled `upstream_owner_id` values. The server-only
`public.mfq_verified_history` RPC reads the three-owner score view; its
execution remains restricted to `service_role`. The Python adapter and
participant-history builder independently reject rows with fewer than three
distinct owners and fewer than three distinct source names.

Verified views remain private to the server role. No raw-table, SQLite,
unverified, or legacy fallback is permitted. Every participant needs a separate
last-20 sample; a partial sample remains incomplete and cannot be silently
filled from unverified data. Event time and collection time must both be
strictly before the target event date.

## OpenLigaDB / OpenFootball pilot

OpenLigaDB and OpenFootball are currently two reviewed owner groups. Their
294 exact-score overlaps are useful candidate corroborations, but **two sources
do not satisfy the required threshold of three**. The 294 facts and the 588
derived team-event rows are therefore excluded from all verified views after
migration `20261204234014_mfq_require_three_independent_source_owners`.

A third genuinely independent source must independently support the same
match identity and full-time score before any of these facts can qualify.
A league or club result page may be evaluated as a candidate, but it counts
only after its ownership, provenance, reuse of upstream feeds, rights and
exact match-level evidence are reviewed. Do not assume a third website is
independent based on its domain or branding.

## Current verified baseline

After applying the three-owner gate:
- verified research facts: **0**;
- verified participant-history rows: **0**;
- verified score-history rows: **0**.

This is the correct fail-closed result for the currently available evidence.
The pilot data is retained as candidate evidence; it is not deleted or
misrepresented as verified. No live betting, model input or historical
backtest may use it until three independent owners corroborate each fact.

## Rights and provenance

Data access does not imply a licence for automated collection, storage,
training, betting-related analysis, redistribution or commercial use. Each
source requires a separate rights review for the actual intended use.
A source with unclear terms, missing row-level provenance, or a prohibited use
must remain disabled regardless of how many other sources agree.

## Tool

Run:
`python research/match-factor-quantum/source_audit.py --csv observations.csv --registry source_ownership.json --output audit.json`

CSV columns:
`event_key,fact_key,fact_value,source_name,source_url,retrieved_at_utc`

The JSON registry maps exact source names to reviewed owner-group IDs. Aliases
under one publisher must map to the same owner-group ID. Exit code 0 means every
audited fact passed the three-owner gate. Exit code 2 means at least one fact
is unverified or conflicting. Unknown source names and malformed provenance
are rejected.


## Third-source review for Bundesliga 2025/26 (2026-12-05)

The search for a lawful, independently attributable third match-results source
did not produce a source that can currently be promoted:

- **TheSportsDB** has API terms that permit monetized projects using API data,
  but its own contribution guide says records come from individual users,
  scripts and commercial imports; its schedule importers are not always
  reliable, and users may fill missing scores by searching Google. The API
  does not expose row-level upstream provenance for each result. It is a
  candidate for a quality comparison only, not a third independent owner.
  Terms: https://api.thesportsdb.com/docs_terms_of_use.php
  Contribution guide: https://www.thesportsdb.com/contribute_guide
- **Football-Data.co.uk** publishes Bundesliga CSV results, but its fair-use
  policy limits free use to private individuals and academic research and
  explicitly excludes commercial or AI data-training products. It cannot be
  used as the third source for this monetized/public project without separate
  written permission or an appropriate licence.
  https://www.football-data.co.uk/contact.php
- **FBref / Sports Reference** publishes match schedules and scores, but its
  terms restrict automated access and building competing databases; it also
  prohibits using its content for AI model training. Sports Reference states
  that much of its data comes from third-party providers, without a public
  row-level source chain. It is not approved for automated ingestion.
  Terms: https://static.fbref.com/termsofuse.html
  Data-provider update: https://www.sports-reference.com/blog/2026/01/fbref-stathead-data-update/
- **Bundesliga.com / DFL** is an official results reference, but DFL states
  that it holds the exclusive right to collect and jointly market official
  match data. Bundesliga.com expressly reserves text-and-data-mining rights
  and prohibits automated bots from accessing, analysing or downloading its
  content. Do not scrape it or treat it as an approved automated feed without
  permission and a compatible licence.
  DFL rules: https://media.dfl.de/sites/2/2026/03/Individualvermarktungsrichtlinie-ab-2025-2026-2026-03-04-Stand.pdf
  Bundesliga terms: https://www.bundesliga.com/en/bundesliga/info/terms-of-use-services
- **RSSSF Germany 2025/26** provides a season summary and final league table,
  not a complete per-match Bundesliga results list. It can be used for
  aggregate sanity checks, not to corroborate each of the 294 match scores.
  https://www.rsssf.org/tablesd/duit2026.html

Therefore the 294 OpenLigaDB/OpenFootball overlaps remain two-owner candidate
facts. No third-source ingestion, promotion or backtest is authorized until a
provider supplies match-level provenance and terms compatible with the
project's actual use.
