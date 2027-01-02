// The service as it runs on Supabase (supabase/), against a real Postgres on this computer; the AI and the mailer are stand-ins. No key, no network.
//   SAVER_TEST_DB=postgres://... deno test -A tests/hosted.ts      (an empty database that may be thrown away)
// deno-lint-ignore-file no-explicit-any
import postgres from "npm:postgres@3.4.12";
import { createHash } from "node:crypto";
import { agree_to, make, span } from "../supabase/functions/thai-saver/core.ts";
import { settings } from "../supabase/functions/thai-saver/limits.ts";
import { bounds, differs, first_part, JOB, READ, unknown_figures } from "../supabase/functions/thai-saver/words.ts";

const { ai: AI, plan: PLAN } = settings(), agree = agree_to(AI);
const sql = postgres(Deno.env.get("SAVER_TEST_DB")!, { max: 8, onnotice: () => {} });
const here = new URL("..", import.meta.url).pathname;
const COLUMNS = [{ name: "สาขา", kind: "text" }, { name: "ยอดขาย", kind: "number" }];
const NOON = 1798866000; // 2 Jan 2027, 12:00 in Thailand
const eq = (a: unknown, b: unknown, what = "") => { if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${what} ${JSON.stringify(a)} is not ${JSON.stringify(b)}`); };

await sql.unsafe(`drop schema if exists saver, auth, extensions cascade; create schema auth; create schema extensions; create extension pgcrypto schema extensions;
  do $$ begin create role anon; create role authenticated; create role service_role; exception when duplicate_object then null; end $$;
  create table auth.users (id text primary key, email text, reauthentication_token text default '');`);
for (const f of [...Deno.readDirSync(here + "supabase/migrations")].map((f) => f.name).sort()) await sql.unsafe(Deno.readTextFileSync(here + "supabase/migrations/" + f));
const first = [...await sql`select name, value from saver.settings`] as any[];

class Bench {
  now = NOON; key = "K"; mail: [string, string][] = []; asked: any[] = []; say: string[] = []; down = 0; full = false; work: Promise<void>[] = []; hold?: Promise<void>; n = 0;
  door = make({
    sql, key: () => this.key, auth: "http://auth", service: "S", clock: () => this.now, later: (x) => { this.work.push(x); },
    fetch: async (url, init) => url.startsWith("http://auth") ? await this.auth(url.slice(11), init) : await this.ai(url, init),
  });
  async auth(path: string, init: any): Promise<Response> {
    const b = init.body && JSON.parse(init.body), id = path.split("/")[3];
    if (path === "/admin/users") { await sql`insert into auth.users values (${"u" + ++this.n}, ${b.email})`; return Response.json({ id: "u" + this.n }); }
    if (init.method === "DELETE") { await sql`delete from auth.users where id = ${id}`; return Response.json({}); }
    if (path === "/admin/generate_link") return Response.json({ hashed_token: b.email });
    if (path === "/verify") return Response.json({ access_token: b.token_hash });
    if (this.full) return Response.json({ error_code: "over_email_send_rate_limit" }, { status: 429 });
    const to = init.headers.Authorization.slice(7), code = String(100000 + this.mail.length);
    await sql`update auth.users set reauthentication_token = ${createHash("sha224").update(to + code).digest("hex")} where email = ${to}`;
    this.mail.push([to, code]);
    return Response.json({});
  }
  async ai(url: string, init: any): Promise<Response> {
    this.asked.push({ url, ...init, body: JSON.parse(init.body) });
    await this.hold;
    if (this.down) { this.down--; return Response.json({ error: {} }, { status: 503 }); }
    return Response.json({ choices: [{ message: { content: this.say.shift() ?? "รวมยอดขาย" }, finish_reason: "stop" }], usage: { prompt_tokens: 10, completion_tokens: 2 } });
  }
  async ask(method: string, path: string, token = "", body?: unknown, head = {}): Promise<[number, any]> {
    const r = await this.door(new Request("http://x/thai-saver" + path, { method, headers: { authorization: "Bearer " + token, "x-forwarded-for": "1.2.3.4", ...head }, body: body === undefined ? undefined : JSON.stringify(body) }));
    return [r.status, r.status === 204 ? null : await r.json()];
  }
  guest = async (head = {}) => (await this.ask("POST", "/v1/start", "", {}, head))[1].token;
  async invite(email: string) {
    await sql`insert into saver.invited select 'm' || encode(extensions.hmac(${"mail:" + email}::bytea, key, 'sha256'), 'hex') from saver.secret on conflict do nothing`;
  }
  async member(email = "a@example.com") {
    await this.invite(email);
    const g = await this.guest(), [s, a] = await this.ask("POST", "/v1/code", g, { email });
    eq(s, 200, JSON.stringify(a));
    const [t, m] = await this.ask("POST", "/v1/enter", g, { email, code: this.mail.at(-1)![1], agreed: true });
    eq(t, 200, JSON.stringify(m));
    return m.token;
  }
  read = (t: string, question = "ขายได้เท่าไหร่", more = {}) => this.ask("POST", "/v1/read", t, { question, columns: COLUMNS, agreed: agree, ...more });
  job = (t: string, text = "ร้านมีข้าว 20 ถุง", key: string = crypto.randomUUID(), more = {}) => this.ask("POST", "/v1/jobs", t, { kind: "summary", text, key, agreed: agree, ...more });
}

function test(name: string, f: (b: Bench) => Promise<void>) {
  Deno.test({ name, sanitizeOps: false, sanitizeResources: false, fn: async () => {
    await sql`truncate saver.invited, saver.tokens, saver.codes, saver.uses, saver.spent, saver.jobs, saver.seen`;
    await sql`delete from auth.users`;
    for (const r of first) await sql`update saver.settings set value = ${r.value} where name = ${r.name}`;
    await f(new Bench());
  } });
}

test("without a token nothing is done", async (b) => {
  for (const [m, p] of [["GET", "/v1/me"], ["POST", "/v1/read"], ["POST", "/v1/jobs"], ["POST", "/v1/code"], ["GET", "/v1/jobs/" + "a".repeat(24)], ["GET", "/v1/none"]]) {
    for (const t of ["", "nonsense"]) eq((await b.ask(m, p, t, m === "POST" ? {} : undefined))[1].why, "who", p);
  }
  eq(b.asked.length, 0);
});

test("a guest cannot reach the AI in any way", async (b) => {
  const g = await b.guest();
  eq((await b.read(g)).map((x: any) => x.why ?? x), [403, "member"]);
  eq((await b.job(g))[1].why, "member");
  eq((await b.ask("POST", "/v1/quote", g, { kind: "summary", letters: 5 }))[1].why, "member");
  eq(b.asked.length, 0);
});

test("once it is opened, a phone without a member has one summary, and no more the next month", async (b) => {
  await sql`update saver.settings set value = 'yes' where name = 'open'`;
  const g = await b.guest(), [, m] = await b.ask("GET", "/v1/me", g);
  eq([m.files_kept, m.file_mb, m.left.read.of, m.left.summary.of, m.left.summary.each, m.left.translate.of], [1, 2, 5, 1, "once", 0]);
  b.down = 2;
  await b.job(g);
  await Promise.all(b.work);
  eq((await b.ask("GET", "/v1/me", g))[1].left.summary.left, 1, "a job that failed is not counted");
  eq((await b.job(g))[0], 202);
  await Promise.all(b.work);
  b.now += 40 * 86400;
  const [, no] = await b.job(g);
  eq(no.why, "limit");
  if (!no.no.includes("สมัครสมาชิกฟรีได้ 5 ไฟล์ต่อเดือน")) throw new Error(no.no);
  eq((await b.job(g, "คำ ".repeat(11000)))[1].most, 20000);
  eq((await b.job(g, "x", "t", { kind: "translate" }))[1].why, "off");
  await sql`update saver.settings set value = 'month' where name = 'guest_documents_each'`;
  b.now += 31;
  eq((await b.job(g))[0], 202, "each month, when the owner says so");
});

test("installing again and again does not empty the day of the others", async (b) => {
  await sql`update saver.settings set value = 'yes' where name = 'open'`;
  let ok = 0;
  for (let i = 0; i < 8; i++) ok += Number((await b.job(await b.guest()))[0] === 202);
  eq(ok, 5, "from one place");
  for (let i = 0; i < 20; i++) ok += Number((await b.ask("POST", "/v1/jobs", await b.guest({ "x-forwarded-for": "8.8.8." + i }), { kind: "summary", text: "ก", key: "k", agreed: agree }, { "x-forwarded-for": "8.8.8." + i }))[0] === 202);
  eq(ok, 15, "from all guests");
  eq((await b.job(await b.member()))[0], 202, "a member still can");
});

test("only an invited address gets a code, and nobody else's letter goes out", async (b) => {
  const g = await b.guest();
  eq((await b.ask("POST", "/v1/code", g, { email: "stranger@example.com" }))[1].why, "invite");
  eq((await b.ask("POST", "/v1/enter", g, { email: "stranger@example.com", code: "", agreed: true }))[1].why, "code");
  eq(b.mail.length, 0);
});

test("a member signs in, and the address stays nowhere", async (b) => {
  const t = await b.member("somebody@example.com"), [, m] = await b.ask("GET", "/v1/me", t);
  eq([m.level, m.files_kept, m.left.read.left, m.left.summary.left, m.left.translate.of], ["member", 3, 20, 5, 0]);
  eq((await sql`select * from auth.users`).length, 0);
  for (const x of ["tokens", "codes", "uses", "invited", "jobs"]) {
    const all = JSON.stringify(await sql`select * from ${sql("saver." + x)}`);
    if (all.includes("somebody") || all.includes(t)) throw new Error(x + " " + all);
  }
});

test("one mailbox written in two ways is one person", async (b) => {
  await b.invite("ab@gmail.com");
  const g = await b.guest();
  eq((await b.ask("POST", "/v1/code", g, { email: "A.b+shop@googlemail.com" }))[0], 200);
  eq((await b.ask("POST", "/v1/enter", g, { email: "A.b+shop@googlemail.com", code: b.mail[0][1], agreed: true }))[0], 200);
});

test("a code works once, for ten minutes, and five wrong tries end it", async (b) => {
  await b.invite("a@example.com");
  const g = await b.guest(), go = (code: string, more = {}) => b.ask("POST", "/v1/enter", g, { email: "a@example.com", code, agreed: true, ...more });
  await b.ask("POST", "/v1/code", g, { email: "a@example.com" });
  eq((await go(b.mail[0][1], { agreed: "yes" }))[1].why, "agree");
  for (let i = 0; i < 5; i++) eq((await go("000000"))[1].why, "code");
  eq((await go(b.mail[0][1]))[1].why, "code", "after five");
  await b.ask("POST", "/v1/code", g, { email: "a@example.com" });
  b.now += 601;
  eq((await go(b.mail[1][1]))[1].why, "code", "late");
  await b.ask("POST", "/v1/code", g, { email: "a@example.com" });
  eq((await go(b.mail[2][1]))[0], 200);
  eq((await go(b.mail[2][1]))[1].why, "who", "the guest's token ended");
  eq((await b.ask("POST", "/v1/enter", await b.guest(), { email: "a@example.com", code: b.mail[2][1], agreed: true }))[1].why, "code", "twice");
});

test("when the mailer is at its limit the person is told, and nothing of the address stays", async (b) => {
  await b.invite("a@example.com");
  b.full = true;
  const [s, a] = await b.ask("POST", "/v1/code", await b.guest(), { email: "a@example.com" });
  eq([s, a.why], [503, "mail"]);
  eq((await sql`select * from auth.users`).length, 0);
});

test("a question goes to the AI with names of columns only", async (b) => {
  const t = await b.member();
  const [s, a] = await b.read(t, "ขายได้เท่าไหร่", { columns: [{ name: "ยอดขาย", kind: "number", values: ["SECRET"] }], rows: ["SECRET"] });
  eq([s, a.as, a.told, a.left, a.tokens], [200, "รวมยอดขาย", [], 19, { sent: 10, got: 2 }]);
  const sent = JSON.stringify(b.asked);
  if (sent.includes("SECRET") || sent.includes("example.com")) throw new Error(sent);
  eq(b.asked[0].headers.Authorization, "Bearer K");
  eq(b.asked[0].url, AI.url + "/chat/completions");
});

test("nothing is sent before the person agreed to what is said about this AI", async (b) => {
  const t = await b.member();
  const [, a] = await b.read(t, "x", { agreed: true });
  eq([a.why, a.agree, a.note], ["agree", agree, AI.note]);
  eq((await b.read(t, "x", { ai: "other" }))[1].why, "ai_name");
  eq(b.asked.length, 0);
});

test("taps at the same time get no more than is left", async (b) => {
  const t = await b.member(), all = await Promise.all(Array.from({ length: 30 }, () => b.read(t)));
  eq(all.filter((x) => x[0] === 200).length, 20);
  eq(all.filter((x) => x[1].why === "limit").length, 10);
  eq(b.asked.length, 20);
  b.now += 86400;
  eq((await b.read(t))[0], 200, "the next day");
});

test("the day of all ends at fifty requests, whoever asks", async (b) => {
  const some = [await b.member("a@example.com"), await b.member("b@example.com"), await b.member("c@example.com")];
  const all = await Promise.all(some.flatMap((t) => Array.from({ length: 20 }, () => b.read(t))));
  eq([all.filter((x) => x[0] === 200).length, all.filter((x) => x[1].why === "full").length, b.asked.length], [50, 10, 50]);
  const [r] = await sql`select people::int, turned_away::int, requests::int, tokens_sent::int from saver.report`;
  eq([r.people, r.turned_away, r.requests, r.tokens_sent], [3, 10, 50, 500], "what the owner sees");
});

test("an answer that is none gives the turn back, and a busy AI is asked once more", async (b) => {
  const t = await b.member();
  b.down = 1;
  eq((await b.read(t))[0], 200);
  eq(b.asked.length, 2);
  b.down = 2;
  eq((await b.read(t))[1].why, "ai");
  b.say = ["?"];
  eq((await b.read(t))[1].why, "unread");
  eq((await b.ask("GET", "/v1/me", t))[1].left.read.left, 19);
  eq((await sql`select requests from saver.spent`)[0].requests, 5, "all of them count for the day");
  b.key = "";
  eq((await b.read(t))[1].why, "ai");
  eq((await b.ask("GET", "/v1/health"))[1].ai, false);
});

test("a summary is made, warns of a figure of its own, and goes after a day", async (b) => {
  const t = await b.member();
  b.say = ["มีข้าว 20 ถุง และ 99 กล่อง"];
  const [s, a] = await b.job(t);
  eq([s, a.left], [202, 4]);
  await Promise.all(b.work);
  const [, j] = await b.ask("GET", "/v1/jobs/" + a.id, t);
  eq([j.state, j.result, j.told], ["done", "มีข้าว 20 ถุง และ 99 กล่อง", ["ตัวเลขในสรุปที่ไม่พบในไฟล์ ให้ตรวจก่อนใช้: 99"]]);
  eq(b.asked[0].body.messages[0].content, JOB);
  const other = await b.member("b@example.com");
  eq((await b.ask("GET", "/v1/jobs/" + a.id, other))[1].why, "job", "somebody else's");
  eq((await b.ask("DELETE", "/v1/jobs/" + a.id, other))[1].why, "job");
  b.now += 86401;
  eq((await b.ask("GET", "/v1/jobs/" + a.id, t))[1].why, "job", "after a day");
  eq((await sql`select * from saver.jobs`).length, 0);
});

test("a summary far too short for its file says so", async (b) => {
  const t = await b.member(), told = async (text: string, said: string) => {
    b.say = [said];
    const [, a] = await b.job(t, text);
    await Promise.all(b.work);
    return (await b.ask("GET", "/v1/jobs/" + a.id, t))[1].told.length;
  };
  eq([await told("คำ ".repeat(15000), "ก".repeat(400)), await told("คำ ".repeat(15000), "ก".repeat(900)), await told("คำ ".repeat(1000), "ก".repeat(20))], [1, 0, 0]);
});

test("the same tap is one job, and one job at a time", async (b) => {
  const t = await b.member();
  let go = () => {};
  b.hold = new Promise((x) => go = x);
  const some = await Promise.all([b.job(t, "ก ข ค", "k"), b.job(t, "ก ข ค", "k"), b.job(t, "ก ข ค", "k")]);
  eq(new Set(some.map((x) => x[1].id)).size, 1);
  eq((await b.job(t))[1].why, "busy");
  go();
  await Promise.all(b.work);
  eq((await b.ask("GET", "/v1/me", t))[1].left.summary.left, 4);
});

test("a job that failed or was cut off by the host is given back", async (b) => {
  const t = await b.member();
  b.down = 2;
  const [, a] = await b.job(t);
  await Promise.all(b.work);
  eq((await b.ask("GET", "/v1/jobs/" + a.id, t))[1].state, "failed");
  b.hold = new Promise(() => {});
  const [, c] = await b.job(t);
  eq((await b.ask("GET", "/v1/jobs/" + c.id, t))[1].state, "working");
  b.now += 161;
  const [, d] = await b.ask("GET", "/v1/jobs/" + c.id, t);
  eq([d.state, d.left], ["failed", 5]);
});

test("a file that is too long is never cut without a yes, and translation is said to be off", async (b) => {
  const t = await b.member(), text = "คำ ".repeat(30000);
  const [s, a] = await b.job(t, text);
  eq([s, a.why, a.most], [413, "long", 60000]);
  const [, c] = await b.job(t, text, "k", { part: true });
  await Promise.all(b.work);
  const [, j] = await b.ask("GET", "/v1/jobs/" + c.id, t);
  if (!j.told[0].startsWith("ทำเฉพาะส่วนแรก")) throw new Error(j.told);
  eq((await b.job(t, "x", "y", { kind: "translate" }))[1].why, "off");
});

test("signing out and deleting the account", async (b) => {
  const t = await b.member();
  await b.read(t);
  eq((await b.ask("POST", "/v1/forget", t, {}))[0], 200);
  eq((await b.ask("GET", "/v1/me", t))[1].why, "who");
  const again = await b.member();
  eq((await b.ask("GET", "/v1/me", again))[1].left.read.left, 19, "no new turns by deleting");
  await b.ask("POST", "/v1/leave", again, {});
  eq((await b.ask("GET", "/v1/me", again))[1].why, "who");
});

test("the door: health, CORS, bad forms, too many guests from one place", async (b) => {
  eq(await b.ask("GET", "/v1/health"), [200, { ok: true, trial: true, ways: { email: true, google: false }, ai: true }]);
  const r = await b.door(new Request("http://x/thai-saver/v1/me", { method: "OPTIONS" }));
  eq([r.status, r.headers.get("access-control-allow-origin"), r.headers.get("access-control-allow-headers")], [204, "*", "authorization, content-type, apikey"]);
  eq((await b.ask("POST", "/v1/start", "", []))[1].why, "form");
  for (let i = 0; i < 20; i++) await b.guest();
  eq((await b.ask("POST", "/v1/start", "", {}))[1].why, "often");
  eq((await b.ask("POST", "/v1/start", "", {}, { "x-forwarded-for": "9.9.9.9" }))[0], 200);
});

test("what the owner types in the table holds without a new app or function", async (b) => {
  eq(settings(first), settings(), "the table begins with the figures of limits.ts");
  const t = await b.member(), put = async (x: Record<string, string>) => { for (const [k, v] of Object.entries(x)) await sql`update saver.settings set value = ${v} where name = ${k}`; b.now += 31; };
  await put({ member_reads_a_day: "2", ai_model: "gemini-9-new", app_latest: "7", app_url: "https://example.com/a.apk", message: "ปิดปรับปรุงคืนนี้" });
  const [, s] = await b.ask("GET", "/v1/settings"), [, m] = await b.ask("GET", "/v1/me", t);
  eq([s.app.latest, s.app.url, s.message, s.levels.member.read.times, m.left.read.of], [7, "https://example.com/a.apk", "ปิดปรับปรุงคืนนี้", 2, 2]);
  eq((await b.read(t))[1].why, "agree", "a yes to one AI is no yes to another");
  eq((await b.read(t, "x", { agreed: m.ais[0].agree }))[0], 200);
  eq(b.asked[0].body.model, "gemini-9-new");
  eq(s.look, {});
  await put({ look: '{"main": "#0a6", "size": 17, "tips": false, "warnings": false, "hint": {"x": 1}, "next": null}' });
  eq((await b.ask("GET", "/v1/settings"))[1].look, { main: "#0a6", size: 17, tips: false }, "only what may be changed, and only plain values");
  for (const look of ["{broken", "[1]", "null", '"x"']) { await put({ look }); eq((await b.ask("GET", "/v1/settings"))[1].look, {}, look); }
  await put({ ai_on: "no" });
  eq((await b.ask("GET", "/v1/health"))[1].ai, false);
  eq((await b.read(t, "x", { agreed: m.ais[0].agree }))[1].why, "ai");
  eq(b.asked.length, 1);
  await put({ ai_on: "yes", ai_model: "http://evil", member_reads_a_day: "-5", ai_requests_a_day: "99999", member_summary_letters: "abc", app_latest: "seven", app_url: "javascript:x", app_least: "", message: "" });
  const [, n] = await b.ask("GET", "/v1/settings");
  eq([n.levels.member.read.times, n.levels.member.summary.letters, n.app.latest, n.app.url, n.app.least], [20, 60000, 0, "", 0], "nonsense is passed over");
  eq((await b.read(t))[0], 200);
});

test("the schema is shut for the roles of the public API", async () => {
  for (const role of ["anon", "authenticated", "service_role"]) {
    for (const x of ["secret", "invited", "tokens", "codes", "uses", "spent", "jobs", "settings", "seen", "report"]) {
      let got = "";
      try {
        await sql.begin(async (q: any) => { await q.unsafe(`set local role ${role}`); await q.unsafe(`select * from saver.${x}`); });
        got = "read";
      } catch (e) { got = (e as any).code; }
      eq(got, "42501", role + " " + x);
    }
  }
});

test("the words, limits and days are those of server/", async () => {
  const typed = ["สาขาไหนขายเกินหมื่น ไม่เอาตรัง", "ยอดไม่เกิน ๑,๕๐๐ บาท", "ขายได้ 1.5 หมื่นขึ้นไปกี่ครั้ง", "ค่าปรับไม่ถึงร้อย", "ยอด >= 20 แต่ < 90", "เกินพันห้า", "ไม่รวมเชียงใหม่", "อย่างน้อย 3 แสน", "รวมปี 2569 ถึง 2570", "ขายดีสุด", "5 ล้าน ๒ หมื่น", "ไม่ต่ำกว่า 12.50 บาท"];
  const plain = ["มีกี่รายการ ยอดขายมากกว่า 10000", "รวมยอดขาย ไม่เกิน 1500", "รวมยอดขาย ไม่รวมตรัง", "ยอดขายมากที่สุด", "มีกี่รายการ น้อยกว่า 100", "รวม ตั้งแต่ 15,000", "ยอด มากกว่า 20 และ น้อยกว่า 90"];
  const pairs = typed.flatMap((a) => plain.map((c) => [a, c])), ends = ["hour", "day", "month"].flatMap((e) => [NOON, NOON + 43199, NOON + 43200, 1835366399, 1830297600].map((t) => [e, t]));
  const text = "ย่อหน้าแรก 1,200\n\nสอง ๓๔ บาท\nสาม " + "ยาว ".repeat(50);
  const py = `import sys, json
sys.path[:0] = ["server", "thai-saver/scripts"]
import ais, job, limits, service
x = json.load(sys.stdin)
L = limits.load()["levels"]
print(json.dumps([ais.READ, job.SYSTEM, [ais.differs(*p) for p in x["pairs"]], [sorted(ais.bounds(p[0])) for p in x["pairs"]], [limits.span(*e) for e in x["ends"]], [service.first_part(x["text"], n) for n in range(5, 120, 9)], ais.unknown_figures(x["text"], "1. มี 1200 กับ 34 และ 77\\n2) 5"), L]))`;
  const p = new Deno.Command("python3", { args: ["-c", py], cwd: here, stdin: "piped", stdout: "piped" }).spawn(), to = p.stdin.getWriter();
  await to.write(new TextEncoder().encode(JSON.stringify({ pairs, ends, text })));
  await to.close();
  const want = JSON.parse(new TextDecoder().decode((await p.output()).stdout));
  const got = [READ, JOB, pairs.map(([a, c]) => differs(a, c)), pairs.map(([a]) => bounds(a).split(",").filter(Boolean).sort()), ends.map(([e, t]) => span(e as string, t as number)),
    Array.from({ length: 13 }, (_, i) => first_part(text, 5 + 9 * i)), unknown_figures(text, "1. มี 1200 กับ 34 และ 77\n2) 5"), PLAN];
  got.forEach((x, i) => eq(x, want[i], "part " + i));
});
