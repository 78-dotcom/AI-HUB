-- Disable sources whose published terms do not cover the planned
-- Match-Factor commercial prediction/model-training use.
-- The structured review log records the reason; no permitted scopes are granted.

WITH blocked_sources AS (
  SELECT
    s.source_id,
    s.source_name,
    CASE s.source_name
      WHEN 'football-data.co.uk Historical Results and Odds' THEN
        'https://www.football-data.co.uk/contact.php'
      WHEN 'TennisMyLife Match Database' THEN
        'https://github.com/Tennismylife/TML-Database'
      WHEN 'Volleyball API Free Results Feed' THEN
        'https://volleyballapi.com/terms'
      WHEN 'Flashscore' THEN
        'https://www.flashscore.com/terms-of-use/'
      WHEN 'UEFA.com' THEN
        'https://www.uefa.com/termsconditions/'
      WHEN 'LiveScores Football Results Archive' THEN
        'https://www.livescores.com/terms/'
      WHEN 'NBA Official Injury Report' THEN
        'https://www.nba.com/termsofuse'
      WHEN 'NBA.com Game Recaps' THEN
        'https://www.nba.com/termsofuse'
      WHEN 'NBA.com Stats' THEN
        'https://www.nba.com/termsofuse'
    END AS evidence_url,
    CASE s.source_name
      WHEN 'football-data.co.uk Historical Results and Odds' THEN
        'Publisher fair-use policy limits free files to private individual personal betting or academic research, excludes commercial and AI data-training projects, and says no permission should be assumed for such use. Blocked for Match-Factor model training and commercial predictions.'
      WHEN 'TennisMyLife Match Database' THEN
        'Published data terms restrict datasets to personal, educational and non-commercial research; commercial model training, validation and monetized predictions require prior express written permission. No such permission is recorded.'
      WHEN 'Volleyball API Free Results Feed' THEN
        'Published API terms permit use in apps and display to users but prohibit bulk downloads to rebuild the provider database or build a competing product. This project requires persistent history and model training; the current free plan does not clear that use.'
      WHEN 'Flashscore' THEN
        'Livesport Terms of Use limit the site to personal use, prohibit commercial use, prohibit automated requests, scraping, aggregation or recreation, and restrict extraction of substantial database content without express consent. Blocked for Match-Factor ingestion, storage and model use.'
      WHEN 'UEFA.com' THEN
        'UEFA Terms grant only private non-commercial access/viewing, prohibit systematic collection into a database, prohibit automated scraping, and prohibit using content to develop or train software, models, algorithms or AI tools. Blocked for Match-Factor automated collection and model use.'
      WHEN 'LiveScores Football Results Archive' THEN
        'Published LiveScore terms restrict the platforms to domestic/private use and prohibit commercial/business reuse without a licence, data mining, robots and similar extraction. Match-Factor automated commercial collection is not permitted without a separate licence.'
      WHEN 'NBA Official Injury Report' THEN
        'NBA.com Terms of Use Section 9 restricts NBA Statistics to legitimate news reporting or private non-commercial use and expressly prohibits use in connection with gambling activity, commercial products and regularly updated statistical databases without express consent. This source is excluded from Match-Factor betting/model use.'
      WHEN 'NBA.com Game Recaps' THEN
        'NBA.com Terms of Use Sections 1 and 9 restrict public/commercial reuse and prohibit use of NBA Statistics in connection with gambling activity or commercial products without express written permission. This source is excluded from Match-Factor betting/model use.'
      WHEN 'NBA.com Stats' THEN
        'NBA.com Terms of Use Section 9 restricts NBA Statistics to legitimate news reporting or private non-commercial use and expressly prohibits use in connection with gambling activity, commercial products and regularly updated statistical databases without express consent.'
    END AS review_notes
  FROM mfq.research_sources s
  WHERE s.source_name IN (
    'football-data.co.uk Historical Results and Odds',
    'TennisMyLife Match Database',
    'Volleyball API Free Results Feed',
    'LiveScores Football Results Archive',
    'NBA Official Injury Report',
    'NBA.com Game Recaps',
    'NBA.com Stats',
    'Flashscore',
    'UEFA.com'
  )
)
INSERT INTO mfq.source_rights_reviews (
  source_id, review_status, permitted_use_scopes,
  reviewed_at_utc, reviewed_by, basis_url, review_notes
)
SELECT
  b.source_id,
  'restricted',
  ARRAY[]::text[],
  now(),
  'AI-assisted conservative triage; human sign-off pending',
  b.evidence_url,
  b.review_notes
FROM blocked_sources b
WHERE NOT EXISTS (
  SELECT 1
  FROM mfq.source_rights_reviews existing
  WHERE existing.source_id = b.source_id
    AND existing.review_status = 'restricted'
    AND existing.basis_url = b.evidence_url
    AND existing.review_notes = b.review_notes
);

UPDATE mfq.research_sources s
SET enabled = false,
    preferred_use = 'Audit/reference only; excluded from Match-Factor model training and commercial prediction use.',
    limitations = CASE
      WHEN s.limitations ILIKE '%Disabled by structured source-rights review:%' THEN s.limitations
      ELSE concat_ws(' ', nullif(btrim(s.limitations), ''),
        'Disabled by structured source-rights review: published terms do not grant the required Match-Factor collection/storage/model-training/prediction/public-output/commercial-use scope.')
    END
WHERE s.source_name IN (
  'football-data.co.uk Historical Results and Odds',
  'TennisMyLife Match Database',
  'Volleyball API Free Results Feed',
  'LiveScores Football Results Archive',
  'NBA Official Injury Report',
  'NBA.com Game Recaps',
  'NBA.com Stats',
  'Flashscore',
  'UEFA.com'
);
