import postgres from "npm:postgres@3.4.5";

const dbUrl = Deno.env.get("SUPABASE_DB_URL");
if (!dbUrl) throw new Error("Database service is unavailable");
const db = postgres(dbUrl, { ssl: "require", max: 2, idle_timeout: 20, connect_timeout: 10 });
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-ai-hub-db-token",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Content-Type": "application/json",
  "Cache-Control": "no-store",
};
const encoder = new TextEncoder();
const DIRECTIONS = new Set([
  "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
  "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB",
]);

function reply(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: cors });
}
function fail(message: string, status = 400): never {
  const error = new Error(message);
  (error as Error & { status?: number }).status = status;
  throw error;
}
function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function boundedText(value: unknown, name: string, max: number, allowEmpty = false): string {
  if (typeof value !== "string" || value.length > max || (!allowEmpty && !value.trim())) {
    fail(`${name} must be a ${allowEmpty ? "string" : "non-empty string"} (max ${max})`);
  }
  return value.trim();
}
async function sha256(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(value));
  return Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return reply({ error: "POST required" }, 405);
  try {
    const rawToken = req.headers.get("x-ai-hub-db-token") ?? "";
    if (!/^[0-9a-f]{64}$/i.test(rawToken)) return reply({ error: "Unauthorized" }, 401);
    const tokenHash = await sha256(rawToken);
    const auth = await db`SELECT 1 FROM public.ai_hub_migration_auth
      WHERE token_hash = ${tokenHash} AND expires_at > now() LIMIT 1`;
    if (auth.length !== 1) return reply({ error: "Unauthorized" }, 401);

    const rawBody = await req.text();
    if (encoder.encode(rawBody).length > 256_000) return reply({ error: "Payload too large" }, 413);
    const body = JSON.parse(rawBody);
    if (!isRecord(body)) fail("Invalid request");
    const direction = boundedText(body.direction, "direction", 32).toUpperCase();
    if (!DIRECTIONS.has(direction)) fail("Unsupported Match-Factor direction");
    const competition = boundedText(body.competition_code, "competition_code", 32);
    const query = boundedText(body.query, "query", 500);
    if (!Array.isArray(body.results) || body.results.length > 8) fail("results must be an array of at most 8 items");

    let inserted = 0;
    let duplicates = 0;
    await db.begin(async tx => {
      for (let i = 0; i < body.results.length; i++) {
        const item = body.results[i];
        if (!isRecord(item)) fail(`results[${i}] must be an object`);
        const title = boundedText(item.title ?? "", "title", 500, true);
        const snippet = boundedText(item.content ?? "", "content", 6000, true);
        const publishedDate = boundedText(item.published_date ?? "", "published_date", 80, true);
        const url = boundedText(item.url, "url", 2048);
        let parsed: URL;
        try { parsed = new URL(url); } catch { fail("Invalid result URL"); }
        if (parsed.protocol !== "https:" || !parsed.hostname) fail("Result URLs must use HTTPS");
        const score = item.score == null ? null : item.score;
        if (score !== null && (typeof score !== "number" || !Number.isFinite(score) || score < 0 || score > 1)) {
          fail("Search score must be between 0 and 1");
        }
        const domain = parsed.hostname.toLowerCase();
        const dedupeKey = await sha256(`${direction}|https://${domain}${parsed.pathname}`);
        const payloadHash = await sha256(JSON.stringify({
          direction, competition, query, url, title, snippet, publishedDate, score,
        }));
        const rows = await tx`
          INSERT INTO mfq.tavily_discovery_candidates (
            direction, competition_code, query_text, result_url, source_domain,
            title, snippet, published_date, search_score, dedupe_key, payload_sha256
          ) VALUES (
            ${direction}, ${competition}, ${query}, ${url}, ${domain},
            ${title}, ${snippet}, ${publishedDate}, ${score}, ${dedupeKey}, ${payloadHash}
          )
          ON CONFLICT (dedupe_key) DO NOTHING
          RETURNING candidate_id
        `;
        if (rows.length) inserted++;
        else duplicates++;
      }
    });
    return reply({ ok: true, inserted, duplicates, direction });
  } catch (error) {
    const status = (error as Error & { status?: number }).status ?? 422;
    return reply({ error: error instanceof Error ? error.message : "Discovery ingest failed" }, status);
  }
});
