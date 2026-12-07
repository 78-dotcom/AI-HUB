-- Record the verified dataset creator/publisher identity, without treating
-- publisher identity as proof of independent upstream match-data lineage.
with owner_row as (
  insert into mfq.source_owner_registry (
    upstream_owner_id, owner_key, owner_name, verification_basis, reviewed_at_utc, notes
  )
  values (
    gen_random_uuid(),
    'football_charts_devetak',
    'Damir Devetak / Football Charts',
    'NLM Dataset Catalog identifies Damir Devetak as contributor and Football Charts (football-charts.com) as affiliation for DOI 10.5281/zenodo.23348754; dataset metadata states CC BY 4.0.',
    pg_catalog.now(),
    'Creator/publisher identity is verified. This does NOT establish independent upstream lineage for every match result; do not count as an independent confirmation until row-level source lineage and match overlap are reviewed. Preserve CC BY 4.0 attribution: Data by football-charts.com.'
  )
  on conflict (owner_key) do update
    set owner_name = excluded.owner_name,
        verification_basis = excluded.verification_basis,
        reviewed_at_utc = excluded.reviewed_at_utc,
        notes = excluded.notes
  returning upstream_owner_id
)
update mfq.research_sources
set upstream_owner_id = (select upstream_owner_id from owner_row)
where source_id = 'c7e3f5b9-f706-4233-88b7-6ceb1e1cf762'::uuid
  and base_url = 'https://doi.org/10.5281/zenodo.23348754'
  and upstream_owner_id is null;