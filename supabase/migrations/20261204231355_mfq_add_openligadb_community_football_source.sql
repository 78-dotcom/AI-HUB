-- Register OpenLigaDB as a separately owned community source for football result corroboration.
-- ODbL 1.0 permits commercial use subject to attribution and share-alike obligations.
-- Community-entered data has no editorial review; this source must never be used alone.
with owner as (
  insert into mfq.source_owner_registry
    (owner_key, owner_name, verification_basis, notes)
  values (
    'openligadb_project',
    'OpenLigaDB Project',
    'Official OpenLigaDB data licence (ODbL 1.0), API documentation and terms: https://openligadb.de/en/license ; https://api.openligadb.de/index.html ; https://www.openligadb.de/en/terms-of-use',
    'Separate community-maintained project from OpenFootball. OpenLigaDB states that match data is entered and maintained by registered users and is not imported from third-party databases; there is no editorial review or accuracy warranty. Treat as a secondary community source only. Use for corroboration only when the exact match, teams, date and final result agree with another independent owner. Follow ODbL 1.0 attribution and share-alike obligations for database redistribution. API fair-use: poll last-change endpoints, cache centrally, limit live polling to no more than one request every 30-60 seconds per league, use backoff for 429/5xx. No logos or third-party images.'
  )
  on conflict (owner_key) do update set
    owner_name = excluded.owner_name,
    verification_basis = excluded.verification_basis,
    notes = excluded.notes,
    reviewed_at_utc = now()
  returning upstream_owner_id
)
insert into mfq.research_sources
  (source_name, sport_scope, source_type, base_url, languages, access_mode,
   reliability_tier, preferred_use, limitations, enabled, reviewed_at_utc,
   upstream_owner_id)
select
  'OpenLigaDB Community Match Results',
  array['FOOTBALL']::text[],
  'community',
  'https://api.openligadb.de',
  array['en','de']::text[],
  'public_api',
  'C_community',
  'Community-entered football fixtures and final scores for selected leagues/seasons; secondary corroboration of OpenFootball and official league/club results only.',
  'User-entered data with no editorial review; coverage varies by competition/season and may contain errors or omissions. Not suitable as a sole truth source. ODbL 1.0 requires attribution and share-alike when redistributing a modified database; no rights to team logos, crests or externally hosted images. Follow API fair-use and cache centrally. Do not infer xG, lineups, player statistics, injuries or odds from this feed.',
  true,
  now(),
  owner.upstream_owner_id
from owner
on conflict (source_name) do update set
  sport_scope = excluded.sport_scope,
  source_type = excluded.source_type,
  base_url = excluded.base_url,
  languages = excluded.languages,
  access_mode = excluded.access_mode,
  reliability_tier = excluded.reliability_tier,
  preferred_use = excluded.preferred_use,
  limitations = excluded.limitations,
  enabled = true,
  reviewed_at_utc = now(),
  upstream_owner_id = excluded.upstream_owner_id;
