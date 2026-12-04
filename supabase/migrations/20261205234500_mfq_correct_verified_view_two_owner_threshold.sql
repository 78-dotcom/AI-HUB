create or replace view mfq.verified_entity_match_history
with (security_invoker = true)
as
select
  min(h.sport) as sport,
  min(h.competition) as competition,
  min(h.season) as season,
  min(h.match_id) as match_id,
  min(h.match_date) as match_date,
  min(h.entity_type) as entity_type,
  min(h.entity_name) as entity_name,
  min(h.opponent_name) as opponent_name,
  min(h.result) as result,
  min(h.score) as score,
  min(h.stats::text)::jsonb as stats,
  min(h.lineup_context::text)::jsonb as lineup_context,
  count(distinct s.upstream_owner_id) as independent_owner_count,
  array_agg(distinct s.source_name order by s.source_name) as corroborating_sources,
  max(h.collected_at_utc) as latest_collected_at_utc,
  min(h.canonical_event_key) as canonical_event_key,
  min(h.canonical_entity_key) as canonical_entity_key
from mfq.entity_match_history h
join mfq.research_sources s on s.source_id = h.source_id
where s.enabled is true
  and s.upstream_owner_id is not null
  and nullif(btrim(h.canonical_event_key), '') is not null
  and nullif(btrim(h.canonical_entity_key), '') is not null
group by h.canonical_event_key, h.canonical_entity_key
having count(distinct s.upstream_owner_id) >= 2
   and count(distinct h.sport) = 1
   and count(distinct h.competition) = 1
   and count(distinct h.season) = 1
   and count(distinct h.match_date) = 1
   and count(distinct h.entity_type) = 1
   and count(distinct h.entity_name) = 1
   and count(distinct h.opponent_name) = 1
   and count(distinct h.result) = 1
   and count(distinct h.score) = 1
   and count(distinct h.stats) = 1
   and count(distinct h.lineup_context) = 1;

create or replace view mfq.verified_research_facts
with (security_invoker = true)
as
select
  md5(concat_ws('|', o.canonical_event_key, o.canonical_fact_key)) as fact_key,
  min(o.sport) as sport,
  min(o.competition) as competition,
  min(o.event_name) as event_name,
  min(o.subject) as subject,
  min(o.fact_type) as fact_type,
  min(o.fact_value::text)::jsonb as fact_value,
  count(distinct s.upstream_owner_id) as independent_owner_count,
  array_agg(distinct s.source_name order by s.source_name) as corroborating_sources,
  max(o.observed_at_utc) as latest_observed_at_utc,
  min(o.canonical_event_key) as canonical_event_key,
  min(o.canonical_fact_key) as canonical_fact_key
from mfq.research_observations o
join mfq.research_sources s on s.source_id = o.source_id
where s.enabled is true
  and s.upstream_owner_id is not null
  and nullif(btrim(o.canonical_event_key), '') is not null
  and nullif(btrim(o.canonical_fact_key), '') is not null
group by o.canonical_event_key, o.canonical_fact_key
having count(distinct s.upstream_owner_id) >= 2
   and count(distinct o.fact_value) = 1
   and count(distinct o.sport) = 1
   and count(distinct o.competition) = 1
   and count(distinct o.event_name) = 1
   and count(distinct o.subject) = 1
   and count(distinct o.fact_type) = 1;

revoke all on mfq.verified_entity_match_history from public, anon, authenticated;
revoke all on mfq.verified_research_facts from public, anon, authenticated;
grant select on mfq.verified_entity_match_history to service_role;
grant select on mfq.verified_research_facts to service_role;
