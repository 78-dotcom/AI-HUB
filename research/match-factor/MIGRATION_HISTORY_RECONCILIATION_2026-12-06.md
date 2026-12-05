# Production migration-history reconciliation — 2026-12-06

## Scope and safety

Read-only audit of Supabase project `qklegntwetagsgdctrlr`, GitHub `main`, PR #58 branch `mfq/event-time-assignment-read-gate`, `ai-hub-migration-bridge`, `feature/user-accounts-postgres-foundation`, `feat/ai-intelligence-foundation-2026-11`, `feat/ai-brain-reality-marketplace-2026-11`, and `feature/interface-foundation`. The three missing AI HUB migration filenames were also checked in repository path history and PR search; no authoritative SQL bodies were found.

- Production ledger: 43 applied versions; latest `20261205155933`.
- PR #58 branch: 64 checked-in migration files.
- No Production migration, repair, deployment, data write, or merge was performed.
- PR #58 remains Draft and targets PR #52's branch, not `main`.

## Exact Production-only versions

These 10 Production ledger versions are not present in the PR #58 migration directory:

| Production version | Ledger name | Reconciliation finding |
|---|---|---|
| `20261203011919` | `ai_hub_initial_schema` | AI HUB migration; SQL source not recoverable from current `main`, PR #58, or the inspected migration bridge branch. Production objects remain present. Do not fabricate a replacement. |
| `20261203015902` | `ai_hub_temporary_migration_staging` | AI HUB migration; SQL source not recoverable from the inspected repository refs. Production staging objects remain present. Do not replay or recreate without authoritative SQL. |
| `20261204131916` | `lock_server_only_tables_and_index_usage_conversation` | AI HUB security migration; SQL source not recoverable from inspected repository refs. Read-only inspection shows RLS enabled and no policies on `public.ai_hub_migration_auth`, `public.ai_hub_migration_runs`, `public.ai_hub_migration_stage`, and `public.conversations`; table grants observed for those objects are postgres-only except `service_role` has CRUD privileges on `public.conversations`. This is a current-state snapshot, not proof of the missing migration's exact contents. |
| `20261204233106` | `mfq_verified_score_history_rpc` | Functionally superseded by branch migration `20261205234000_mfq_verified_score_history_rpc.sql`, followed by later history/view gate migrations. Do not replay the older version. |
| `20261204234407` | `mfq_reassert_three_owner_verified_views` | Superseded by the branch's later explicit two-owner policy/view definitions, notably `20261205235500_mfq_reassert_two_owner_verified_views.sql`. |
| `20261204234826` | `mfq_restore_two_independent_owner_gate` | Superseded by the later two-owner view definitions and subsequent assignment/QC read gates in PR #58. |
| `20261204234918` | `mfq_register_wikipedia_bundesliga_candidate` | Legacy candidate registration is not part of the current branch's approved ingestion path. Current Production row for the Borussia Mönchengladbach Wikipedia candidate is disabled. Branch retains retired migration slots `20261205240000` and `20261205240500`; do not re-enable or ingest Wikipedia. |
| `20261204235032` | `mfq_enable_wikipedia_bmg_three_owner_pilot` | Superseded/retired: current Production Wikipedia candidate is disabled; branch explicitly retains retired no-op migration slots and no pilot approval. |
| `20261205153950` | `mfq_tavily_discovery_staging` | Version differs from branch's `20261205250000_mfq_tavily_discovery_staging.sql`. Read-only Production inspection confirms the same table columns/defaults, CHECK/PK/UNIQUE constraints, two secondary indexes, append-only trigger/function, RLS enabled, no policies, and `service_role` SELECT/INSERT grants. This is strong structural equivalence; migration source/hash equivalence cannot be proven from the Supabase ledger alone. |
| `20261205155933` | `mfq_align_verified_views_two_owner_threshold` | Superseded by the branch's later explicit two-owner view definitions, including `20261205235500`, followed by Primary/Control and event-time read gates. |

## Tavily staging verification details

Production currently has `mfq.tavily_discovery_candidates` with:
- 14 expected columns, matching the branch migration definition;
- the same direction/provider/URL/length/hash/search-score checks, primary key and unique dedupe key;
- indexes on `(direction, discovered_at_utc DESC)` and `source_domain`;
- `trg_mfq_tavily_discovery_append_only` calling `mfq.reject_tavily_discovery_mutation()`;
- RLS enabled, no policies, and only `service_role` SELECT/INSERT grants among application roles.

The old Production version and new branch version must not both be applied to Production as independent schema changes. The newer branch migration is a forward-compatible checked-in representation for clean replay; the existing Production object is already present.

## AI HUB migration source gap — unresolved blocker

The exact SQL for the three AI HUB Production-only migrations is not available in the inspected `main`, PR #58, or `ai-hub-migration-bridge` refs. A migration ledger records version/name, not the original SQL body or checksum. Therefore:
- do not create empty/no-op files under the old versions merely to make the ledger look aligned;
- do not reconstruct SQL from current schema guesses;
- do not use `migration repair` to mark versions applied/reverted;
- recover the authoritative migration files or a trusted source-control/backup copy, then compare their effects with the current Production catalog before deciding whether a baseline/bridge migration is required.

## Decision

- The seven MFQ-only version gaps are accounted for by later branch definitions or explicitly retired behavior; they are not to be blindly copied.
- Tavily has been structurally reconciled; version/hash provenance remains unavailable from the Supabase ledger.
- The three AI HUB migration bodies remain unreconciled and are a hard stop for any claim that the full repository migration history matches Production.
- Keep PR #58 Draft. Do not merge or deploy this migration chain to Production until the three authoritative AI HUB SQL sources are recovered and the complete dependency chain is revalidated against a clean database.
