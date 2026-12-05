-- Keep this source disabled: Wikipedia rows cite Kicker reports, so distinct upstream ownership is not established.
update mfq.research_sources
set enabled=false, reviewed_at_utc=now()
where source_name='Wikipedia 2025-26 Borussia Mönchengladbach Season Match Details'
  and upstream_owner_id=(
    select upstream_owner_id from mfq.source_owner_registry
    where owner_key='wikipedia_community'
  );

with wikipedia_rows as (
  select
    (v->>0)::date as match_date,
    (v->>1)::integer as home_score,
    (v->>2)::integer as away_score
  from jsonb_array_elements($json$
  [
    ["2025-08-24",0,0],["2025-08-30",1,0],["2025-09-14",0,4],
    ["2025-09-21",1,1],["2025-09-27",4,6],["2025-10-05",0,0],
    ["2025-10-17",3,1],["2025-10-25",0,3],["2025-11-01",0,4],
    ["2025-11-08",3,1],["2025-11-22",0,3],["2025-11-28",0,0],
    ["2025-12-05",0,1],["2025-12-13",1,3],["2025-12-19",2,0],
    ["2026-01-11",4,0],["2026-01-14",5,1],["2026-01-17",0,0],
    ["2026-01-25",0,3],["2026-01-31",1,1],["2026-02-07",1,1],
    ["2026-02-14",3,0],["2026-02-22",2,1],["2026-02-28",1,0],
    ["2026-03-06",4,1],["2026-03-13",2,0],["2026-03-21",3,3],
    ["2026-04-04",2,2],["2026-04-11",1,0],["2026-04-19",1,1],
    ["2026-04-25",0,0],["2026-05-03",1,0],["2026-05-09",3,1],
    ["2026-05-16",4,0]
  ]
  $json$::jsonb) v
),
openfootball_rows as (
  select h.match_date,h.entity_name,h.score,
         h.lineup_context->>'home_away' as home_away,
         h.canonical_event_key
  from mfq.entity_match_history h
  join mfq.research_sources s on s.source_id=h.source_id
  where s.source_name='OpenFootball Public Domain Results and Fixtures'
    and s.enabled is true
    and h.sport='FOOTBALL'
    and h.competition='Bundesliga (Germany)'
    and h.season='2025/2026'
    and h.entity_name='Borussia Mönchengladbach'
),
exact_overlap as (
  select
    w.match_date,
    w.home_score,
    w.away_score,
    h.canonical_event_key,
    'mfq:v1:fact:'||md5(h.canonical_event_key||'|final_score_after_90') as canonical_fact_key
  from wikipedia_rows w
  join openfootball_rows h using(match_date)
  where h.score ~ '^[0-9]+-[0-9]+$'
    and (
      (h.home_away='home'
       and w.home_score=split_part(h.score,'-',1)::integer
       and w.away_score=split_part(h.score,'-',2)::integer)
      or
      (h.home_away='away'
       and w.home_score=split_part(h.score,'-',2)::integer
       and w.away_score=split_part(h.score,'-',1)::integer)
    )
),
source as (
  select source_id from mfq.research_sources
  where source_name='Wikipedia 2025-26 Borussia Mönchengladbach Season Match Details'
),
ins as (
  insert into mfq.research_observations
    (sport,competition,event_name,subject,fact_type,fact_value,confidence,
     source_id,source_url,observed_at_utc,notes,canonical_event_key,canonical_fact_key)
  select
    'FOOTBALL',
    'Bundesliga (Germany)',
    'Bundesliga (Germany) match '||m.match_date::text,
    'match',
    'final_score_after_90',
    jsonb_build_object('home_score',m.home_score,'away_score',m.away_score),
    'corroborated',
    s.source_id,
    'https://en.wikipedia.org/w/index.php?title=2025%E2%80%9326_Borussia_M%C3%B6nchengladbach_season&oldid=1360431319',
    now(),
    'Candidate-only audit evidence from the Wikipedia community-maintained match details table, revision 1360431319, CC BY-SA 4.0. The match rows cite Kicker reports; Wikipedia is not accepted as an eligible independent owner until row-level provenance and rights review establishes independence; this source is not required for the two-owner threshold. The source remains disabled, so these observations must not enter verified views, participant histories, predictions or backtests. Only factual date/team/score extracted; attribution and share-alike apply. Exact scores matched existing OpenFootball and OpenLigaDB observations. Five of the 34 Wikipedia matches have no OpenFootball canonical event and were not promoted. Collected 2026-12-05; not usable for backtests with target dates before collection.',
    m.canonical_event_key,
    m.canonical_fact_key
  from exact_overlap m cross join source s
  where exists (
    select 1 from mfq.research_observations o
    join mfq.research_sources rs on rs.source_id=o.source_id
    where o.canonical_event_key=m.canonical_event_key
      and o.canonical_fact_key=m.canonical_fact_key
      and o.fact_type='final_score_after_90'
      and rs.source_name='OpenFootball Public Domain Results and Fixtures'
      and o.fact_value=jsonb_build_object('home_score',m.home_score,'away_score',m.away_score)
  )
  and exists (
    select 1 from mfq.research_observations o
    join mfq.research_sources rs on rs.source_id=o.source_id
    where o.canonical_event_key=m.canonical_event_key
      and o.canonical_fact_key=m.canonical_fact_key
      and o.fact_type='final_score_after_90'
      and rs.source_name='OpenLigaDB Community Match Results'
      and o.fact_value=jsonb_build_object('home_score',m.home_score,'away_score',m.away_score)
  )
  and not exists (
    select 1 from mfq.research_observations o
    where o.source_id=s.source_id
      and o.canonical_event_key=m.canonical_event_key
      and o.canonical_fact_key=m.canonical_fact_key
  )
  returning observation_id
)
select count(*) as inserted_wikipedia_observations from ins;
