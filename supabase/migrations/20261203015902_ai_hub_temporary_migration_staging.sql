
CREATE TABLE IF NOT EXISTS public.ai_hub_migration_auth (
  token_hash text PRIMARY KEY,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.ai_hub_migration_runs (
  migration_id uuid PRIMARY KEY,
  expected_counts jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.ai_hub_migration_stage (
  migration_id uuid NOT NULL REFERENCES public.ai_hub_migration_runs(migration_id) ON DELETE CASCADE,
  table_name text NOT NULL,
  row_index bigint NOT NULL,
  row_data jsonb NOT NULL,
  PRIMARY KEY (migration_id, table_name, row_index)
);
ALTER TABLE public.ai_hub_migration_auth ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_hub_migration_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_hub_migration_stage ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.ai_hub_migration_auth, public.ai_hub_migration_runs, public.ai_hub_migration_stage FROM PUBLIC, anon, authenticated, service_role;
INSERT INTO public.ai_hub_migration_auth(token_hash, expires_at)
VALUES ('12ceb48180ca2aa1eb691c97008854de7b7dae4d38689ad79b5c983e5a0c7de1', now() + interval '24 hours');
