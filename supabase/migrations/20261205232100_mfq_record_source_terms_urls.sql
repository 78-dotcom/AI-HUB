update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary license reference: https://github.com/openfootball/football.json/blob/master/LICENSE.md.')
where source_name = 'OpenFootball Public Domain Results and Fixtures'
  and position('https://github.com/openfootball/football.json/blob/master/LICENSE.md' in limitations)=0;

update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary terms reference: https://www.livescores.com/terms/.')
where source_name = 'LiveScores Football Results Archive'
  and position('https://www.livescores.com/terms/' in limitations)=0;

update mfq.research_sources
set limitations = concat_ws(' ', nullif(btrim(limitations), ''),
  'Primary data-use reference: https://www.playerwon.ca/data-use/.')
where source_name = 'PlayerWON NHL Game Log'
  and position('https://www.playerwon.ca/data-use/' in limitations)=0;
