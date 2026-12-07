# Archived source-policy proposal — superseded on 2026-12-07

**Status: HISTORICAL ONLY. This document does not define the active Match-Factor policy.**

An earlier temporary policy draft required three independent upstream owners. That threshold was explicitly superseded by the user's confirmed global 1+1 rule on 2026-12-07.

## Active policy

- Applies to all eight directions: NHL, NBA, KHL, major football, tennis, American football (NFL + NCAA), volleyball and MLB.
- Every verified fact requires exactly one primary source plus exactly one independent control source.
- Exactly two source records from exactly two distinct upstream owners and owner-registry keys.
- A third source is neither required nor counted.
- Mirrors, aliases and multiple feeds from the same upstream owner do not count as an independent control.
- Single-source rows may remain raw/unverified, but are excluded from verified history, training, backtests, settlement and prediction evidence.
- Candidate-source lists are pools of options, not instructions to collect every listed source.
- Source rights, owner mapping, host matching, exact field agreement and point-in-time cutoffs remain mandatory.
- Prediction archival remains disabled until calibration is independently audited and approved.

## Migration history

The earlier three-owner reconciliation migration remains in production migration history as a historical step. It is superseded by the forward exact 1+1 migrations:
- `20261207110308_mfq_global_exact_1plus1_enforcement`
- `20261207110916_mfq_tighten_exact_pair_field_agreement`
- `20261207112139_mfq_validate_factor_source_types`
- `20261207112308_mfq_allow_independent_community_controls`
- `20261207113502_mfq_correct_policy_provenance_note`

Do not replay older migrations out of order or restore the historical three-owner threshold.
