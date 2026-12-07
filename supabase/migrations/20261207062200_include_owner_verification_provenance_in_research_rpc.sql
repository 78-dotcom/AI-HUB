-- Include source-owner verification basis and notes so the QC layer can
-- distinguish verified ownership from provisional or lineage-unclear owners.
do $migration$
declare
  v_definition text;
begin
  v_definition := pg_catalog.pg_get_functiondef(
    'public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure
  );
  v_definition := replace(
    v_definition,
    'own.owner_key, own.owner_name,',
    'own.owner_key, own.owner_name, own.verification_basis, own.notes as owner_notes,'
  );
  execute v_definition;
end;
$migration$;