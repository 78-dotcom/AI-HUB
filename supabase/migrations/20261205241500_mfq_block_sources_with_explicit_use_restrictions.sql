-- Put sources with unresolved intended-use permissions on an operational hold.
-- This migration does NOT create rights decisions. Only an authorized human
-- reviewer may insert an approved/restricted/rejected row into the append-only
-- source_rights_reviews log. Until then, these sources remain unreviewed and
-- prediction_eligible_sources excludes them by default.
--
-- The notes below are preliminary risk triage, not a legal determination.
-- They preserve the published-terms concerns and evidence links for the human
-- reviewer. Disabling ingestion is a conservative operational safeguard only.

UPDATE mfq.research_sources s
SET enabled = false,
    preferred_use = 'Operational hold pending authorized human rights review; audit/reference only until explicitly cleared.',
    limitations = CASE
      WHEN s.limitations ILIKE '%Operational hold pending human rights review:%' THEN s.limitations
      ELSE concat_ws(' ', nullif(btrim(s.limitations), ''),
        'Operational hold pending human rights review: intended Match-Factor collection, storage, model-training, prediction, public-output and commercial-use scopes have not been cleared. Preliminary terms-risk note: ',
        CASE s.source_name
          WHEN 'football-data.co.uk Historical Results and Odds' THEN
            'Publisher fair-use policy appears limited to private individual personal betting or academic research and excludes commercial and AI data-training projects; verify current terms and seek permission if needed. Evidence: https://www.football-data.co.uk/contact.php'
          WHEN 'TennisMyLife Match Database' THEN
            'Published dataset terms appear limited to personal, educational and non-commercial research; commercial model training and monetized predictions may require express written permission. Verify current terms. Evidence: https://github.com/Tennismylife/TML-Database'
          WHEN 'Volleyball API Free Results Feed' THEN
            'Published API terms appear to restrict bulk downloads used to rebuild provider databases or competing products; verify whether persistent history and model training are covered by the applicable plan. Evidence: https://volleyballapi.com/terms'
          WHEN 'Flashscore' THEN
            'Livesport terms appear to restrict commercial use, automated requests, scraping, aggregation and substantial database extraction without express consent. Evidence: https://www.flashscore.com/terms-of-use/'
          WHEN 'UEFA.com' THEN
            'UEFA terms appear to restrict systematic database collection, automated scraping and use of content to develop or train software/models without permission. Evidence: https://www.uefa.com/termsconditions/'
          WHEN 'LiveScores Football Results Archive' THEN
            'Published terms appear to restrict commercial reuse, data mining and automated extraction without a licence. Evidence: https://www.livescores.com/terms/'
          WHEN 'NBA Official Injury Report' THEN
            'NBA.com Terms of Use Section 9 appears to restrict NBA Statistics use in gambling activity, commercial products and regularly updated statistical databases without express consent. Evidence: https://www.nba.com/termsofuse'
          WHEN 'NBA.com Game Recaps' THEN
            'NBA.com Terms of Use appears to restrict public/commercial reuse and gambling-related use of NBA Statistics without express written permission. Evidence: https://www.nba.com/termsofuse'
          WHEN 'NBA.com Stats' THEN
            'NBA.com Terms of Use Section 9 appears to restrict NBA Statistics use in gambling activity, commercial products and regularly updated statistical databases without express consent. Evidence: https://www.nba.com/termsofuse'
        END)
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
