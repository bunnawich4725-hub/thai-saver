// The owner's dashboard (saver.board, saver.change), against a real Postgres on this computer.
//   SAVER_TEST_DB=postgres://... deno test -A tests/board.ts      (an empty database that may be thrown away)
// deno-lint-ignore-file no-explicit-any
import postgres from "npm:postgres@3.4.12";
const sql = postgres(Deno.env.get("SAVER_TEST_DB")!, { max: 2, onnotice: () => {} }), here = new URL("..", import.meta.url).pathname;
const eq = (a: unknown, b: unknown, what = "") => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${what} ${JSON.stringify(a)} is not ${JSON.stringify(b)}`); };
const read = (x: string) => JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(x), (c) => c.charCodeAt(0))));
const board = async () => read((await sql`select saver.board() as b`)[0].b);
const change = async (n: string, v: string | null) => { try { return read((await sql`select saver.change(${n}, ${v}) as b`)[0].b).settings[n]; } catch (e: any) { return "NO " + e.message; } };
await sql.unsafe(`drop schema if exists saver, auth, extensions cascade; create schema auth; create schema extensions; create extension pgcrypto schema extensions;
  do $$ begin create role anon; create role authenticated; create role service_role; exception when duplicate_object then null; end $$;`);
for (const f of [...Deno.readDirSync(here + "supabase/migrations")].map((f) => f.name).sort()) await sql.unsafe(Deno.readTextFileSync(here + "supabase/migrations/" + f));
const test = (name: string, fn: () => Promise<void>) => Deno.test({ name, sanitizeOps: false, sanitizeResources: false, fn });

test("an empty service gives a board of zeros", async () => {
  const b = await board();
  eq([b.days.length, b.days.at(-1).day, b.members.all, b.list, b.changes, b.counted_since], [60, b.today, 0, [], [], null]);
  if (!(b.day_ends > b.now && b.day_ends <= b.now + 25 * 3600)) throw new Error("day_ends");
});

test("the figures are those of the tables, and no mark or text comes out", async () => {
  const { today, now } = await board(), m1 = "m" + "a".repeat(59) + "12f0b", m2 = "m" + "b".repeat(64), old = new Date(Date.parse(today) - 3 * 86400000).toISOString().slice(0, 10);
  const month = (await sql`select to_char(now() at time zone 'Asia/Bangkok', 'YYYY-MM') as x`)[0].x;
  await sql`insert into saver.tokens values ('t1', ${m1}, 'member', ${now}), ('t2', ${m1}, 'member', ${now - 90}), ('t3', ${m2}, 'member', ${now - 9 * 86400}), ('t4', 'g1', 'guest', ${now}), ('t5', 'g2', 'guest', ${now - 8 * 86400})`;
  await sql`insert into saver.spent values ('standard', ${today}, 'read', 4, 200, 30), ('standard', ${today}, 'summary', 3, 5000, 400), ('standard', ${old}, 'read', 50, 1, 1)`;
  await sql`insert into saver.seen values (${today}, ${m1}, 7, 0), (${today}, 'g1', 0, 2), (${old}, ${m1}, 50, 5)`;
  await sql`insert into saver.uses values (${m1}, 'summary', ${month}, 3, ${now + 999}), (${m1}, 'summary', '2020-01', 9, 0)`;
  await sql`insert into saver.jobs (id, who, tap, kind, state, ai, span, made, part, result) values ('j1', ${m1}, 'a', 'summary', 'working', 'standard', 'x', 1, 1, null), ('j2', ${m1}, 'b', 'summary', 'working', 'standard', 'x', 1, 1, null), ('j3', ${m1}, 'c', 'summary', 'working', 'standard', 'x', 1, 1, null)`;
  await sql`update saver.jobs set state = 'done', result = 'ความลับของลูกค้า' where id = 'j1'`;
  await sql`update saver.jobs set state = 'failed' where id = 'j2'`;
  const b = await board(), { day: _, ...d } = b.days.at(-1);
  eq(d, { people: 1, turned_away: 2, reads: 4, summaries: 3, requests: 7, sent: 5200, got: 430, new_guests: 2, sign_ins: 3, jobs_done: 1, jobs_failed: 1 });
  eq([b.days.at(-4).requests, b.days.at(-4).turned_away, b.working], [50, 5, 1]);
  eq(b.people, { 1: 1, 7: 1, 30: 1 }, "one person on two days is one");
  eq([b.guests, b.members], [{ all: 2, week: 1 }, { all: 2, week: 1, invited: 0 }]);
  eq([b.list[0].code, b.list[0].devices, b.list[0].summaries, b.list[1].summaries], ["12F0B", 2, 3, 0]);
  const all = JSON.stringify(b);
  for (const x of ["ความลับ", m1, "t1", "aaaaaaa"]) if (all.includes(x)) throw new Error("told: " + x);
});

test("a value that the service would pass over is refused, and nothing changes", async () => {
  const before = JSON.stringify((await board()).settings);
  for (const [n, v] of [["ai_requests_a_day", "401"], ["ai_requests_a_day", ""], ["ai_requests_a_day", "-1"], ["ai_requests_a_day", "๕๐"], ["ai_requests_a_day", null], ["guest_file_mb", "0"], ["member_summary_letters", "999"], ["open", "maybe"], ["open", null], ["ai_on", "YES"],
    ["app_url", "https://evil.example/x.apk"], ["app_url", "https://github.com/bunnawich4725-hub/thai-saver-fake/x"], ["app_name", "ก".repeat(41)], ["message", "ก".repeat(601)], ["message", null], ["app_least", "3"],
    ["look", "{}"], ["ai_model", "gemini-pro"], ["warnings", "no"], ["nothing", "1"]] as [string, string | null][]) {
    const r = await change(n, v);
    if (!String(r).startsWith("NO ")) throw new Error(`${n}=${v} went through: ${r}`);
  }
  eq(JSON.stringify((await board()).settings), before);
  eq((await board()).changes, []);
});

test("a change holds, is kept in the list, and odd text stays text", async () => {
  eq(await change("ai_requests_a_day", " 0040 "), "40");
  eq(await change("app_latest", "6"), "6");
  eq(await change("app_least", "5"), "5");
  if (!(await change("app_latest", "4")).startsWith("NO ")) throw new Error("latest under least");
  eq(await change("app_url", "https://github.com/bunnawich4725-hub/thai-saver/releases/x.apk"), "https://github.com/bunnawich4725-hub/thai-saver/releases/x.apk");
  const odd = `ปิดปรับปรุง 'คืนนี้'; drop table saver.settings; <img src=x onerror=1> \\ " 🙂\nบรรทัดสอง`;
  eq(await change("message", odd), odd);
  eq(await change("message", odd), odd);
  eq(await change("message", ""), "");
  const c = (await board()).changes;
  eq(c.map((x: any) => x.name), ["message", "message", "app_url", "app_least", "app_latest", "ai_requests_a_day"]);
  eq([c[5].old, c[5].new], ["50", "40"]);
});

test("every limit here is one that the service itself takes", async () => {
  const { settings } = await import("../supabase/functions/thai-saver/limits.ts");
  for (const [n, v, get] of [["ai_requests_a_day", "400", (s: any) => s.ai.requests_a_day], ["ai_requests_a_day", "0", (s: any) => s.ai.requests_a_day], ["guest_reads_a_day", "50", (s: any) => s.plan.guest.read.times], ["member_reads_a_day", "400", (s: any) => s.plan.member.read.times],
    ["guest_summaries", "20", (s: any) => s.plan.guest.summary.times], ["member_summaries_a_month", "100", (s: any) => s.plan.member.summary.times], ["guest_summary_letters", "100000", (s: any) => s.plan.guest.summary.letters], ["member_summary_letters", "1000", (s: any) => s.plan.member.summary.letters],
    ["guest_file_mb", "50", (s: any) => s.plan.guest.file_mb], ["member_file_mb", "50", (s: any) => s.plan.member.file_mb], ["guest_files_kept", "50", (s: any) => s.plan.guest.files_kept], ["member_files_kept", "0", (s: any) => s.plan.member.files_kept]] as [string, string, (s: any) => number][]) {
    eq(await change(n, v), v, n);
    eq(get(settings([...await sql`select name, value from saver.settings`] as any)), Number(v), n);
  }
});

test("nobody but the owner of the database gets in", async () => {
  for (const role of ["anon", "authenticated", "service_role"]) for (const q of ["select saver.board()", "select saver.change('open', 'yes')", "select * from saver.days", "select * from saver.changes"]) {
    let no = "";
    try { await sql.begin(async (s: any) => { await s.unsafe("set local role " + role); await s.unsafe(q); }); } catch (e: any) { no = e.code; }
    eq(no, "42501", role + " " + q);
  }
});
