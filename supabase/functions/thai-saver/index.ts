// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
import postgres from "npm:postgres@3.4.12";
import { make } from "./core.ts";

const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { max: 4, prepare: false, idle_timeout: 20, onnotice: () => {} });
Deno.serve(make({
  sql,
  key: () => Deno.env.get("GEMINI_API_KEY")?.trim() ?? "",
  auth: Deno.env.get("SUPABASE_URL")! + "/auth/v1",
  service: Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "",
  clock: () => Date.now() / 1000,
  fetch: (url, init) => fetch(url, init),
  // deno-lint-ignore no-explicit-any
  later: (work) => (globalThis as any).EdgeRuntime.waitUntil(work),
}));
