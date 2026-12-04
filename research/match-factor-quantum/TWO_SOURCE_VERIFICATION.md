# Deprecated: two-source verification

This document is retained only for historical traceability. The two-owner
threshold is obsolete and must not be used by code, audits, predictions or
backtests.

The current policy requires **three genuinely independent upstream owner
groups** for every individual fact used in a Match-Factor feature, model,
backtest or published pick. Mirrors, aggregators and aliases using the same
underlying provider count once. Fewer than three confirmations, missing
provenance or any conflict blocks use.

Use [THREE_SOURCE_VERIFICATION.md](THREE_SOURCE_VERIFICATION.md) as the
authoritative policy. The audit utility, Python adapters, participant-history
builder and Supabase verified views must all enforce the same three-owner gate.
