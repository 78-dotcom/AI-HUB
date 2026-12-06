# Tavily discovery ingestion for Match-Factor

## Scope

The collector covers eight project directions:

1. NHL
2. NBA
3. KHL
4. Major football
5. Tennis
6. American football (one direction; NFL and NCAA are tracked as separate competition codes)
7. Volleyball
8. MLB

## Pipeline

- An authenticated Match-Factor API request runs one Tavily search per selected direction.
- The collector keeps HTTPS result URLs, title, Tavily snippet, published-date text and relevance score.
- Results are sent to the private `mfq-tavily-ingest` Supabase Edge Function.
- The Edge Function authenticates with the existing AI HUB database-bridge token and writes to the append-only `mfq.tavily_discovery_candidates` ledger.
- Duplicate URLs within a direction are ignored using a deterministic SHA-256 dedupe key.

## Strict eligibility boundary

Tavily is a discovery/search provider, not the underlying sports-data owner. Its ranking, snippets or AI answer do not establish that a result is authoritative, independent, licensed or historically complete.

A discovery candidate is **not**:
- a verified match result or statistical fact;
- an approved primary source or independent QC source;
- permission to collect, retain, train, predict, publish or commercially use the underlying data;
- eligible for model features, backtests or betting decisions.

Every candidate must be resolved to its actual publisher/upstream owner, rights-reviewed for the intended use, checked for point-in-time behavior and independently QC-qualified before any underlying sports fact is admitted to the verified corpus. No existing records or verified views are modified by this collector.

## API

Authenticated endpoint: `POST /api/search/mfq-discover`

Body is optional; defaults search all eight directions with five results per direction and Tavily advanced search. The endpoint returns per-direction found/inserted/duplicate/error counts.

The collector makes at most eight Tavily requests per run, with concurrency limited to two. American football is one direction and its query explicitly searches NFL and NCAA material. No scheduled job is enabled by this change.
