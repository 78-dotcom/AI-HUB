-- Correct stale policy provenance metadata to match the active exact 1+1 contract.
BEGIN;
UPDATE mfq.model_policies
SET policy_value = jsonb_set(
      policy_value,
      '{policy_updated_reason}',
      '"User confirmed the exact 1+1 evidence policy on 2026-12-07: one primary source plus one independent control source for all eight directions."',
      true
    ),
    notes = 'Global Match-Factor evidence policy for all eight directions: exactly one primary plus one independent control per fact; exactly two source records from distinct upstream owners. Single-source rows remain raw/unverified only. A third source is not required or counted. Candidate lists are options, not fetch requirements. Preserve source rights, owner lineage, exact field agreement and point-in-time cutoffs.'
WHERE policy_key = 'daily_eight_sport_collection_and_settlement';
COMMIT;
