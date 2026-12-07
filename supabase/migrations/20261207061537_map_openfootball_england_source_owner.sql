-- The England season dataset is hosted in the OpenFootball Project's own
-- GitHub organization/repository; it is the same upstream owner as the
-- general OpenFootball football.json source, not an independent source.
update mfq.research_sources
set upstream_owner_id = '374cea6d-db35-42c3-9e93-af7ca5da1b1a'::uuid
where source_id = '3180465d-c3da-4b1f-9097-6443564cce83'::uuid
  and upstream_owner_id is null
  and base_url like 'https://github.com/openfootball/england/%';