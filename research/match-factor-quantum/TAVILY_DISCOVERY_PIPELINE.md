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

- Every authenticated public Match-Factor discovery request runs one Tavily search for each of the eight fixed directions. The public endpoint does not expose partial direction selection.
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

Send a JSON body with optional `max_results` and `search_depth`; defaults are five results per direction and Tavily advanced search. The endpoint always searches all eight directions and returns per-direction found/inserted/duplicate/error counts.

The collector makes exactly eight Tavily search attempts per public run, with concurrency limited to two. American football is one direction and its query explicitly searches NFL and NCAA material. The per-direction outcomes are returned to the caller; the candidate ledger stores only returned candidate rows, so empty/error outcomes are not reconstructable from that ledger alone. Query set version `open-license-and-rights-v2` prioritizes open-license/commercial-use alternatives while retaining official-domain terms checks (including NBA.com). No scheduled job is enabled by this change.
