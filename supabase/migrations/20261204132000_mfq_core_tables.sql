-- Reconstruct the original MFQ research/betting core tables that predate
-- the tracked source-registry migrations. Definitions mirror the live schema.
-- IF NOT EXISTS keeps this safe for the already-provisioned Supabase project.

CREATE TABLE IF NOT EXISTS mfq.research_sources (
  source_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  source_name text NOT NULL UNIQUE,
  sport_scope text[] NOT NULL DEFAULT '{}'::text[],
  source_type text NOT NULL CHECK (source_type IN (
    'official_league','official_team','statistics','analytics','odds',
    'news','community','forum','directory'
  )),
  base_url text NOT NULL,
  languages text[] NOT NULL DEFAULT '{}'::text[],
  access_mode text NOT NULL DEFAULT 'public_web' CHECK (access_mode IN (
    'public_web','public_api','registration','paid','mixed'
  )),
  reliability_tier text NOT NULL CHECK (reliability_tier IN (
    'A_primary','B_secondary','C_community','D_unverified'
  )),
  preferred_use text NOT NULL,
  limitations text NOT NULL DEFAULT '',
  enabled boolean NOT NULL DEFAULT true,
  reviewed_at_utc timestamptz NOT NULL DEFAULT now(),
  created_at_utc timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS mfq.research_observations (
  observation_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sport text NOT NULL,
  competition text NOT NULL DEFAULT '',
  event_name text NOT NULL DEFAULT '',
  subject text NOT NULL,
  fact_type text NOT NULL,
  fact_value jsonb NOT NULL,
  confidence text NOT NULL CHECK (confidence IN (
    'confirmed','corroborated','provisional','unverified'
  )),
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id),
  source_url text NOT NULL,
  observed_at_utc timestamptz NOT NULL DEFAULT now(),
  valid_for_utc timestamptz,
  notes text NOT NULL DEFAULT '',
  created_at_utc timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS mfq.entity_match_history (
  history_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sport text NOT NULL,
  competition text NOT NULL,
  season text,
  match_id text NOT NULL,
  match_date date NOT NULL,
  entity_type text NOT NULL CHECK (entity_type IN ('team','player')),
  entity_name text NOT NULL,
  opponent_name text NOT NULL,
  opponent_strength jsonb NOT NULL DEFAULT '{}'::jsonb,
  venue_or_surface text,
  result text,
  score text,
  stats jsonb NOT NULL DEFAULT '{}'::jsonb,
  lineup_context jsonb NOT NULL DEFAULT '{}'::jsonb,
  source_id uuid NOT NULL REFERENCES mfq.research_sources(source_id),
  source_url text NOT NULL,
  collected_at_utc timestamptz NOT NULL DEFAULT now(),
  quality_status text NOT NULL DEFAULT 'unverified' CHECK (quality_status IN (
    'unverified','single_source','cross_checked','confirmed'
  )),
  notes text NOT NULL DEFAULT '',
  CONSTRAINT entity_match_history_sport_match_id_entity_type_entity_name_key
    UNIQUE (sport, match_id, entity_type, entity_name)
);

CREATE TABLE IF NOT EXISTS mfq.model_policies (
  policy_key text PRIMARY KEY,
  policy_value jsonb NOT NULL,
  approved_by text NOT NULL,
  approved_at_utc timestamptz NOT NULL,
  updated_at_utc timestamptz NOT NULL,
  notes text NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS mfq.bet_journal (
  bet_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_id text NOT NULL,
  sport text NOT NULL CHECK (sport = upper(sport)),
  event_name text NOT NULL,
  event_start_utc timestamptz NOT NULL,
  market text NOT NULL,
  selection text NOT NULL,
  line numeric,
  quoted_odds numeric CHECK (quoted_odds IS NULL OR quoted_odds > 1),
  bookmaker text,
  odds_observed_at_utc timestamptz,
  price_status text NOT NULL DEFAULT 'reference_quote'
    CHECK (price_status IN ('reference_quote','user_confirmed','stale','unknown')),
  status text NOT NULL DEFAULT 'watchlist'
    CHECK (status IN ('watchlist','placed','settled','void','cancelled')),
  placed_odds numeric CHECK (placed_odds IS NULL OR placed_odds > 1),
  stake_fraction numeric CHECK (stake_fraction IS NULL OR (stake_fraction > 0 AND stake_fraction <= 1)),
  model_probability numeric CHECK (model_probability IS NULL OR (model_probability > 0 AND model_probability < 1)),
  probability_status text NOT NULL DEFAULT 'not_calibrated'
    CHECK (probability_status IN ('not_calibrated','provisional','validated')),
  source_urls jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(source_urls) = 'array'),
  notes text NOT NULL DEFAULT '',
  settlement_result text CHECK (settlement_result IS NULL OR settlement_result IN ('win','loss','push','void')),
  settled_at_utc timestamptz,
  created_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  updated_at_utc timestamptz NOT NULL DEFAULT clock_timestamp(),
  CONSTRAINT bet_journal_event_market_selection_key UNIQUE (event_id, market, selection)
);

CREATE INDEX IF NOT EXISTS entity_match_history_match_idx
  ON mfq.entity_match_history (sport, match_id);
CREATE INDEX IF NOT EXISTS entity_match_history_recent_idx
  ON mfq.entity_match_history (sport, entity_name, match_date DESC);
CREATE INDEX IF NOT EXISTS research_observations_sport_time_idx
  ON mfq.research_observations (sport, observed_at_utc DESC);
CREATE INDEX IF NOT EXISTS research_observations_subject_idx
  ON mfq.research_observations (subject);

ALTER TABLE mfq.research_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.research_observations ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.entity_match_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.model_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE mfq.bet_journal ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE
  mfq.research_sources, mfq.research_observations, mfq.entity_match_history,
  mfq.model_policies, mfq.bet_journal
FROM PUBLIC, anon, authenticated;

GRANT SELECT, INSERT, UPDATE ON TABLE
  mfq.research_sources, mfq.research_observations, mfq.entity_match_history,
  mfq.model_policies, mfq.bet_journal
TO service_role;
