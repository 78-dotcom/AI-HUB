-- Preserve the event-trigger binding while removing unnecessary RPC execution rights.
REVOKE ALL ON FUNCTION public.rls_auto_enable()
FROM PUBLIC, anon, authenticated, service_role;
