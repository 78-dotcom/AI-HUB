-- Isolated PostgreSQL fixture for the exact 1+1 football history bridge.
-- Exactly two upstream owners are seeded: OpenFootball and OpenLigaDB.

create schema mfq;

create table mfq.verified_entity_match_history_1plus1 (
    sport text, competition text, season text, match_id text, match_date date,
    entity_type text, entity_name text, opponent_name text, venue_or_surface text,
    result text, score text, lineup_context jsonb, prediction_eligible boolean,
    independent_owner_count integer, corroborating_sources text[],
    latest_collected_at_utc timestamptz, canonical_event_key text, canonical_entity_key text,
    corroborating_upstream_owner_ids text[], corroborating_source_ids text[],
    corroborating_owner_keys text[], corroborating_source_match_ids text[]
);

create table mfq.verified_research_facts (
    canonical_event_key text, canonical_fact_key text, sport text, fact_type text,
    competition text, fact_value jsonb
);

create table mfq.research_observations (
    canonical_event_key text, canonical_fact_key text, fact_type text,
    source_id uuid, source_url text, observed_at_utc timestamptz
);

create table mfq.research_sources (
    source_id uuid primary key, source_name text, upstream_owner_id uuid,
    enabled boolean, rights_cleared boolean, rights_reviewed_at_utc timestamptz,
    rights_notes text, base_url text
);

create table mfq.source_owner_registry (
    upstream_owner_id uuid primary key, owner_key text, verification_basis text
);

create table mfq.entity_match_history (
    sport text, competition text, season text, match_id text, match_date date,
    entity_type text, entity_name text, opponent_name text, result text, score text,
    lineup_context jsonb, source_id uuid, source_url text, collected_at_utc timestamptz,
    canonical_event_key text, canonical_entity_key text
);

insert into mfq.source_owner_registry values
('374cea6d-db35-42c3-9e93-af7ca5da1b1a','openfootball_project','Public-domain upstream project'),
('bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3','openligadb_project','Independent community database');

insert into mfq.research_sources values
('beeabad2-f90b-4507-ab6a-53a9ff801f3e','OpenFootball Public Domain Results and Fixtures',
 '374cea6d-db35-42c3-9e93-af7ca5da1b1a',true,true,'2026-12-07T00:00:00Z',
 'Public-domain dataset; attribution retained','https://github.com/openfootball/football.json'),
('3e3d66d5-4889-4202-86ed-5f12d73356d9','OpenLigaDB Community Match Results',
 'bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3',true,true,'2026-12-07T00:00:00Z',
 'Community results API; attribution retained','https://www.openligadb.de');

insert into mfq.verified_research_facts values
('event-2025-08-22-bayern-leipzig','fact-final-score-1','FOOTBALL',
 'final_score_after_90','Bundesliga (Germany)','{"home_score":2,"away_score":1}'::jsonb);

insert into mfq.research_observations values
('event-2025-08-22-bayern-leipzig','fact-final-score-1','final_score_after_90',
 'beeabad2-f90b-4507-ab6a-53a9ff801f3e',
 'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/de.1.json',
 '2025-08-23T12:00:00Z'),
('event-2025-08-22-bayern-leipzig','fact-final-score-1','final_score_after_90',
 '3e3d66d5-4889-4202-86ed-5f12d73356d9',
 'https://www.openligadb.de/api/getmatchdata/bl1/2025',
 '2025-08-23T12:05:00Z');

insert into mfq.entity_match_history values
('FOOTBALL','Bundesliga (Germany)','2025/2026',
 'OPENFOOTBALL|match-1','2025-08-22','team','FC Bayern München','RB Leipzig','W','2-1',
 '{"home_away":"home","lineups_verified":false}'::jsonb,
 'beeabad2-f90b-4507-ab6a-53a9ff801f3e',
 'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/de.1.json',
 '2025-08-23T12:00:00Z','event-2025-08-22-bayern-leipzig','team-bayern'),
('FOOTBALL','Bundesliga (Germany)','2025/2026',
 'OPENFOOTBALL|match-1','2025-08-22','team','RB Leipzig','FC Bayern München','L','1-2',
 '{"home_away":"away","lineups_verified":false}'::jsonb,
 'beeabad2-f90b-4507-ab6a-53a9ff801f3e',
 'https://raw.githubusercontent.com/openfootball/football.json/master/2025-26/de.1.json',
 '2025-08-23T12:00:00Z','event-2025-08-22-bayern-leipzig','team-leipzig');
