# MFQ Data Hub — read-only sports source discovery

This module discovers public sports data sources without creating a local dataset warehouse.

## Operating policy

- **No bulk downloads, mirroring, SQLite ingestion, or persistent copies of raw sports records.**
- The current scanner reads only public catalogue, repository, release and asset metadata.
- Actual record access will be implemented as source-specific read-only adapters. Where an adapter is needed, it should request only the required records or byte ranges, parse transiently in memory, and discard raw payloads after analysis.
- A metadata scan is not the same as reading the underlying match records. Some hosts do not support efficient remote partial reads; those sources will be marked accordingly rather than silently downloading entire archives.
- Respect source-specific terms, licences, attribution, rate limits and commercial-use restrictions. Free access does not mean unlimited access or commercial redistribution rights.

## Current scanner

Run locally with:

```bash
python research/data-hub/scan_sources.py
```

The isolated MFQ Quantum Lab exposes the same metadata scan at:

```
GET /api/data-sources/scan
```

The scanner currently checks a bounded set of public GitHub repositories and SportsDataverse ecosystem metadata. It reports repository freshness, licence identifiers, release asset names/sizes and public download counts. It does **not** download release assets or inspect raw sports rows.

## First-wave sources

The catalogue includes multi-sport discovery and data sources, including SportsDataverse, SportScore, SCORE, nflverse, Cricsheet, StatsBomb Open Data, football-data.co.uk, NHL public endpoints, NBA Stats wrappers, ATP/WTA historical results, OpenPowerlifting, Jolpica F1 and others.

SportsDataverse is a high-priority candidate: its current public site describes a large open-data warehouse and packages spanning several sports. Coverage and pipeline health differ by league and must be checked at source. Some data providers have failing or stale automated workflows, so the scanner must expose freshness and errors rather than assume availability.

## Next implementation phase

1. Add read-only adapters for sources with documented JSON APIs first.
2. Add HTTP HEAD/range capability checks for public archives; do not fetch full files just to inspect them.
3. For supported sources, request only a bounded time window or partition and parse in RAM.
4. Record only compact metadata, feature summaries and benchmark results; do not retain raw provider payloads.
5. Add explicit per-source quota, licence, freshness and failure reporting.

## Limits

There is no universal free, unlimited, all-sports data feed. APIs impose quotas, archives have varying licences, and some sources restrict commercial use. The project will use free public access where permitted and will not bypass access controls or rate limits.
