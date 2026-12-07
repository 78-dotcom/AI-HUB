-- Fail closed: no source may remain enabled for automated ingestion without documented rights clearance.
UPDATE mfq.research_sources
SET enabled = false,
    rights_notes = CASE
      WHEN source_name ILIKE '%NBA.com%' OR source_name = 'NBA Official Injury Report' THEN
        'DISABLED pending written permission. NBA.com Terms of Use restrict statistics to legitimate news reporting/private non-commercial use and prohibit gambling-related/commercial use without permission. Reviewed 2026-12-07: https://www.nba.com/termsofuse'
      WHEN source_name ILIKE '%NHL.com%' OR source_name ILIKE '%NHL EDGE%' THEN
        'DISABLED pending written permission. NHL Terms of Service restrict content to personal/non-commercial use and prohibit automated scraping/harvesting without authorization. Reviewed 2026-12-07: https://www.nhl.com/info/terms-of-service'
      WHEN source_name ILIKE '%FIVB%' OR source_name ILIKE '%Volleyball World%' THEN
        'DISABLED pending written permission. FIVB terms restrict copying/exploitation of official content without prior written consent. Reviewed 2026-12-07: https://www.fivb.com/terms-of-use/'
      WHEN source_name ILIKE '%KHL Webcaster%' OR source_name ILIKE '%KHL.ru%' THEN
        'DISABLED pending documented authorization for automated collection and commercial betting analysis. No rights evidence currently recorded.'
      WHEN source_name = 'nflverse Historical NFL Data' THEN
        'DISABLED pending dataset-level provenance review. nflverse states most non-FTN datasets are CC BY 4.0, while FTN data is CC BY-SA 4.0; current registry maps this row to the NFL owner, so it cannot count as independent from NFL official data. Reviewed 2026-12-07: https://github.com/nflverse'
      ELSE
        concat_ws(' | ', NULLIF(btrim(rights_notes), ''),
          'DISABLED pending documented rights clearance for automated commercial/betting analysis; not eligible for ingestion or verification.')
    END,
    rights_reviewed_at_utc = CASE
      WHEN source_name ILIKE '%NBA.com%' OR source_name = 'NBA Official Injury Report'
        OR source_name ILIKE '%NHL.com%' OR source_name ILIKE '%NHL EDGE%'
        OR source_name ILIKE '%FIVB%' OR source_name ILIKE '%Volleyball World%'
      THEN clock_timestamp()
      ELSE rights_reviewed_at_utc
    END
WHERE rights_cleared IS NOT TRUE;

-- Rights are cleared by provider terms, but these APIs remain disabled until a server-side key and source lineage are configured.
UPDATE mfq.research_sources
SET rights_cleared = true,
    enabled = false,
    rights_reviewed_at_utc = clock_timestamp(),
    rights_notes = 'Commercial use is permitted under CFBD Terms of Use effective 2026-08-12; private caching/storage, historical analysis, backtesting, model training and derived commercial predictions are allowed. Raw API data may not be redistributed as a dataset/feed; API key is tied to a verified email and must remain server-side; third-party logos/names/likeness rights are not granted. Free key available, quota applies. Do not enable until key and ingestion adapter are configured. https://collegefootballdata.com/terms ; https://collegefootballdata.com/key'
WHERE source_name = 'CollegeFootballData.com Historical Games API';

UPDATE mfq.research_sources
SET rights_cleared = true,
    enabled = false,
    rights_reviewed_at_utc = clock_timestamp(),
    rights_notes = 'AcesAPI terms permit commercial use on the free plan, including private storage, backtesting, model training and derived forecasts; raw feed resale/redistribution is prohibited. Free tier is 500 credits/month and requires a verified-email API key. Provider says results come from public data, but underlying source lineage is not disclosed; do not count as independent corroboration until source-level lineage is documented. https://acesapi.com/docs/usage-rights ; https://acesapi.com/pricing'
WHERE source_name = 'AcesAPI';

-- A 2019 CC0 volleyball teaching dataset has no row-level upstream owner mapping and cannot support current-season verification.
UPDATE mfq.research_sources
SET enabled = false,
    rights_notes = concat_ws(' | ', NULLIF(btrim(rights_notes), ''),
      'DISABLED: 2019-only dataset; no row-level upstream owner mapping; not eligible for current-season last-20 or three-source verification.')
WHERE source_name = 'UW-Madison STAT 240 NCAA Division I Women''s Volleyball 2019 Results Dataset';
