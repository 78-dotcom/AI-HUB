-- Add official upstream owner mappings for the remaining reviewed league/tour sources.
INSERT INTO mfq.source_owner_registry (owner_key, owner_name, verification_basis, notes)
VALUES
 ('atp_tour', 'ATP Tour', 'Official ATP Tour statistics domain', 'Official ATP Tour source owner; distinct from WTA and ITF.'),
 ('itf', 'International Tennis Federation', 'Official ITF domain', 'Official ITF source owner; distinct from ATP and WTA.'),
 ('wta_tour', 'WTA Tour', 'Official WTA statistics domain', 'Official WTA source owner; distinct from ATP and ITF.'),
 ('cfp', 'College Football Playoff', 'Official College Football Playoff domain', 'CFP rankings publisher; separate from NCAA and NFL.'),
 ('ncaa', 'National Collegiate Athletic Association', 'Official NCAA.com scoreboard domain', 'NCAA official scoreboard source owner.'),
 ('nfl', 'National Football League', 'Official NFL schedule and statistics domain', 'NFL official schedule/statistics source owner.'),
 ('uefa', 'Union of European Football Associations', 'Official UEFA.com domain', 'UEFA official competition source owner.'),
 ('fivb', 'Fédération Internationale de Volleyball', 'Official FIVB VIS service and Volleyball World official schedule relationship', 'FIVB VIS and Volleyball World schedule are treated as one upstream FIVB data owner, not two independent confirmations.')
ON CONFLICT (owner_key) DO UPDATE SET
 owner_name = EXCLUDED.owner_name,
 verification_basis = EXCLUDED.verification_basis,
 notes = EXCLUDED.notes;

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='atp_tour' AND s.source_name='ATP Tour Stats';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='itf' AND s.source_name='ITF Tennis';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='wta_tour' AND s.source_name='WTA Stats';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='cfp' AND s.source_name='College Football Playoff Official Rankings';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='ncaa' AND s.source_name='NCAA.com Football Scoreboard';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='nfl' AND s.source_name='NFL Official Schedule & Stats';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='uefa' AND s.source_name='UEFA.com';

UPDATE mfq.research_sources s SET upstream_owner_id=o.upstream_owner_id
FROM mfq.source_owner_registry o
WHERE o.owner_key='fivb' AND s.source_name IN ('FIVB VIS Public Web Service', 'Volleyball World Global Schedule');
