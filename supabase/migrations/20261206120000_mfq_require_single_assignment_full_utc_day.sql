-- Require one immutable assignment row to cover the full UTC day.
-- Checking the two endpoints independently could accidentally combine two
-- separate assignments with a gap in the middle of the day.
CREATE OR REPLACE FUNCTION mfq.source_assignment_covers_utc_day(
  p_sport text,
  p_competition text,
  p_field_group text,
  p_source_id uuid,
  p_owner_id uuid,
  p_role text,
  p_match_date date,
  p_as_of_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT p_match_date IS NOT NULL
    AND p_as_of_utc IS NOT NULL
    AND EXISTS (
      SELECT 1
      FROM mfq.source_role_assignments a
      WHERE a.sport = upper(btrim(p_sport))
        AND a.competition_scope IN (p_competition, '*')
        AND a.field_group = p_field_group
        AND a.source_id = p_source_id
        AND a.upstream_owner_id = p_owner_id
        AND a.assignment_role = p_role
        AND a.created_at_utc <= p_as_of_utc
        AND a.valid_from_utc <= (p_match_date::timestamp AT TIME ZONE 'UTC')
        AND (
          a.valid_to_utc IS NULL
          OR a.valid_to_utc > (((p_match_date + 1)::timestamp AT TIME ZONE 'UTC') - interval '1 microsecond')
        )
        AND NOT EXISTS (
          SELECT 1
          FROM mfq.source_role_assignment_closures c
          WHERE c.assignment_id = a.assignment_id
            AND c.created_at_utc <= p_as_of_utc
            AND c.closed_at_utc <= (((p_match_date + 1)::timestamp AT TIME ZONE 'UTC') - interval '1 microsecond')
        )
    );
$function$;

COMMENT ON FUNCTION mfq.source_assignment_covers_utc_day(
  text,text,text,uuid,uuid,text,date,timestamptz
) IS 'Requires one and the same assignment row to cover the full UTC calendar day and to exist by the as-of cutoff.';


-- A closure is historical knowledge only from the moment it was recorded.
-- Do not let a later-entered closure rewrite an earlier as-of observation read.
CREATE OR REPLACE FUNCTION mfq.source_assignment_valid_at(
  p_sport text,
  p_competition text,
  p_field_group text,
  p_source_id uuid,
  p_owner_id uuid,
  p_role text,
  p_effective_at timestamptz,
  p_as_of_utc timestamptz
)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY INVOKER
SET search_path = ''
AS $function$
  SELECT p_effective_at IS NOT NULL
    AND p_as_of_utc IS NOT NULL
    AND EXISTS (
      SELECT 1
      FROM mfq.source_role_assignments a
      WHERE a.sport = upper(btrim(p_sport))
        AND a.competition_scope IN (p_competition, '*')
        AND a.field_group = p_field_group
        AND a.source_id = p_source_id
        AND a.upstream_owner_id = p_owner_id
        AND a.assignment_role = p_role
        AND a.created_at_utc <= p_as_of_utc
        AND a.valid_from_utc <= p_effective_at
        AND (a.valid_to_utc IS NULL OR a.valid_to_utc > p_effective_at)
        AND NOT EXISTS (
          SELECT 1
          FROM mfq.source_role_assignment_closures c
          WHERE c.assignment_id = a.assignment_id
            AND c.created_at_utc <= p_as_of_utc
            AND c.closed_at_utc <= p_effective_at
        )
    );
$function$;

COMMENT ON FUNCTION mfq.source_assignment_valid_at(
  text,text,text,uuid,uuid,text,timestamptz,timestamptz
) IS 'Checks assignment coverage at the effective timestamp using only assignment and closure records known by the as-of cutoff.';
