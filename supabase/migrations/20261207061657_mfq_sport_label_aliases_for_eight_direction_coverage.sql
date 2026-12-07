-- Normalize source-system sport labels for the Match-Factor eight-direction model.
-- American football combines NFL and NCAA; association football also includes
-- the legacy MAJOR_FOOTBALL label. This does not merge the underlying entities.
create or replace function mfq.mfq_sport_labels(p_sport text)
returns text[]
language sql
immutable
security invoker
set search_path = ''
as $function$
  select case pg_catalog.upper(p_sport)
    when 'AMERICAN_FOOTBALL' then array[
      'AMERICAN_FOOTBALL',
      'AMERICAN_FOOTBALL_NFL_NCAA',
      'NFL',
      'NCAA_FOOTBALL'
    ]::text[]
    when 'FOOTBALL' then array['FOOTBALL','MAJOR_FOOTBALL']::text[]
    else array[pg_catalog.upper(p_sport)]::text[]
  end;
$function$;

revoke all on function mfq.mfq_sport_labels(text) from public, authenticated, service_role;
grant execute on function mfq.mfq_sport_labels(text) to anon;

do $migration$
declare
  v_definition text;
begin
  v_definition := pg_catalog.pg_get_functiondef(
    'public.mfq_read_research_bundle(text,timestamptz,integer,integer,text[],text[])'::regprocedure
  );
  v_definition := replace(
    v_definition,
    'pg_catalog.upper(o.sport) = pg_catalog.upper(p_sport)',
    'pg_catalog.upper(o.sport) = any(mfq.mfq_sport_labels(p_sport))'
  );
  v_definition := replace(
    v_definition,
    'pg_catalog.upper(h.sport) = pg_catalog.upper(p_sport)',
    'pg_catalog.upper(h.sport) = any(mfq.mfq_sport_labels(p_sport))'
  );
  execute v_definition;
end;
$migration$;