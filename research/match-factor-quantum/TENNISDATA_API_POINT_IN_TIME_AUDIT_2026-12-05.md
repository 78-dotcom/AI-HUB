# TennisData.App API point-in-time qualification — 2026-12-05

## Scope

Technical supplement to SOURCE_LINEAGE_AUDIT_2026-12-05.md. Public API documentation was reviewed for historical reproducibility and as-of behavior. No account, API key, free credits, trial or paid access was activated.

## What the public API documentation establishes

- The commercial API exposes ATP and WTA circuits, match lists, match identity, bookmaker odds, match statistics, point-by-point, odds movements, player statistics, rankings and H2H.
- Match statistics are post-match data; pre-match bookmaker odds are updated a few times per hour; scores update on a separate schedule.
- The API returns the latest available data. Repeated requests do not force a refresh or change the source update frequency.
- Player-stat reports expose a saved report generation timestamp and report window boundaries. Player profiles may expose source_updated_at.
- The API documentation says ordinary paginated lists can change between calls; page contents are read on each request, while cached totals can lag. It recommends deduplicating by local_id.
- The Terms say data can be missing, delayed, incomplete or corrected after initial publication; complete coverage is not guaranteed.
- The service relies on external data providers, but the public documentation reviewed does not name those providers or map them to specific tour/event/field.

## What is not established

- A historical as-of query that returns exactly the value available at an arbitrary pre-match cutoff.
- An immutable version history or a complete record of every prior correction.
- Whether source_updated_at is preserved historically for every endpoint/field, rather than describing the latest source state.
- Exact upstream data licensor and correction path by ATP, WTA, Challenger, WTA 125, ITF or tournament.
- Whether upstream providers authorize independent QC disclosure and retained audit copies.

## Match-Factor disposition

**Do not use current API responses as historical pre-match snapshots.** A generated_at timestamp on a saved report is not, by itself, proof that all underlying source fields are point-in-time correct for a prior prediction cutoff.

Before qualification:
1. Request a written field/event-level upstream rights and source schedule.
2. Obtain an API sample contractually permitted for evaluation, without activating access until authorized.
3. Test whether historical odds, match statistics, player reports and corrections expose stable event-time and availability-time semantics.
4. Verify whether immutable revisions or provider-side snapshots can be queried and retained.
5. Obtain explicit permission for independent QC comparisons and audit retention.
6. If historical as-of reconstruction is unavailable, restrict the feed to prospective collection with our own timestamped immutable snapshots; do not backfill pre-match states from current values.

Sources:
- https://tennisdata.app/tennis-api/docs/
- https://tennisdata.app/terms/
- https://tennisdata.app/tennis-api/
