-- Historical migration marker.
-- This version is present in the production Supabase migration history, but its original SQL
-- was not retained in the repository. The historical two-source policy was superseded by
-- 20261207093816_mfq_final_three_owner_enforcement_20261207.sql.
-- Intentionally no-op on fresh installs: the final forward migration establishes the
-- current policy (one source for odds quotes; three independent upstream owners for facts).
DO $migration$
BEGIN
  PERFORM 1;
END
$migration$;
