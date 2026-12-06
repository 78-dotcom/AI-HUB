insert into mfq.source_owner_registry
  (owner_key, owner_name, verification_basis, notes)
values
  (
    'openfootball_project',
    'OpenFootball Project',
    'Official OpenFootball football.json repository identifies its schema, data and scripts as public domain and provides a CC0-1.0 LICENSE.md: https://github.com/openfootball/football.json and https://github.com/openfootball/football.json/blob/master/LICENSE.md.',
    'Maps only the OpenFootball football.json dataset. CC0 does not clear rights in unrelated third-party materials. Use is limited to the dataset''s fixtures and final results; it does not supply xG, lineups, player statistics or odds. Preserve the source URL and retrieval timestamp.'
  )
on conflict (owner_key) do nothing;

update mfq.research_sources s
set upstream_owner_id = r.upstream_owner_id,
    preferred_use = 'CC0 historical fixtures and final results only; use for identity and result cross-checks, never as a complete current prediction feed.',
    limitations = concat_ws(' ', nullif(btrim(s.limitations), ''),
      'Reviewed 2026-12-05: official OpenFootball football.json repository publishes the dataset under CC0-1.0. Mapping identifies the OpenFootball dataset publisher only; it does not establish a second independent source or clear unrelated third-party materials.')
from mfq.source_owner_registry r
where r.owner_key = 'openfootball_project'
  and s.source_name = 'OpenFootball Public Domain Results and Fixtures';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis pending written rights and provenance clearance.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05 pending written permission. Published LiveScore terms restrict the platforms to domestic/private use, prohibit commercial/business reuse without a licence, and prohibit data mining, robots or similar extraction methods.')
where source_name = 'LiveScores Football Results Archive';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis until row-level dataset provenance and applicable third-party rights are confirmed.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05. Publisher terms permit commercial analysis only for PlayerWON-created datasets and explicitly exclude underlying third-party materials; current stored rows do not preserve sufficient row-level evidence to establish which rights apply.')
where source_name = 'PlayerWON NHL Game Log';

update mfq.research_sources
set enabled = false,
    preferred_use = 'Audit/reference only; not eligible for Match-Factor betting analysis pending rights and provenance review.',
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled 2026-12-05 pending source-specific rights clearance and row-level provenance review.')
where source_name in (
  'Silasporta KHL Schedule Archive',
  'TennisExplorer Results Archive',
  'Volleyball.it Results Archive'
);
