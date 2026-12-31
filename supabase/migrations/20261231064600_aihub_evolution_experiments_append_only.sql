CREATE OR REPLACE FUNCTION public.prevent_aihub_evolution_experiment_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $$
BEGIN
  RAISE EXCEPTION 'aihub_evolution_experiments is append-only; % is not permitted', TG_OP
    USING ERRCODE = '55000';
END;
$$;

REVOKE ALL ON FUNCTION public.prevent_aihub_evolution_experiment_mutation() FROM PUBLIC;

DROP TRIGGER IF EXISTS aihub_evolution_experiments_no_mutation
  ON public.aihub_evolution_experiments;
CREATE TRIGGER aihub_evolution_experiments_no_mutation
  BEFORE UPDATE OR DELETE ON public.aihub_evolution_experiments
  FOR EACH ROW EXECUTE FUNCTION public.prevent_aihub_evolution_experiment_mutation();

DROP TRIGGER IF EXISTS aihub_evolution_experiments_no_truncate
  ON public.aihub_evolution_experiments;
CREATE TRIGGER aihub_evolution_experiments_no_truncate
  BEFORE TRUNCATE ON public.aihub_evolution_experiments
  FOR EACH STATEMENT EXECUTE FUNCTION public.prevent_aihub_evolution_experiment_mutation();

REVOKE UPDATE, DELETE, TRUNCATE
  ON TABLE public.aihub_evolution_experiments
  FROM service_role, anon, authenticated;
