-- Correct stale policy provenance metadata to match the active exact 1+1 contract.
BEGIN;
UPDATE mfq.model_policies
SET policy_value = jsonb_set(
      policy_value,
      '{policy_updated_reason}',
      '"User confirmed the exact 1+1 evidence policy on 2026-12-07: one primary source plus one independent control source for all eight directions."',
      true
    ),
    notes = regexp_replace(
      coalesce(notes, ''),
      'User reconfirmed three genuinely independent sources as mandatory on 2026-12-07; this supersedes the earlier one-source/dependent-cross-check allowance\\.',
      'User confirmed exactly one primary source plus one independent control source as the mandatory evidence contract for all eight directions.',
      'gi'
    )
WHERE policy_key = 'daily_eight_sport_collection_and_settlement';
COMMIT;
