# Superseded: three-source verification

This document is retained only for historical traceability. Its three-owner
threshold is obsolete and must not be used by code, audits, predictions or
backtests.

The current policy is documented in
[TWO_SOURCE_VERIFICATION.md](TWO_SOURCE_VERIFICATION.md): every individual
fact requires agreement from at least two genuinely independent upstream
owner groups. Mirrors and aliases owned by the same upstream provider count
once. Disagreement, missing provenance and unresolved conflicts still block
verification.

The three-owner threshold has been reverted in the Match-Factor audit utility,
Python adapters, participant-history builder and Supabase verified views.
