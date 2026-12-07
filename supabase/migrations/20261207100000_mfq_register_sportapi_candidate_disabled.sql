-- Register the code-integrated SportAPI.ai adapter as a disabled candidate.
-- Its provider terms and underlying source lineage have not been reviewed.
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM mfq.research_sources
    WHERE source_name = 'SportAPI.ai Read-only Sports API'
  ) THEN
    INSERT INTO mfq.research_sources (
      source_name,
      sport_scope,
      source_type,
      base_url,
      access_mode,
      reliability_tier,
      preferred_use,
      limitations,
      enabled,
      rights_cleared,
      rights_reviewed_at_utc,
      rights_notes
    ) VALUES (
      'SportAPI.ai Read-only Sports API',
      ARRAY['NHL','NBA','FOOTBALL']::text[],
      'sports_api',
      'https://sportapi.ai/api',
      'registration',
      'D_unverified',
      'Disabled candidate only; requires provider terms, commercial-use and upstream-lineage review.',
      'API key required. No verified rights evidence or independent upstream-owner mapping. Do not fetch, ingest, verify or use for predictions.',
      false,
      false,
      NULL,
      'DISABLED pending documented commercial and automated-use permission, permitted caching/storage, and upstream source lineage. No owner mapping; not eligible for corroboration.'
    );
  ELSE
    UPDATE mfq.research_sources
    SET enabled = false,
        rights_cleared = false,
        rights_reviewed_at_utc = NULL,
        rights_notes = 'DISABLED pending documented commercial and automated-use permission, permitted caching/storage, and upstream source lineage. No owner mapping; not eligible for corroboration.'
    WHERE source_name = 'SportAPI.ai Read-only Sports API';
  END IF;
END
$$;
