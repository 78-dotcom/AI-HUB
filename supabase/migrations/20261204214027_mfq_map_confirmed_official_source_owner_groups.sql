-- Add only source-owner groups that were reviewed against official ownership.
-- These mappings collapse official league sub-brands and hosted feeds into one
-- upstream owner; they must never count as separate corroborating sources.
INSERT INTO mfq.source_owner_registry (owner_key, owner_name, verification_basis, notes)
VALUES
 ('khl_league', 'Kontinental Hockey League', 'Official KHL domain and KHL mobile API provenance', 'KHL.ru and the KHL Webcaster API are treated as the same KHL upstream data owner; do not count them as independent confirmations.'),
 ('mlb_league', 'Major League Baseball', 'Official MLB Stats and Baseball Savant / Statcast ownership', 'MLB.com Stats and Baseball Savant / Statcast are MLB-operated data products; count once.'),
 ('nba_league', 'National Basketball Association', 'Official NBA domains and organizational ownership', 'NBA.com Stats, NBA game recaps and NBA official injury report are one owner group. NBA terms restrict gambling-related use; owner registration does not grant data-use rights.'),
 ('nhl_league', 'National Hockey League', 'Official NHL domain and organizational ownership', 'NHL.com Stats and NHL EDGE are one owner group. Owner registration does not grant automated collection rights.')
ON CONFLICT (owner_key) DO UPDATE SET
 owner_name = EXCLUDED.owner_name,
 verification_basis = EXCLUDED.verification_basis,
 notes = EXCLUDED.notes;

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'nba_league'
  AND s.source_name IN ('NBA.com Stats', 'NBA Official Injury Report', 'NBA.com Game Recaps');

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'nhl_league'
  AND s.source_name IN ('NHL.com Stats', 'NHL EDGE');

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'khl_league'
  AND s.source_name IN ('KHL.ru', 'KHL Webcaster Keyless API');

UPDATE mfq.research_sources s
SET upstream_owner_id = o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key = 'mlb_league'
  AND s.source_name IN ('MLB Official Stats', 'MLB Statcast / Baseball Savant');
