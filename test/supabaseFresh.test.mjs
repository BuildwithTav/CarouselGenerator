import test from "node:test";
import assert from "node:assert/strict";

test("database reads are never cached", async () => {
  process.env.SUPABASE_URL ||= "https://example.supabase.co";
  process.env.SUPABASE_SERVICE_KEY ||= "test";
  const { supabaseAdmin } = await import("@/lib/dashboard");
  const real = globalThis.fetch;
  let seen;
  globalThis.fetch = async (url, init) => { seen = init; return new Response("[]", { headers: { "Content-Type": "application/json" } }); };
  try { await supabaseAdmin().from("content_items").select("id"); } finally { globalThis.fetch = real; }
  assert.equal(seen.cache, "no-store");
  assert.ok(new Headers(seen.headers).get("apikey"), "the login header still goes through");
});
