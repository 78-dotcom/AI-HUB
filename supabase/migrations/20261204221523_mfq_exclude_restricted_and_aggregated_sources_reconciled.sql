-- Do not treat aggregated convenience exports or NBA-owned sources as
-- eligible betting-analysis evidence without row-level provenance/permission.

update mfq.research_sources
set upstream_owner_id = null,
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Not eligible as an independent upstream owner: convenience export aggregates ESPN and other providers; no row-level upstream source is preserved. Retained for audit only.'),
    preferred_use = 'Audit/reference only; not eligible for independent corroboration.'
where source_name = 'Sportsleader Data Releases';

update mfq.research_sources
set enabled = false,
    limitations = concat_ws(' ', nullif(btrim(limitations), ''),
      'Disabled for Match-Factor betting analysis pending explicit rights clearance; official NBA-owned source is subject to NBA terms restricting gambling-related use. Retained for audit only.'),
    preferred_use = 'Reference only; not eligible for Match-Factor betting analysis pending rights clearance.'
where source_name in ('NBA Official Injury Report', 'NBA.com Game Recaps', 'NBA.com Stats');

delete from mfq.source_owner_registry
where owner_key = 'sportsleader_walrusquant'
  and not exists (
    select 1 from mfq.research_sources s
    where s.upstream_owner_id = source_owner_registry.upstream_owner_id
  );
