-- The original archive migration already installed odds_append_only.
-- Remove the redundant second trigger introduced during service hardening.
DROP TRIGGER IF EXISTS odds_snapshots_append_only ON mfq.odds_snapshots;
