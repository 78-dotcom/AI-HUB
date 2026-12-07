-- Verified entity match history across all eight sports.
-- A row is admitted only when three or more distinct, enabled upstream owners
-- independently report the same canonical event/entity and agree on the
-- essential historical fields. Raw history is never promoted by its label.

create or replace view mfq.verified_entity_match_history_3source as
select
  h.sport,
  min(h.competition) as competition,
  min(h.season) as season,
  min(h.match_date) as match_date,
  min(h.entity_type) as entity_type,
  min(h.entity_name) as entity_name,
  min(h.opponent_name) as opponent_name,
  min(h.venue_or_surface) as venue_or_surface,
  min(h.result) as result,
  min(h.score) as score,
  h.canonical_event_key,
  h.canonical_entity_key,
  count(distinct s.upstream_owner_id)::integer as independent_owner_count,
  array_agg(distinct own.owner_key order by own.owner_key) as corroborating_owner_keys,
  array_agg(distinct s.upstream_owner_id::text order by s.upstream_owner_id::text) as corroborating_upstream_owner_ids,
  array_agg(distinct s.source_name order by s.source_name) as corroborating_sources,
  array_agg(distinct h.source_url order by h.source_url) as source_urls,
  max(h.collected_at_utc) as latest_collected_at_utc,
  false as prediction_eligible
from mfq.entity_match_history h
join mfq.research_sources s
  on s.source_id = h.source_id
 and s.enabled is true
 and s.rights_cleared is true
 and s.rights_reviewed_at_utc is not null
 and nullif(btrim(s.rights_notes), '') is not null
 and s.upstream_owner_id is not null
join mfq.source_owner_registry own
  on own.upstream_owner_id = s.upstream_owner_id
where nullif(btrim(own.owner_key), '') is not null
  and nullif(btrim(own.verification_basis), '') is not null
  and nullif(btrim(s.base_url), '') is not null
  and h.source_url ~ '^https://[^/:?#]+'
  and (
    lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) =
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    or lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) like '%.' ||
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', ''))
    or (
      lower(regexp_replace(substring(s.base_url from '^https?://([^/:?#]+)'), '^www\.', '')) = 'github.com'
      and lower(regexp_replace(substring(h.source_url from '^https://([^/:?#]+)'), '^www\.', '')) = 'raw.githubusercontent.com'
    )
  )
  and nullif(btrim(h.canonical_event_key), '') is not null
  and nullif(btrim(h.canonical_entity_key), '') is not null
  and h.match_date is not null
  and nullif(btrim(h.entity_name), '') is not null
  and nullif(btrim(h.opponent_name), '') is not null
  and nullif(btrim(h.result), '') is not null
  and nullif(btrim(h.score), '') is not null
group by h.sport, h.canonical_event_key, h.canonical_entity_key
having count(distinct s.upstream_owner_id) >= 3
   and count(distinct h.season) <= 1
   and count(distinct h.match_date) = 1
   and count(distinct h.competition) = 1
   and count(distinct h.entity_type) = 1
   and count(distinct h.entity_name) = 1
   and count(distinct h.opponent_name) = 1
   and count(distinct h.result) = 1
   and count(distinct h.score) = 1
   and count(distinct h.venue_or_surface) <= 1;

comment on view mfq.verified_entity_match_history is
'Legacy two-source corroboration only. Not eligible under the current three-independent-source policy; use mfq.verified_entity_match_history_3source for verified history.';

comment on view mfq.verified_entity_match_history_3source is
'Historical entity results verified by at least three independent enabled upstream owners with exact agreement on canonical identity, date, competition, entity/opponent, result and score. Not prediction-eligible until the feature pipeline validates its point-in-time window.';
