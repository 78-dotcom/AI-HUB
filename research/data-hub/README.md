# MFQ Data Hub — universal sports ingestion

This module is the data discovery foundation for MFQ Quantum Lab. It is intentionally **sport-agnostic**: the first job is to scan, index and benchmark public sports data sources without copying or storing their datasets.

## Design

1. **Source registry** — `catalog.json` lists candidate APIs, bulk archives and discovery portals. Every source has a stable ID, sport tags, access mode and caveats.
2. **Raw-first ingestion** — keep the original row as JSON, plus source ID, dataset name, source file, sport tag, event date (when available), entity key and content hash. Never throw away provider-specific columns.
3. **Normalised layer later** — map source-specific records into common entities (sport, competition, season, event, team, athlete, participant, market, statistic). Preserve raw provenance.
4. **Quality gates** — schema validity, duplicate detection, timestamp/timezone checks, missingness, impossible values, source freshness and licence status.
5. **Leakage protection** — prediction features must be timestamped and captured strictly before event start. Post-event fields are outcomes only.
6. **Benchmarking** — test throughput and parsing against small, medium and large local files before connecting predictors.

## Run the read-only scanner

Uses only Python standard library; no API key or paid service is required. It reads public catalogue, repository, release and asset metadata only.

```bash
python research/data-hub/ingest.py init --db ./mfq-data/datahub.sqlite
python research/data-hub/ingest.py ingest --db ./mfq-data/datahub.sqlite --file ./datasets/sample.csv --source-id local_upload --sport football --dataset sample
python research/data-hub/ingest.py stats --db ./mfq-data/datahub.sqlite
```

Supported input formats:
- CSV and gzip-compressed CSV (`.csv`, `.csv.gz`)
- JSON Lines and gzip JSONL (`.jsonl`, `.ndjson`, optionally `.gz`)
- JSON arrays or a single JSON object (`.json`; loaded as one document)

CSV/JSONL are streamed in batches. The JSON array mode is intended for small/medium files; convert very large arrays to JSONL first. Raw payloads are stored as compact JSON in SQLite. For very large multi-terabyte archives, use this loader for validation/sampling and move the raw lake to a dedicated object store/warehouse with persistent storage; a free Render web-service filesystem is ephemeral and is not a permanent data lake.

## First-wave sources

See [catalog.json](./catalog.json). Best initial bulk test set:
- NFL play-by-play: nflverse
- Cricket ball-by-ball: Cricsheet
- Football event data: StatsBomb Open Data
- NHL shot-level: MoneyPuck (non-commercial restrictions apply)
- ATP/WTA match history: Jeff Sackmann repositories
- Olympic multi-sport athlete-event archive
- OpenPowerlifting CSV

These deliberately cover flat CSV, compressed archives, nested JSON and event-level data. SportsDataverse is the first broad warehouse target: it currently advertises 1,262M+ rows and 29 open-source packages spanning college/pro football, basketball, hockey, soccer, baseball and softball. Use its R/Python/Node loaders rather than trying to scrape individual sites. Its underlying feeds still have different licences and terms. After ingestion benchmarks, expand through SCORE and other open-data indexes.

## Rights and reliability

“Free to download” is not the same as “public domain”, “commercially reusable”, or “unlimited API access”. Check the upstream terms for each dataset, preserve attribution, store licence metadata, respect robots/rate limits, and do not redistribute restricted source files. Sources marked experimental or discovery are not approved production feeds.

## Current limitations

- No automatic internet crawler or arbitrary-URL fetch endpoint is exposed. This avoids SSRF, accidental overload and unreviewed scraping.
- This is a read-only source discovery and metadata scanner, not a live-score API or a prediction model. It does not yet query every provider's data API; those read-only adapters will be added source by source.
- No dataset storage is used. Only source metadata is returned to the console; source records are neither downloaded nor copied.


## Free-scale storage reality (important)

- Render Free web services have an **ephemeral filesystem**: SQLite files and downloaded archives disappear on restart, spin-down or redeploy. Free services also cannot attach persistent disks. Do not treat the Lab service as a permanent data lake.
- Hugging Face Hub provides best-effort public storage, not an unlimited guaranteed free bucket; its documentation explicitly asks users needing substantial storage to upgrade or seek a grant.
- Cloudflare R2 currently includes 10 GB-month of Standard storage and free request allowances; storage beyond that is billed. It is not unlimited free storage.
- Therefore the no-cost-first architecture is **federated / upstream-first**: keep large raw archives at their original public hosts, stream or download only the required partitions for each experiment, and persist compact validated features/results. Do not mirror entire datasets unless their licence allows it and storage is available.
- For durable multi-GB/TB storage, a genuinely unlimited free option cannot be promised. We can still benchmark very large public datasets by processing them in batches from their upstream releases, subject to provider bandwidth/rate limits and Render's free outbound-traffic restrictions.
