with owner as (
  insert into mfq.source_owner_registry
    (owner_key, owner_name, verification_basis, notes)
  values (
    'wikipedia_community',
    'Wikipedia community contributors',
    'Wikipedia 2025–26 Borussia Mönchengladbach season page is licensed CC BY-SA 4.0; its 34-match details table cites Kicker match reports row by row. License: https://creativecommons.org/licenses/by-sa/4.0/ ; reuse guidance: https://en.wikipedia.org/wiki/Wikipedia:Reusing_Wikipedia_content',
    'Candidate third-owner source for score-only corroboration. Independent community-edited compilation; no direct import from OpenLigaDB or OpenFootball identified in the reviewed page. Preserve attribution and share-alike obligations. Use only score/date/team facts from cited match rows; no article prose, logos or images. Page revision 1360431319. Source independence remains provisional until exact row-level comparison and provenance review; do not enable for verified views before that review.'
  )
  on conflict (owner_key) do update set
    owner_name=excluded.owner_name,
    verification_basis=excluded.verification_basis,
    notes=excluded.notes,
    reviewed_at_utc=now()
  returning upstream_owner_id
)
insert into mfq.research_sources
  (source_name,sport_scope,source_type,base_url,languages,access_mode,
   reliability_tier,preferred_use,limitations,enabled,reviewed_at_utc,upstream_owner_id)
select
  'Wikipedia 2025-26 Borussia Mönchengladbach Season Match Details',
  array['FOOTBALL']::text[],
  'community',
  'https://en.wikipedia.org/wiki/2025%E2%80%9326_Borussia_M%C3%B6nchengladbach_season',
  array['en']::text[],
  'public_web',
  'C_community',
  'Candidate third-owner corroboration of Bundesliga final scores for the 2025/26 season; only match-detail rows with explicit citations. CC BY-SA 4.0 attribution and share-alike required.',
  'Community-edited, not an official results feed. Match rows cite Kicker reports; verify every date, home/away orientation and score against canonical event keys. No xG, shots, lineups, player statistics, odds, logos or images. Do not count this source as independent if row provenance is shown to derive from an already-counted owner. Not enabled until pilot comparison and provenance review are complete.',
  false,
  now(),
  owner.upstream_owner_id
from owner
on conflict (source_name) do update set
  sport_scope=excluded.sport_scope,
  source_type=excluded.source_type,
  base_url=excluded.base_url,
  languages=excluded.languages,
  access_mode=excluded.access_mode,
  reliability_tier=excluded.reliability_tier,
  preferred_use=excluded.preferred_use,
  limitations=excluded.limitations,
  enabled=false,
  reviewed_at_utc=now(),
  upstream_owner_id=excluded.upstream_owner_id;
