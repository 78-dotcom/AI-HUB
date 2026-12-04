# Two-independent-source verification standard

## Mandatory threshold

Every factual observation used in a Match-Factor feature, model input, prediction,
or historical evaluation must be corroborated by **at least two independent
upstream source owners**. Multiple websites or APIs do not necessarily count as independent sources
when they repackage, mirror, license, or otherwise derive the same underlying
feed. Source aliases controlled by one owner count once.

## Fact-level audit

The audit key is `(event_key, fact_key)`. Examples:

- `NBA:2026-12-01:TEAM-A:TEAM-B / final_score.home`
- `NHL:2026-12-01:GAME-123 / starting_goalie.home`
- `TENNIS:2026-12-01:PLAYER-A:PLAYER-B / surface`
- `FOOTBALL:2026-12-01:FIXTURE-123 / home_xg`

Each observation must retain the exact source name, source URL, value and
timezone-aware UTC retrieval timestamp. The ownership registry maps source
names/aliases to their ultimate provider or publisher group. Registry entries
must be reviewed against provider ownership and upstream-data provenance;
do not infer independence from different domain names or branding.

## Outcomes

- `verified_2plus`: at least two distinct registered owner groups agree.
- `unverified`: fewer than two distinct owner groups corroborate the fact.
- `conflict`: sources disagree, or one owner group supplies conflicting values.

No majority-vote override is permitted. A conflict requires manual investigation
and new evidence. A missing second independent source is not a pass. Unverified/conflicting
facts must not feed model features, backtests, or published picks.

## Tool

`research/match-factor-quantum/source_audit.py` audits a CSV of observations
against a separately reviewed JSON ownership registry. It is an audit utility;
it does not scrape providers, grant data rights, or make an unreviewed source
independent. The ingestion and history pipeline must consume only facts whose
audit status is `verified_2plus` before the project can claim full enforcement.

CSV columns:
`event_key,fact_key,fact_value,source_name,source_url,retrieved_at_utc`

The registry is a JSON object mapping exact source names to owner-group IDs.
Aliases from one publisher must map to the same owner-group ID.

Run:
`python research/match-factor-quantum/source_audit.py --csv observations.csv --registry source_ownership.json --output audit.json`

Exit code 0 means every audited fact passed. Exit code 2 means at least one fact
is unverified or conflicting. Unknown source names and malformed provenance
are rejected rather than silently accepted.

## Current database baseline (2026-12-05)

The current Supabase `mfq.entity_match_history` audit found no match with two
independent source-owner groups. Existing match groups are one-source records, except
459 NHL matches with two source IDs from the same upstream owner group. These legacy `cross_checked` labels do
not satisfy the new two-source rule and must not be interpreted as verified
under this standard. No existing records are promoted automatically.

## Database enforcement foundation (2026-12-05)

Supabase migrations `20261204213723_mfq_three_independent_source_registry_and_verified_views.sql`,
`20261204213808_mfq_lock_three_source_registry_and_verified_views.sql` and
`20261204214027_mfq_map_confirmed_official_source_owner_groups.sql` and
`20261204214332_mfq_map_additional_official_source_owners.sql` and
`20261204214458_mfq_add_canonical_fact_keys_for_three_source_audit.sql`
create `mfq.source_owner_registry`, adds nullable
`mfq.research_sources.upstream_owner_id`, and exposes two fail-closed views:

- `mfq.verified_research_facts`: requires at least two distinct reviewed
  upstream owner IDs and exact agreement on the fact value.
- `mfq.verified_entity_match_history`: requires at least two distinct
  reviewed owner IDs and agreement on sport, competition, season, date, participant identity,
  opponent, result, score, stats and lineup context. Any identity or metadata
  conflict blocks the row.

Twenty of the 89 currently registered sources have been mapped to reviewed
owner groups across 13 reviewed organizations. Sportsleader endpoint and release archive share one owner; NBA.com Stats,
recaps and injury report share the NBA owner; NHL.com Stats and NHL EDGE share
the NHL owner; KHL.ru and the KHL Webcaster API share the KHL owner; MLB Stats
and Statcast share the MLB owner; ATP, WTA and ITF each have separate official
tour/federation owners; NCAA, CFP, NFL and UEFA are mapped to their respective
official organizations; FIVB VIS and Volleyball World share the FIVB owner. The other 69 source records remain unmapped until
ownership/upstream provenance is reviewed. Unknown ownership cannot pass either
view. The live views currently return zero eligible rows. A further guard requires
explicit canonical event/fact keys (`canonical_event_key` + `canonical_fact_key`)
for research observations and canonical event/entity keys for match history;
none of the 562 observations or 32,778 history rows has those keys yet. This
prevents similar snapshot labels or provider-specific IDs from being mistaken
for the same underlying fact.

This is a database verification foundation, not yet end-to-end enforcement:
application ingestion, feature construction, prediction and backtest reads must
be switched to these views (or an equivalent verified-fact API) before any
existing row can be used as verified. The migration does not grant data rights,
activate feeds, or promote legacy rows.
