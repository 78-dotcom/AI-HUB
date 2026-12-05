-- Preserve the event-trigger binding while removing unnecessary RPC execution rights.
-- The helper may not exist on a newly provisioned Supabase project.
DO $$
BEGIN
    IF to_regprocedure('public.rls_auto_enable()') IS NOT NULL THEN
        EXECUTE 'REVOKE ALL ON FUNCTION public.rls_auto_enable() FROM PUBLIC, anon, authenticated, service_role';
    END IF;
END;
$$;
