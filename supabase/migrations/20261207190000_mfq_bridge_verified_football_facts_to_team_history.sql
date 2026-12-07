-- Bridge exact 1+1 event-level football score facts into a research-only team-perspective projection.
-- The two evidence owners remain OpenFootball (primary) and OpenLigaDB (control).
-- The team-perspective row is selected only from the OpenFootball member of that pair.
-- This projection is score-only research evidence, NOT QC-verified model history.
-- No synthetic OpenLigaDB match ID is created; provider-specific IDs remain source-specific.
-- Keep this view isolated from mfq.verified_score_history and all last-20 prediction features.
-- Promotion requires a separate point-in-time QC review of the complete feature set; score pairing alone is insufficient.

create or replace view mfq.research_score_history_1plus1
with (security_invoker = true)
as
with
-- Versioned, sport-scoped allowlist matching research/match-factor-quantum/source_roles.py.
-- Only this reviewed Primary + Control pair is admissible for this football bridge.
approved_source_roles as (
    select *
    from (values
        ('FOOTBALL'::text, 'beeabad2-f90b-4507-ab6a-53a9ff801f3e'::uuid, 'primary'::text,
         '374cea6d-db35-42c3-9e93-af7ca5da1b1a'::uuid, 'openfootball_project'::text, 'OpenFootball'::text),
        ('FOOTBALL'::text, '3e3d66d5-4889-4202-86ed-5f12d73356d9'::uuid, 'control'::text,
         'bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3'::uuid, 'openligadb_project'::text, 'OpenLigaDB'::text)
    ) as r(sport, source_id, role, upstream_owner_id, owner_key, source_name)
),
existing_history as (
    select
        sport,
        competition,
        season,
        match_id,
        match_date,
        entity_type,
        entity_name,
        opponent_name,
        upper(result) as result,
        score,
        jsonb_build_object(
            'data_scope', 'research_only_final_score_only',
            'xg_available', false,
            'shots_available', false,
            'player_metrics_available', false
        ) as stats,
        case
            when jsonb_typeof(lineup_context) = 'object' then lineup_context
            else jsonb_build_object(
                'home_away',
                case
                    when lower(coalesce(venue_or_surface, '')) in ('home', 'away')
                    then lower(venue_or_surface)
                    else null
                end,
                'lineups_verified', false
            )
        end as lineup_context,
        independent_owner_count,
        corroborating_sources,
        latest_collected_at_utc,
        canonical_event_key,
        canonical_entity_key,
        corroborating_upstream_owner_ids,
        corroborating_source_ids,
        corroborating_owner_keys,
        corroborating_source_match_ids,
        array['control','primary']::text[] as corroborating_source_roles
    from mfq.verified_entity_match_history_1plus1
    where sport = 'FOOTBALL'
      and entity_type = 'team'
      and prediction_eligible is false
      and score ~ '^[0-9]+-[0-9]+$'
      and cardinality(corroborating_source_ids) = 2
      and cardinality(corroborating_upstream_owner_ids) = 2
      and cardinality(corroborating_owner_keys) = 2
      and corroborating_source_ids @> array['beeabad2-f90b-4507-ab6a-53a9ff801f3e','3e3d66d5-4889-4202-86ed-5f12d73356d9']::text[]
      and corroborating_source_ids <@ array['beeabad2-f90b-4507-ab6a-53a9ff801f3e','3e3d66d5-4889-4202-86ed-5f12d73356d9']::text[]
      and corroborating_upstream_owner_ids @> array['374cea6d-db35-42c3-9e93-af7ca5da1b1a','bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3']::text[]
      and corroborating_upstream_owner_ids <@ array['374cea6d-db35-42c3-9e93-af7ca5da1b1a','bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3']::text[]
      and corroborating_owner_keys @> array['openfootball_project','openligadb_project']::text[]
      and corroborating_owner_keys <@ array['openfootball_project','openligadb_project']::text[]
      and upper(result) =
          case
              when split_part(score, '-', 1)::integer > split_part(score, '-', 2)::integer then 'W'
              when split_part(score, '-', 1)::integer = split_part(score, '-', 2)::integer then 'D'
              else 'L'
          end
),
paired_facts as (
    select
        f.canonical_event_key,
        f.competition,
        f.fact_value,
        array_agg(distinct o.source_id::text order by o.source_id::text) as source_ids,
        array_agg(distinct s.upstream_owner_id::text order by s.upstream_owner_id::text) as owner_ids,
        array_agg(distinct own.owner_key order by own.owner_key) as owner_keys,
        array_agg(distinct s.source_name order by s.source_name) as source_names,
        array_agg(distinct ar.role order by ar.role) as source_roles,
        max(o.observed_at_utc) as latest_observed_at_utc
    from mfq.verified_research_facts f
    join mfq.research_observations o
      on o.canonical_event_key = f.canonical_event_key
     and o.canonical_fact_key = f.canonical_fact_key
     and o.fact_type = f.fact_type
    join mfq.research_sources s
      on s.source_id = o.source_id
     and s.enabled is true
     and s.rights_cleared is true
     and s.rights_reviewed_at_utc is not null
     and nullif(btrim(s.rights_notes), '') is not null
     and s.upstream_owner_id is not null
    join approved_source_roles ar
      on ar.sport = f.sport
     and ar.source_id = s.source_id
     and ar.upstream_owner_id = s.upstream_owner_id
    join mfq.source_owner_registry own
      on own.upstream_owner_id = s.upstream_owner_id
     and nullif(btrim(own.owner_key), '') is not null
     and nullif(btrim(own.verification_basis), '') is not null
    where f.sport = 'FOOTBALL'
      and f.fact_type = 'final_score_after_90'
    group by f.canonical_event_key, f.canonical_fact_key, f.competition, f.fact_value
    having count(*) = 2
       and count(distinct o.source_id) = 2
       and count(distinct s.upstream_owner_id) = 2
       and count(distinct own.owner_key) = 2
       and count(distinct ar.role) = 2
       and count(*) filter (where ar.role = 'primary') = 1
       and count(*) filter (where ar.role = 'control') = 1
),
oriented_team_rows as (
    select
        h.sport,
        h.competition,
        h.season,
        h.match_id,
        h.match_date,
        h.entity_type,
        h.entity_name,
        h.opponent_name,
        h.canonical_event_key,
        h.canonical_entity_key,
        h.lineup_context,
        h.collected_at_utc,
        p.fact_value,
        p.source_ids,
        p.owner_ids,
        p.owner_keys,
        p.source_names,
        p.source_roles,
        p.latest_observed_at_utc,
        case
            when h.lineup_context->>'home_away' = 'home'
            then concat(p.fact_value->>'home_score', '-', p.fact_value->>'away_score')
            when h.lineup_context->>'home_away' = 'away'
            then concat(p.fact_value->>'away_score', '-', p.fact_value->>'home_score')
        end as verified_team_score,
        case
            when h.lineup_context->>'home_away' = 'home' then
                case
                    when (p.fact_value->>'home_score')::integer > (p.fact_value->>'away_score')::integer then 'W'
                    when (p.fact_value->>'home_score')::integer = (p.fact_value->>'away_score')::integer then 'D'
                    else 'L'
                end
            when h.lineup_context->>'home_away' = 'away' then
                case
                    when (p.fact_value->>'away_score')::integer > (p.fact_value->>'home_score')::integer then 'W'
                    when (p.fact_value->>'away_score')::integer = (p.fact_value->>'home_score')::integer then 'D'
                    else 'L'
                end
        end as verified_team_result,
        h.score as source_team_score,
        upper(h.result) as source_team_result
    from mfq.entity_match_history h
    join paired_facts p
      on p.canonical_event_key = h.canonical_event_key
     and p.competition = h.competition
    join mfq.research_sources history_source
      on history_source.source_id = h.source_id
     and history_source.enabled is true
     and history_source.rights_cleared is true
     and history_source.rights_reviewed_at_utc is not null
     and nullif(btrim(history_source.rights_notes), '') is not null
     and nullif(btrim(history_source.base_url), '') is not null
     and h.source_url ~ '^https://[^/:?#]+'
     and (
         lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) =
             lower(regexp_replace(substring(history_source.base_url from '^https?://([^/:?#]+)'), '^www\\.', ''))
         or lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) like
             ('%.' || lower(regexp_replace(substring(history_source.base_url from '^https?://([^/:?#]+)'), '^www\\.', '')))
         or lower(regexp_replace(substring(history_source.base_url from '^https?://([^/:?#]+)'), '^www\\.', '')) = 'github.com'
            and lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\\.', '')) = 'raw.githubusercontent.com'
     )
    join mfq.source_owner_registry history_owner
      on history_owner.upstream_owner_id = history_source.upstream_owner_id
     and history_owner.owner_key = 'openfootball_project'
     and history_source.source_id = 'beeabad2-f90b-4507-ab6a-53a9ff801f3e'::uuid
     and history_source.upstream_owner_id = '374cea6d-db35-42c3-9e93-af7ca5da1b1a'::uuid
     and nullif(btrim(history_owner.verification_basis), '') is not null
    where h.sport = 'FOOTBALL'
      and h.entity_type = 'team'
      and h.source_id::text = any(p.source_ids)
      and history_source.upstream_owner_id::text = any(p.owner_ids)
      and history_owner.owner_key = any(p.owner_keys)
      and 'openligadb_project' = any(p.owner_keys)
      and cardinality(p.source_roles) = 2
      and p.source_roles @> array['primary','control']::text[]
      and h.lineup_context->>'home_away' in ('home', 'away')
      and h.match_date is not null
      and nullif(btrim(h.canonical_entity_key), '') is not null
),
bridged_history as (
    select
        sport,
        competition,
        season,
        match_id,
        match_date,
        entity_type,
        entity_name,
        opponent_name,
        verified_team_result as result,
        verified_team_score as score,
        jsonb_build_object(
            'data_scope', 'verified_final_score_only',
            'xg_available', false,
            'shots_available', false,
            'player_metrics_available', false,
            'event_fact', fact_value,
            'evidence_rule', 'research_only_exactly_one_primary_plus_one_independent_control'
        ) as stats,
        case
            when jsonb_typeof(lineup_context) = 'object' then lineup_context
            else jsonb_build_object('home_away', null, 'lineups_verified', false)
        end as lineup_context,
        2::integer as independent_owner_count,
        source_names as corroborating_sources,
        greatest(latest_observed_at_utc, collected_at_utc) as latest_collected_at_utc,
        canonical_event_key,
        canonical_entity_key,
        owner_ids as corroborating_upstream_owner_ids,
        source_ids as corroborating_source_ids,
        owner_keys as corroborating_owner_keys,
        array[match_id]::text[] as corroborating_source_match_ids,
        source_roles as corroborating_source_roles
    from oriented_team_rows
    where verified_team_score is not null
      and verified_team_result is not null
      and source_team_score = verified_team_score
      and source_team_result = verified_team_result
      and not exists (
          select 1
          from existing_history e
          where e.canonical_event_key = oriented_team_rows.canonical_event_key
            and e.canonical_entity_key = oriented_team_rows.canonical_entity_key
      )
)
select * from existing_history
union all
select * from bridged_history;

-- Keep this research projection private to the trusted service role.
-- SECURITY INVOKER applies the caller's underlying privileges and RLS policies.
revoke all on mfq.research_score_history_1plus1 from public, anon, authenticated;
grant select on mfq.research_score_history_1plus1 to service_role;

-- Fail the migration if the resulting projection ever violates the exact 1+1 contract
-- or emits duplicate team/event rows. This checks structure, not prediction readiness.
do $$
begin
    if exists (
        select 1
        from mfq.research_score_history_1plus1
        where independent_owner_count <> 2
           or cardinality(corroborating_source_ids) <> 2
           or cardinality(corroborating_upstream_owner_ids) <> 2
           or cardinality(corroborating_owner_keys) <> 2
           or cardinality(corroborating_sources) <> 2
           or cardinality(corroborating_source_roles) <> 2
           or corroborating_source_roles @> array['primary','control']::text[] is false
    ) then
        raise exception 'verified_score_history contains a row outside the exact 1+1 evidence contract';
    end if;

    if exists (
        select canonical_event_key, canonical_entity_key
        from mfq.research_score_history_1plus1
        group by canonical_event_key, canonical_entity_key
        having count(*) > 1
    ) then
        raise exception 'verified_score_history contains duplicate canonical event/entity rows';
    end if;
end;
$$;
