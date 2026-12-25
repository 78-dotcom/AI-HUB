import { createClient } from "npm:@supabase/supabase-js@2";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL") ?? "";
const SERVICE_KEY =
  Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ??
  (() => {
    try {
      return JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") ?? "{}").default ?? "";
    } catch {
      return "";
    }
  })();

const admin = createClient(SUPABASE_URL, SERVICE_KEY, {
  auth: { autoRefreshToken: false, persistSession: false },
  db: { schema: "public" },
});

const encoder = new TextEncoder();
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const SHA256_RE = /^[0-9a-f]{64}$/i;
const SPORTS = new Set(["NHL", "NBA", "KHL", "FOOTBALL", "TENNIS", "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"]);
const MAX_BODY_BYTES = 256_000;

function json(data: unknown, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function requiredString(value: unknown, name: string, max = 500): string {
  if (typeof value !== "string" || !value.trim() || value.length > max) {
    throw new Error(`${name} must be a non-empty string (max ${max})`);
  }
  return value.trim();
}

function timestamp(value: unknown, name: string): number {
  const raw = requiredString(value, name, 80);
  if (!/(Z|[+-]\d{2}:\d{2})$/i.test(raw)) throw new Error(`${name} must include a timezone`);
  const parsed = Date.parse(raw);
  if (!Number.isFinite(parsed)) throw new Error(`${name} is not a valid timestamp`);
  return parsed;
}

function sourceEvidence(value: unknown, cutoffMs: number) {
  if (!Array.isArray(value) || value.length !== 2) {
    throw new Error("every fact requires exactly one primary and one independent control source");
  }
  const evidence = value.map((raw, index) => {
    if (!isRecord(raw)) throw new Error(`data_sources[${index}] must be an object`);
    const sourceId = requiredString(raw.source_id, `data_sources[${index}].source_id`, 36);
    if (!UUID_RE.test(sourceId)) throw new Error(`data_sources[${index}].source_id must be a UUID`);
    const captured = timestamp(raw.captured_at_utc, `data_sources[${index}].captured_at_utc`);
    if (captured > cutoffMs) throw new Error("source snapshot cannot be later than its evidence cutoff");
    const url = requiredString(raw.url, `data_sources[${index}].url`, 1000);
    const parsed = new URL(url);
    if (parsed.protocol !== "https:") throw new Error("data source URLs must use HTTPS");
    return {
      source_id: sourceId,
      captured_at_utc: new Date(captured).toISOString(),
      url: parsed.toString(),
    };
  });
  const sourceIds = new Set(evidence.map((source) => source.source_id));
  if (sourceIds.size !== evidence.length) throw new Error("source evidence records must use distinct source IDs");
  if (sourceIds.size !== 2) {
    throw new Error("the 1+1 pair must contain exactly two distinct source records");
  }
  return evidence;
}

function probabilities(value: unknown): Record<string, number> {
  if (!isRecord(value) || Object.keys(value).length < 2 || Object.keys(value).length > 10) {
    throw new Error("probabilities must contain 2 to 10 outcomes");
  }
  const result: Record<string, number> = {};
  let total = 0;
  for (const [outcome, raw] of Object.entries(value)) {
    if (!outcome.trim() || typeof raw !== "number" || !Number.isFinite(raw) || raw < 0 || raw > 1) {
      throw new Error("probabilities must contain finite numeric values in [0,1]");
    }
    result[outcome] = raw;
    total += raw;
  }
  if (Math.abs(total - 1) > 1e-6) throw new Error("probabilities must sum to 1");
  return result;
}

function decimalOdds(value: unknown, outcomes: string[]): Record<string, number> {
  if (!isRecord(value) || Object.keys(value).length !== outcomes.length) {
    throw new Error("odds must contain the complete set of prediction outcomes");
  }
  const result: Record<string, number> = {};
  for (const outcome of outcomes) {
    const raw = value[outcome];
    if (typeof raw !== "number" || !Number.isFinite(raw) || raw <= 1) {
      throw new Error("decimal odds must be finite and greater than 1 for every outcome");
    }
    result[outcome] = raw;
  }
  if (Object.keys(value).some((key) => !outcomes.includes(key))) {
    throw new Error("odds outcomes must exactly match prediction outcomes");
  }
  return result;
}

function constantTimeHexEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

async function sha256Hex(value: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", encoder.encode(value));
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function authorize(req: Request): Promise<boolean> {
  const presented = req.headers.get("x-mfq-archive-key") ?? "";
  if (presented.length < 32 || presented.length > 256 || !SERVICE_KEY || !SUPABASE_URL) return false;
  const digest = await sha256Hex(presented);
  const { data, error } = await admin.rpc("mfq_archive_authorize", { p_secret_sha256: digest });
  return !error && data === true;
}

async function archivePrediction(payload: Record<string, unknown>) {
  const eventId = requiredString(payload.event_id, "event_id", 240);
  const sport = requiredString(payload.sport, "sport", 20).toUpperCase();
  if (!SPORTS.has(sport)) throw new Error("sport must be one of NHL, NBA, KHL, FOOTBALL, TENNIS, AMERICAN_FOOTBALL, VOLLEYBALL, MLB");
  const market = requiredString(payload.market, "market", 120);
  const modelName = requiredString(payload.model_name, "model_name", 120);
  const modelVersion = requiredString(payload.model_version, "model_version", 80);
  const kickoff = timestamp(payload.kickoff_utc, "kickoff_utc");
  const predicted = timestamp(payload.prediction_time_utc, "prediction_time_utc");
  const now = Date.now();
  if (predicted >= kickoff || now >= kickoff) throw new Error("prediction must be archived before kickoff");
  if (predicted > now + 30_000) throw new Error("prediction_time_utc cannot be in the future");
  const probs = probabilities(payload.probabilities);
  const sources = sourceEvidence(payload.data_sources, predicted);
  const hash = payload.feature_snapshot_sha256 == null ? null : requiredString(payload.feature_snapshot_sha256, "feature_snapshot_sha256", 64);
  if (hash !== null && !SHA256_RE.test(hash)) throw new Error("feature_snapshot_sha256 must be a SHA-256 hex digest");
  const notes = typeof payload.notes === "string" ? payload.notes.slice(0, 4000) : "";

  const { data, error } = await admin.rpc("mfq_archive_rpc", {
    p_action: "prediction",
    p_payload: {
      ...payload,
      event_id: eventId,
      sport,
      market,
      kickoff_utc: new Date(kickoff).toISOString(),
      prediction_time_utc: new Date(predicted).toISOString(),
      probabilities: probs,
      model_name: modelName,
      model_version: modelVersion,
      data_sources: sources,
      feature_snapshot_sha256: hash,
      notes,
    },
  });
  if (error) throw error;
  return data;
}

async function archiveOdds(payload: Record<string, unknown>) {
  const predictionId = requiredString(payload.prediction_id, "prediction_id", 36);
  if (!UUID_RE.test(predictionId)) throw new Error("prediction_id must be a UUID");
  const bookmaker = requiredString(payload.bookmaker, "bookmaker", 120);
  const sourceId = requiredString(payload.source_id, "source_id", 36);
  if (!UUID_RE.test(sourceId)) throw new Error("source_id must be a UUID");
  const sourceUrl = requiredString(payload.source_url, "source_url", 1000);
  const parsedSourceUrl = new URL(sourceUrl);
  if (parsedSourceUrl.protocol !== "https:") throw new Error("source_url must use HTTPS");
  const idempotencyKey = requiredString(payload.idempotency_key, "idempotency_key", 36);
  if (!UUID_RE.test(idempotencyKey)) throw new Error("idempotency_key must be a UUID");
  const captured = timestamp(payload.captured_at_utc, "captured_at_utc");
  if (captured > Date.now() + 30_000) throw new Error("captured_at_utc cannot be in the future");
  const sources = sourceEvidence(payload.data_sources, captured);
  if (!sources.some((source) => source.source_id === sourceId && source.url === parsedSourceUrl.toString())) {
    throw new Error("the bookmaker quote must be one member of the exact 1+1 evidence pair");
  }
  if (!isRecord(payload.odds)) throw new Error("odds must be a complete outcome object");
  for (const raw of Object.values(payload.odds)) {
    if (typeof raw !== "number" || !Number.isFinite(raw) || raw <= 1) {
      throw new Error("decimal odds must be finite and greater than 1");
    }
  }
  const { data, error } = await admin.rpc("mfq_archive_rpc", {
    p_action: "odds",
    p_payload: {
      ...payload,
      prediction_id: predictionId,
      bookmaker,
      source_id: sourceId,
      source_url: parsedSourceUrl.toString(),
      data_sources: sources,
      captured_at_utc: new Date(captured).toISOString(),
    },
  });
  if (error) throw error;
  return data;
}

async function archiveSettlement(payload: Record<string, unknown>) {
  const predictionId = requiredString(payload.prediction_id, "prediction_id", 36);
  if (!UUID_RE.test(predictionId)) throw new Error("prediction_id must be a UUID");
  const actual = requiredString(payload.actual, "actual", 120);
  const rule = requiredString(payload.settlement_rule, "settlement_rule", 500);
  const settled = timestamp(payload.settled_at_utc, "settled_at_utc");
  if (settled > Date.now() + 30_000) throw new Error("settled_at_utc cannot be in the future");
  const sources = sourceEvidence(payload.data_sources, settled);
  const { data, error } = await admin.rpc("mfq_archive_rpc", {
    p_action: "settlement",
    p_payload: {
      ...payload,
      prediction_id: predictionId,
      actual,
      settlement_rule: rule,
      data_sources: sources,
      settled_at_utc: new Date(settled).toISOString(),
    },
  });
  if (error) throw error;
  return data;
}

async function validateSources(payload: Record<string, unknown>) {
  const sport = requiredString(payload.sport, "sport", 20).toUpperCase();
  if (!SPORTS.has(sport)) throw new Error("unsupported sport for source validation");
  const cutoff = timestamp(payload.cutoff_utc, "cutoff_utc");
  if (cutoff > Date.now() + 30_000) throw new Error("cutoff_utc cannot be in the future");
  if (!Array.isArray(payload.evidence_pairs) || payload.evidence_pairs.length !== 6) {
    throw new Error("source validation requires exactly six factor evidence pairs");
  }
  const requiredKinds = new Set([
    "statistics_form", "lineups_injuries", "tactics_opponent",
    "motivation_psychology", "fatigue_schedule", "odds_movement",
  ]);
  const seenKinds = new Set<string>();
  const verifiedEvidence = [];
  for (const pair of payload.evidence_pairs) {
    if (!isRecord(pair)) throw new Error("each factor evidence pair must be an object");
    const evidenceKind = requiredString(pair.evidence_kind, "evidence_kind", 40);
    if (!requiredKinds.has(evidenceKind) || seenKinds.has(evidenceKind)) {
      throw new Error("evidence pairs must contain each of the six factor kinds exactly once");
    }
    seenKinds.add(evidenceKind);
    const sources = sourceEvidence(pair.data_sources, cutoff);
    const { data, error } = await admin.rpc("mfq_archive_rpc", {
      p_action: "validate_sources",
      p_payload: {
        sport,
        cutoff_utc: new Date(cutoff).toISOString(),
        evidence_kind: evidenceKind,
        data_sources: sources,
      },
    });
    if (error) throw error;
    if (!isRecord(data) || data.ok !== true || !Array.isArray(data.verified_sources) || data.verified_sources.length !== 2) {
      throw new Error("factor evidence pair did not pass the database source registry gate");
    }
    verifiedEvidence.push({
      evidence_kind: evidenceKind,
      verified_sources: data.verified_sources,
    });
  }
  if (seenKinds.size !== 6) throw new Error("all six factor evidence pairs are required");
  return {
    ok: true,
    action: "validate_sources",
    sport,
    cutoff_utc: new Date(cutoff).toISOString(),
    verified_evidence: verifiedEvidence,
    evidence_validation_passed: true,
    prediction_eligible: false,
  };
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return json({ error: "method_not_allowed" }, 405);
  const declaredLength = Number(req.headers.get("content-length") ?? "0");
  if (declaredLength > MAX_BODY_BYTES) return json({ error: "payload_too_large" }, 413);
  let raw = "";
  try {
    raw = await req.text();
    if (encoder.encode(raw).length > MAX_BODY_BYTES) return json({ error: "payload_too_large" }, 413);
    if (!(await authorize(req))) return json({ error: "unauthorized" }, 401);
    const body = JSON.parse(raw);
    if (!isRecord(body) || !isRecord(body.payload)) return json({ error: "invalid_request" }, 400);
    let result: unknown;
    switch (body.action) {
      case "prediction":
        return json({
          error: "prediction archival is disabled until calibration is independently audited and approved",
          prediction_eligible: false,
        }, 409);
      case "odds":
        result = await archiveOdds(body.payload);
        break;
      case "settlement":
        result = await archiveSettlement(body.payload);
        break;
      case "validate_sources":
        result = await validateSources(body.payload);
        break;
      case "health":
        const { data, error } = await admin.rpc("mfq_archive_rpc", { p_action: "health", p_payload: {} });
        if (error) throw error;
        result = data;
        break;
      default:
        return json({ error: "unsupported_action" }, 400);
    }
    return json(result);
  } catch (error) {
    const message = error instanceof Error ? error.message : "archive_error";
    return json({ error: message }, 422);
  }
});
