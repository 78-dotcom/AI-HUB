# Superseded: two-source verification

This document is retained only to avoid breaking old links. Its two-source
threshold is obsolete and must not be used by code, audits, predictions or
backtests.

The mandatory policy is now documented in
[THREE_SOURCE_VERIFICATION.md](THREE_SOURCE_VERIFICATION.md): every individual
fact requires agreement from at least three genuinely independent upstream
owner groups. Two sources are insufficient. Mirrors and aliases owned by the
same upstream provider count once.

The Supabase three-owner enforcement migration is
`20261204234014_mfq_require_three_independent_source_owners`. Following that
migration, the OpenLigaDB/OpenFootball pilot's 294 two-owner score facts and
588 derived team-event rows are excluded from verified views. The current
verified facts, participant-history and score-history views all return zero
rows. Do not use the former two-owner data in model inputs or backtests.
