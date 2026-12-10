// PP911 Insights ingest. Deploy with JWT verification off, same as website-lead-capture:
//   supabase functions deploy insights-ingest --no-verify-jwt --project-ref wuwgvtjktppjueiykcww
// Apply docs/insights.sql first. The browser sends no privileged key.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import {createClient} from "npm:@supabase/supabase-js@2.57.4";
import {cityFromHeader, sanitizeBatch} from "./sanitize.mjs";

const origins = new Set(["https://plumbingparamedic911.com","https://www.plumbingparamedic911.com"]);

Deno.serve(async(req: Request) => {
  const origin = req.headers.get("origin");
  const headers = {
    "Content-Type":"application/json",
    "Access-Control-Allow-Origin": origin && origins.has(origin) ? origin : "https://plumbingparamedic911.com",
    "Access-Control-Allow-Headers":"content-type",
    "Access-Control-Allow-Methods":"GET, POST, OPTIONS",
    "Vary":"Origin"
  };
  const reply = (body: unknown, status = 200) => new Response(JSON.stringify(body), {status, headers});
  if(req.method === "OPTIONS") return reply({});
  if(req.method === "GET") return reply({ok:true, service:"insights-ingest", version:1});
  if(req.method !== "POST") return reply({ok:false, error:"Method not allowed"}, 405);
  if(!origin || !origins.has(origin)) return reply({ok:false, error:"Origin not allowed"}, 403);
  try {
    const raw = await req.text();
    if(raw.length > 32000) return reply({ok:false, error:"Request too large"}, 413);
    let body: unknown;
    try { body = JSON.parse(raw); } catch { return reply({ok:false, error:"Invalid JSON"}, 400); }
    const batch = sanitizeBatch(body);
    if(!batch.org || !batch.events.length) return reply({ok:false, error:"No valid events"}, 400);
    const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") || JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") || "{}").default;
    if(!key) return reply({ok:false, error:"Service unavailable"}, 503);
    const sb = createClient(Deno.env.get("SUPABASE_URL")!, key, {auth:{persistSession:false, autoRefreshToken:false}});
    const {data:org, error:orgError} = await sb.from("organizations").select("id").eq("slug", batch.org).eq("active", true).maybeSingle();
    if(orgError || !org) return reply({ok:false, error:"Unknown organization"}, 404);
    const ip = req.headers.get("cf-connecting-ip") || req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "unknown";
    const ipHash = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode("insights|" + ip)))).map(v => v.toString(16).padStart(2, "0")).join("");
    const {count, error:countError} = await sb.from("analytics_ingest_rate_limits").select("id", {count:"exact", head:true}).eq("ip_hash", ipHash).gte("created_at", new Date(Date.now() - 3600000).toISOString());
    if(countError) throw countError;
    if((count || 0) >= 120) return reply({ok:false, error:"Too many requests"}, 429);
    const {error:rateError} = await sb.from("analytics_ingest_rate_limits").insert({ip_hash:ipHash});
    if(rateError) throw rateError;
    const city = cityFromHeader(req.headers.get("cf-ipcity"));
    const rows = batch.events.map(event => ({...event, organization_id:org.id, city, lead_id:null}));
    const {error} = await sb.from("analytics_events").upsert(rows, {onConflict:"organization_id,event_id", ignoreDuplicates:true});
    if(error) throw error;
    return reply({ok:true, accepted:rows.length});
  } catch(e) {
    console.error("insights ingest", e instanceof Error ? e.name : "error");
    return reply({ok:false, error:"Could not save events"}, 500);
  }
});
