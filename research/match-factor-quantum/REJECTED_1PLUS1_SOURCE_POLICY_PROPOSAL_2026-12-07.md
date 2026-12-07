# Rejected proposal: 1+1 source policy

**Status: REJECTED. Audit record only. Do not implement or restore this proposal.**

A previous draft proposed replacing the three-independent-owner requirement with exactly one primary source plus one independent control source. That proposal conflicts with the user's latest explicit requirement and is not the active Match-Factor policy.

## Active policy

- Factual match history, verified scores, event facts and settlements require **three genuinely independent upstream owners**.
- Mirrors, aliases, republishers and providers using the same upstream database count as one owner.
- All three sources must be enabled, rights-cleared for the intended commercial/automated use, rights-reviewed, owner-mapped, host-matched, point-in-time valid and in exact agreement on required event/entity/result fields.
- Odds snapshots may use one bookmaker quote source; odds are market observations, not factual corroboration.
- Prediction archival remains disabled until calibration and market-specific backtests are independently audited and approved.
- If three independent owners are unavailable, the row remains raw/unverified and cannot enter verified last-20 features or betting predictions.

## Migration safety

The migrations `20261207100047_mfq_global_exact_1plus1_source_policy.sql` and `20261207100459_mfq_drop_legacy_three_source_alias.sql` were applied to production and temporarily reverted the required policy. Their original SQL has been removed from the active branch and replaced by inert no-op history markers. The forward reconciliation migration `20261207101556_mfq_archive_three_owner_policy_reconcile_20261207.sql` recreated the three-source views and restored the archive/read RPCs. The rights lockdown remains `20261207094617_mfq_disable_unlicensed_sources_20261207.sql`.

This document is retained only to explain why the earlier proposal was rejected.
