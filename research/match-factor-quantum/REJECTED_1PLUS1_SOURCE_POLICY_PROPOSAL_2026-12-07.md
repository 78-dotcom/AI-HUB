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

The unapplied migrations `20261207110000_mfq_global_exact_1plus1_source_policy.sql` and `20261207111500_mfq_drop_legacy_three_source_alias.sql` were removed from the active migration directory because they would have reverted the required policy and removed the three-source view.

The applied forward migration `20261207093816_mfq_final_three_owner_enforcement_20261207.sql` is the authoritative database policy. The later rights lockdown is `20261207094617_mfq_disable_unlicensed_sources_20261207.sql`.

This document is retained only to explain why the earlier proposal was rejected.
