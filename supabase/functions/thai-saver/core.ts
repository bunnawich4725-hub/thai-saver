// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
// The service behind the app, as it runs on Supabase: the paths, names and refusals of server/README.md. Totals of a table never come here; the phone does them.
// A turn is taken before the AI is asked, one person after the other, so taps at the same time get no more; it is given back when nothing came of it.
// deno-lint-ignore-file no-explicit-any
import { Buffer } from "node:buffer";
import { createHash, createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { GUARD, type Settings, settings } from "./limits.ts";
import { differs, first_part, JOB, READ, unknown_figures } from "./words.ts";

export type World = {
  sql: any;
  key: () => string; // of the AI; it goes nowhere but to the AI
  auth: string;
  service: string;
  clock: () => number; // seconds
  fetch: (url: string, init: RequestInit) => Promise<Response>;
  later: (work: Promise<void>) => void;
};

const LARGEST = 2_000_000; // bytes of one request
const KINDS = ["read", "summary", "translate"];
const NAMES: Record<string, string> = { read: "ให้ AI ช่วยอ่านคำถาม", summary: "สรุปเอกสาร", translate: "แปลเอกสาร" };
const COUNT: Record<string, string> = { read: "ครั้ง", summary: "ไฟล์", translate: "ไฟล์" };
const AFTER: Record<string, string> = { day: "เริ่มใหม่พรุ่งนี้", month: "เริ่มใหม่ต้นเดือนหน้า", once: "เป็นสิทธิ์ลองครั้งเดียว" };
const AI_MADE = "AI เขียนผลนี้ อาจผิดได้ เรื่องสำคัญให้เทียบกับต้นฉบับ";
const HEAD = {
  "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, content-type, apikey", "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS", "Access-Control-Max-Age": "86400",
};

/** Refused. `no` is for the person, `why` for the app. */
class No extends Error {
  constructor(public status: number, public why: string, no: string, public more: Record<string, unknown> = {}) {
    super(no);
  }
}
/** The AI gave nothing that can be used. */
class Silent extends Error {}

type Me = { mark: string; who: string; level: string };
const sha = (x: string) => createHash("sha256").update(x).digest("hex");
export const agree_to = (ai: Settings["ai"]) => sha([ai.id, ai.service, ai.model, ai.note].join("|")).slice(0, 12); // changes when the note, the service or the model does

/** [name of the hour, day or month in Thailand, the second it ends] */
export function span(each: string, now: number): [string, number] {
  const thai = new Date((now + 7 * 3600) * 1000), iso = thai.toISOString();
  const [y, m, d, h] = [thai.getUTCFullYear(), thai.getUTCMonth(), thai.getUTCDate(), thai.getUTCHours()];
  if (each === "once") return ["once", 4102444800]; // 2100
  if (each === "hour") return [iso.slice(0, 13).replace("T", " "), Date.UTC(y, m, d, h + 1) / 1000 - 7 * 3600];
  if (each === "day") return [iso.slice(0, 10), Date.UTC(y, m, d + 1) / 1000 - 7 * 3600];
  return [iso.slice(0, 7), Date.UTC(y, m + 1, 1) / 1000 - 7 * 3600];
}

/** An address as one mailbox writes it: one person is not two members by a dot or a +. */
export function address(x: unknown): [string, string] {
  const to = typeof x === "string" ? x.trim().toLowerCase() : "", bad = new No(400, "email", "อีเมลนี้ไม่ถูกรูปแบบ ลองตรวจอีกครั้ง");
  if (to.length > 200 || !/^[a-z0-9._%+'-]+@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$/.test(to)) throw bad;
  let [name, at] = to.split("@");
  name = name.split("+")[0];
  if (at === "googlemail.com") at = "gmail.com";
  if (at === "gmail.com") name = name.replaceAll(".", "");
  if (!name) throw bad;
  return [to, `${name}@${at}`];
}

function words(body: any, name: string, most: number, what: string): string {
  const x = body[name];
  if (typeof x !== "string" || !x.trim()) throw new No(400, name, `ยังไม่มี${what}`);
  if (x.length > most) throw new No(400, name, `${what}ยาวเกินไป ใส่ได้ไม่เกิน ${most.toLocaleString("en")} ตัวอักษร`);
  return x;
}

export function make(w: World) {
  let secret: Uint8Array | undefined, set = settings(), read_at = -Infinity;

  /** What the owner changed holds within half a minute. */
  async function fresh() {
    if (Math.abs(w.clock() - read_at) < 30) return;
    set = settings(await w.sql`select name, value from saver.settings`);
    read_at = w.clock();
  }
  const ready = () => set.ai.on && Boolean(w.key());

  async function mark(kind: string, x: string) {
    secret ??= (await w.sql`select key from saver.secret`)[0].key as Uint8Array;
    return createHmac("sha256", secret).update(`${kind}:${x}`).digest("hex");
  }

  /** All of it or nothing, and nobody in between. */
  const together = (work: (q: any) => Promise<any>) => w.sql.begin(async (q: any) => {
    await q`select pg_advisory_xact_lock(7205)`;
    return await work(q);
  });

  // ---------------------------------------------------------------- turns

  /** One turn of `most`: the span it was taken from, or null when there is none left. */
  async function take(q: any, who: string, what: string, each: string, most: number): Promise<string | null> {
    if (most <= 0) return null;
    const [name, until] = span(each, w.clock());
    const got = await q`insert into saver.uses values (${who}, ${what}, ${name}, 1, ${until}) on conflict (who, what, span) do update set n = uses.n + 1 where uses.n < ${most} returning n`;
    return got.length ? name : null;
  }

  const back = (q: any, who: string, what: string, name: string) => q`update saver.uses set n = greatest(0, n - 1) where who = ${who} and what = ${what} and span = ${name}`;

  async function guard(q: any, who: string, what: string, each: string, most: number, no = "ใช้ถี่เกินไป พักสักครู่แล้วลองใหม่") {
    if (!await take(q, who, what, each, most)) throw new No(429, "often", no);
  }

  async function left(q: any, me: Me, kind: string) {
    const rule = (set.levels[me.level] as any)[kind], [name, until] = span(rule.each, w.clock());
    const r = await q`select n from saver.uses where who = ${me.who} and what = ${kind} and span = ${name}`;
    return { left: Math.max(0, rule.times - (r[0]?.n ?? 0)), of: rule.times, each: rule.each, full_at: until };
  }

  async function turn(q: any, me: Me, kind: string): Promise<string> {
    const rule = (set.levels[me.level] as any)[kind];
    if (!rule.times) closed(me, kind);
    const name = await take(q, me.who, kind, rule.each, rule.times);
    const plus = (set.levels.member as any)[kind], more = me.level === "guest" ? ` สมัครสมาชิกฟรีได้ ${plus.times} ${COUNT[kind]}ต่อ${plus.each === "day" ? "วัน" : "เดือน"}` : "";
    if (!name) throw new No(429, "limit", `${NAMES[kind]}ครบ ${rule.times} ${COUNT[kind]}แล้ว ${AFTER[rule.each]}${more}`, { full_at: span(rule.each, w.clock())[1] });
    return name;
  }

  function closed(me: Me, kind: string): never {
    if (!(set.levels.member as any)[kind].times) throw new No(403, "off", `รอบทดลองนี้ยังไม่เปิด${NAMES[kind]}`);
    throw new No(403, "member", `${NAMES[kind]}ใช้ได้เมื่อเข้าสู่ระบบสมาชิกฟรี`);
  }

  // ---------------------------------------------------------------- the AI

  const ai_day = () => new Date(w.clock() * 1000).toLocaleDateString("en-CA", { timeZone: set.ai.day_of });

  /** One request of the day's, taken before it is sent. */
  async function spend(q: any, kind: string, kept: number): Promise<boolean> {
    const used = (await q`select coalesce(sum(requests), 0)::int as n from saver.spent where ai = ${set.ai.id} and day = ${ai_day()}`)[0].n;
    if (used >= set.ai.requests_a_day - kept) return false;
    await q`insert into saver.spent values (${set.ai.id}, ${ai_day()}, ${kind}, 1) on conflict (ai, day, kind) do update set requests = spent.requests + 1`;
    return true;
  }

  /** For the report: who asked that day, and who was turned away because the day was full. */
  const seen = (who: string, asked: number, refused: number) => w.sql`insert into saver.seen values (${ai_day()}, ${who}, ${asked}, ${refused}) on conflict (day, who) do update set asked = seen.asked + excluded.asked, refused = seen.refused + excluded.refused`;

  const full = () => new No(503, "full", "วันนี้ใช้ AI ของรอบทดลองเต็มแล้ว ลองใหม่พรุ่งนี้ ครั้งนี้ไม่นับโควตาของคุณ");

  function agreed(body: any) {
    if (body.ai !== undefined && body.ai !== null && body.ai !== set.ai.id) throw new No(400, "ai_name", "ไม่มี AI ตัวที่เลือก");
    if (body.agreed !== agree_to(set.ai)) throw new No(400, "agree", "ต้องกดยอมรับก่อนส่งให้ AI", { note: set.ai.note, agree: agree_to(set.ai) });
    if (!ready()) throw new No(503, "ai", "ยังไม่ได้เปิดใช้ AI ในรอบทดลองนี้");
  }

  /** The first request is paid by the caller. One more try when the service was busy, if the day still has room. */
  async function call(system: string, prompt: string, most: number, seconds: number, kind: string, kept: number) {
    const end = w.clock() + seconds;
    for (let n = 1;; n++) {
      let status = 0;
      try {
        const r = await w.fetch(set.ai.url + "/chat/completions", {
          method: "POST", redirect: "error", signal: AbortSignal.timeout(Math.max(1, end - w.clock()) * 1000),
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${w.key()}` },
          body: JSON.stringify({ model: set.ai.model, temperature: 0, stream: false, max_tokens: most, reasoning_effort: "minimal", messages: [{ role: "system", content: system }, { role: "user", content: prompt }] }),
        });
        status = r.status;
        const x = await r.json();
        if (r.ok) {
          const sent = Number(x.usage?.prompt_tokens) || 0, got = Math.max(Number(x.usage?.completion_tokens) || 0, (Number(x.usage?.total_tokens) || 0) - sent);
          await w.sql`update saver.spent set sent = sent + ${sent}, got = got + ${got} where ai = ${set.ai.id} and day = ${ai_day()} and kind = ${kind}`;
          const text = (x.choices?.[0]?.message?.content ?? "").trim();
          if (!text || x.choices[0].finish_reason === "length") throw new Silent("no whole answer");
          return { text, sent, got };
        }
      } catch (e) {
        if (e instanceof Silent) throw e;
      }
      console.log("ai", status); // never what was asked or said
      if (n > 1 || status && status !== 429 && status < 500 || w.clock() + 5 > end) throw new Silent(`HTTP ${status}`);
      await new Promise((go) => setTimeout(go, 1500));
      if (!await together((q) => spend(q, kind, kept))) throw new Silent("the day is full");
    }
  }

  // ---------------------------------------------------------------- who

  async function whoever(token: string): Promise<Me> {
    const m = sha(token), r = (await w.sql`select mark, who, level, used from saver.tokens where mark = ${m}`)[0];
    if (!r) throw new No(401, "who", "ต้องเริ่มใหม่ เปิดแอปอีกครั้ง");
    if (w.clock() - r.used > 86400) await w.sql`update saver.tokens set used = ${w.clock()} where mark = ${m}`;
    return r;
  }

  async function token(q: any, who: string, level: string) {
    const t = randomBytes(32).toString("base64url");
    await q`insert into saver.tokens values (${sha(t)}, ${who}, ${level}, ${w.clock()})`;
    return t;
  }

  async function start(place: string) {
    const no = "วันนี้เริ่มใช้จากเครือข่ายนี้หลายครั้งแล้ว ลองใหม่พรุ่งนี้";
    await guard(w.sql, place, "guests", "day", GUARD.new_guests_from_one_place_a_day, no);
    await guard(w.sql, "all", "guests", "day", GUARD.new_guests_a_day, no);
    w.later(tidy());
    return { token: await token(w.sql, "g" + randomBytes(12).toString("hex"), "guest"), level: "guest" };
  }

  async function about(me: Me) {
    const some: Record<string, unknown> = {};
    for (const k of KINDS) some[k] = await left(w.sql, me, k);
    return { level: me.level, files_kept: set.levels[me.level].files_kept, file_mb: set.levels[me.level].file_mb, left: some, ais: [{ id: set.ai.id, name: set.ai.name, note: set.ai.note, agree: agree_to(set.ai) }] };
  }

  async function code(body: any, place: string) {
    const [to, box] = address(body.email), who = "m" + await mark("mail", box);
    await guard(w.sql, place, "codes", "hour", GUARD.codes_from_one_place_an_hour);
    if (!(await w.sql`select 1 from saver.invited where who = ${who}`).length) throw new No(403, "invite", "รอบทดลองนี้เปิดเฉพาะอีเมลที่ได้รับเชิญ");
    await guard(w.sql, who, "codes", "hour", GUARD.codes_for_one_address_an_hour, "ส่งรหัสไปหลายครั้งแล้ว ดูในกล่องจดหมายและจดหมายขยะ หรือลองใหม่ในอีก 1 ชั่วโมง");
    const sent = await post(to);
    await w.sql`insert into saver.codes values (${who}, ${sent}, ${w.clock() + 600}, 0) on conflict (who) do update set mark = excluded.mark, until = excluded.until, wrong = 0`;
    return { sent: true, minutes: 10 };
  }

  /** Has the mailer of Supabase send a code of its own, and gives back its mark (SHA-224 of address and code). That mailer writes only to the people of the project, two letters an hour.
   * The entry that Supabase needs for it is deleted at once, so the address does not stay. */
  async function post(to: string): Promise<string> {
    const ask = async (method: string, path: string, body?: unknown, as = w.service) => {
      const r = await w.fetch(w.auth + path, { method, headers: { apikey: w.service, Authorization: `Bearer ${as}`, "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
      const x = await r.json().catch(() => ({}));
      if (!r.ok) {
        console.log("mail", path.split("/").slice(0, 3).join("/"), r.status, String(x.error_code ?? "").slice(0, 60));
        throw r.status === 429 ? new No(503, "mail", "ตัวส่งอีเมลของรอบทดลองส่งได้ชั่วโมงละไม่กี่ฉบับ ลองใหม่ในอีก 1 ชั่วโมง") : new No(503, "mail", "ตอนนี้ยังส่งรหัสไม่ได้ ลองใหม่อีกครั้ง");
      }
      return x;
    };
    const old = await w.sql`select id from auth.users where email = ${to}`; // left behind by a try that broke off
    const id = old[0]?.id ?? (await ask("POST", "/admin/users", { email: to, email_confirm: true })).id;
    try {
      const link = await ask("POST", "/admin/generate_link", { type: "magiclink", email: to });
      const entered = await ask("POST", "/verify", { type: "magiclink", token_hash: link.hashed_token });
      await ask("GET", "/reauthenticate", undefined, entered.access_token);
      const m = (await w.sql`select reauthentication_token as m from auth.users where id = ${id}`)[0]?.m;
      if (!m) throw new No(503, "mail", "ตอนนี้ยังส่งรหัสไม่ได้ ลองใหม่อีกครั้ง");
      return m;
    } finally {
      await ask("DELETE", `/admin/users/${id}`).catch(() => {});
    }
  }

  async function enter(me: Me, body: any) {
    const [to, box] = address(body.email), who = "m" + await mark("mail", box);
    if (body.agreed !== true) throw new No(400, "agree", "ต้องยอมรับเงื่อนไขการใช้งานก่อน");
    const given = typeof body.code === "string" ? body.code.trim() : "";
    const t = await together(async (q) => {
      const r = (await q`select mark from saver.codes where who = ${who} and until > ${w.clock()} and wrong < 5`)[0];
      const a = Buffer.from(createHash("sha224").update(to + given).digest("hex")), b = Buffer.from(r?.mark ?? "");
      if (a.length !== b.length || !timingSafeEqual(a, b)) {
        await q`update saver.codes set wrong = wrong + 1 where who = ${who}`;
        return null;
      }
      await q`delete from saver.codes where who = ${who}`;
      await q`delete from saver.tokens where mark = ${me.mark}`;
      return await token(q, who, "member");
    });
    if (!t) throw new No(403, "code", "รหัสไม่ถูกหรือหมดเวลาแล้ว ขอรหัสใหม่ได้");
    return { token: t, level: "member" };
  }

  async function leave(me: Me) {
    await w.sql`delete from saver.tokens where mark = ${me.mark}`;
    return { left: true };
  }

  /** All of a person but the counts of this month, which hold only the mark of the address and go when the month does. */
  async function forget(me: Me) {
    await together(async (q) => {
      await q`delete from saver.jobs where who = ${me.who}`;
      await q`delete from saver.codes where who = ${me.who}`;
      await q`delete from saver.tokens where who = ${me.who}`;
    });
    return { forgotten: true };
  }

  // ---------------------------------------------------------------- a question

  async function read(me: Me, body: any) {
    const question = words(body, "question", 500, "คำถาม");
    if (!Array.isArray(body.columns) || !body.columns.length || body.columns.length > 60 || !body.columns.every((c: any) => typeof c?.name === "string" && c.name.length && c.name.length <= 120)) {
      throw new No(400, "columns", "ส่งชื่อคอลัมน์มาไม่ถูกรูปแบบ");
    }
    const columns = body.columns.map((c: any) => `- ${c.name.trim().split(/\s+/).join(" ")} (${["text", "number", "date", "order"].includes(c.kind) ? c.kind : "text"})`); // nothing else of the file goes on
    if (!set.levels[me.level].read.times) closed(me, "read");
    agreed(body);
    const name = await together(async (q) => { // a refusal takes back all that was taken before it
      const name = await turn(q, me, "read");
      await guard(q, me.who, "tries", "day", set.levels[me.level].read.times * GUARD.tries_for_each_time, "วันนี้ลองหลายครั้งแล้ว เริ่มใหม่พรุ่งนี้");
      if (!await spend(q, "read", 0)) throw full();
      return name;
    });
    try {
      await seen(me.who, 1, 0);
      const a = await call(READ, `TODAY: ${span("day", w.clock())[0]}\nCOLUMNS:\n${columns.join("\n")}\nTYPED: ${question}`, 1200, GUARD.seconds_a_question, "read", 0);
      if (a.text.includes("\n") || a.text.length > 300 || !/[\p{L}\p{N}_]/u.test(a.text)) throw new No(422, "unread", "AI อ่านคำถามนี้ไม่ออก ลองพิมพ์ใหม่ให้ชัดขึ้น ครั้งนี้ไม่นับโควตา");
      return { as: a.text, told: differs(question, a.text), tokens: { sent: a.sent, got: a.got }, left: (await left(w.sql, me, "read")).left };
    } catch (e) {
      await back(w.sql, me.who, "read", name);
      if (e instanceof Silent) throw new No(503, "ai", "AI ไม่ตอบตอนนี้ ลองใหม่อีกครั้ง ครั้งนี้ไม่นับโควตา");
      throw e;
    }
  }

  // ---------------------------------------------------------------- a whole document: a summary, in one request

  function long(me: Me, body: any): [string, number] {
    if (body.kind !== "summary" && body.kind !== "translate") throw new No(400, "kind", "ไม่รู้จักงานนี้");
    const rule = (set.levels[me.level] as any)[body.kind];
    if (!rule.times) closed(me, body.kind);
    return [body.kind, rule.letters];
  }

  async function quote(me: Me, body: any) {
    const [kind, most] = long(me, body), n = body.letters;
    if (!Number.isInteger(n) || n < 1) throw new No(400, "letters", "ไม่รู้ว่าไฟล์ยาวเท่าไร");
    return { whole: n <= most, most, part: Math.min(100, Math.max(1, Math.floor(most * 100 / n))), left: (await left(w.sql, me, kind)).left, minutes: 1 };
  }

  async function job(me: Me, body: any, place: string) {
    const [kind, most] = long(me, body);
    let text = words(body, "text", LARGEST, "ข้อความในไฟล์").trim(), part = 100;
    const tap = words(body, "key", 64, "รหัสของงาน");
    agreed(body);
    if (text.length > most) {
      const short = first_part(text, most);
      part = Math.max(1, Math.floor(short.length * 100 / text.length));
      if (body.part !== true) throw new No(413, "long", `ไฟล์นี้ยาวเกินโควตาฟรี ทำได้ส่วนแรกราว ${part}% ของไฟล์`, { part, most });
      text = short;
    }
    await tidy();
    const id = randomBytes(12).toString("hex");
    const old = await together(async (q) => {
      const old = (await q`select id from saver.jobs where who = ${me.who} and tap = ${tap}`)[0];
      if (old) return old.id;
      if ((await q`select 1 from saver.jobs where who = ${me.who} and state = 'working'`).length) throw new No(409, "busy", "มีงานที่กำลังทำอยู่ รอให้เสร็จก่อนแล้วค่อยเริ่มงานใหม่");
      const name = await turn(q, me, kind);
      await guard(q, me.who, "jobs", "day", GUARD.jobs_started_a_day, "วันนี้เริ่มงานหลายครั้งแล้ว ลองใหม่พรุ่งนี้");
      if (me.level === "guest") {
        const no = "วันนี้มีคนลองสรุปเอกสารครบแล้ว ลองใหม่พรุ่งนี้ ครั้งนี้ไม่นับสิทธิ์ของคุณ";
        await guard(q, place, "guest jobs", "day", GUARD.guest_jobs_from_one_place_a_day, no);
        await guard(q, "all", "guest jobs", "day", GUARD.guest_jobs_a_day, no);
      }
      if (!await spend(q, kind, set.ai.kept_for_questions)) throw full();
      await q`insert into saver.jobs (id, who, tap, kind, state, ai, span, made, part) values (${id}, ${me.who}, ${tap}, ${kind}, 'working', ${set.ai.id}, ${name}, ${w.clock()}, ${part})`;
      return null;
    });
    if (!old) await seen(me.who, 1, 0);
    if (!old) w.later(run(id, text)); // the text stands nowhere but in the memory of this run
    return { id: old ?? id, left: (await left(w.sql, me, kind)).left };
  }

  async function run(id: string, text: string) {
    try {
      const a = await call(JOB, `TASK: สรุปทั้งไฟล์\n\nFILE text.txt:\n${text}`, 16000, GUARD.seconds_a_job, "summary", set.ai.kept_for_questions);
      const odd = unknown_figures(text, a.text);
      const told: string[] = odd.length ? ["ตัวเลขในสรุปที่ไม่พบในไฟล์ ให้ตรวจก่อนใช้: " + odd.slice(0, 12).join(", ") + (odd.length > 12 ? ` และอีก ${odd.length - 12}` : "")] : [];
      // 60,000 letters of one record after the other came back as 400, where a manual of that length gave 2,950 with every rule in it
      if (text.length > 10000 && a.text.length < text.length * 0.015) told.push("ผลสรุปสั้นมากเมื่อเทียบกับไฟล์ รายละเอียดอาจหายไป ถ้าไฟล์เป็นรายการยาวๆ ให้ถามเป็นยอดหรือทีละเรื่องแทน");
      await w.sql`update saver.jobs set state = 'done', ended = ${w.clock()}, result = ${a.text}, told = ${w.sql.json(told)}, sent = ${a.sent}, got = ${a.got} where id = ${id} and state = 'working'`;
    } catch (e) {
      console.log("job", e instanceof Silent ? "no answer" : (e as Error).name);
      await failed(id);
    }
  }

  const failed = (id: string) => together(async (q) => {
    const r = (await q`update saver.jobs set state = 'failed', ended = ${w.clock()}, no = 'AI ทำงานนี้ไม่สำเร็จ ครั้งนี้ไม่นับโควตา ลองใหม่ได้' where id = ${id} and state = 'working' returning who, kind, span`)[0];
    if (r) await back(q, r.who, r.kind, r.span);
  });

  async function show(me: Me, id: string) {
    await tidy();
    const r = (await w.sql`select * from saver.jobs where id = ${id} and who = ${me.who}`)[0];
    if (!r) throw new No(404, "job", "ไม่พบงานนี้ อาจลบไปแล้วหรือเก็บครบเวลาแล้ว");
    const out: any = { id, kind: r.kind, state: r.state, part: r.part, tokens: { sent: r.sent, got: r.got }, told: r.told, left: (await left(w.sql, me, r.kind)).left };
    if (r.state === "working") out.percent = Math.min(95, Math.floor((w.clock() - r.made) * 100 / 60));
    if (r.state === "failed") out.no = r.no;
    if (r.state === "done") {
      if (r.part < 100) out.told.unshift(`ทำเฉพาะส่วนแรกราว ${r.part}% ของไฟล์ ไม่ใช่ทั้งไฟล์`);
      Object.assign(out, { result: r.result, note: AI_MADE, kept_until: Math.floor(r.ended + GUARD.hours_a_result_is_kept * 3600) });
    }
    return out;
  }

  async function drop(me: Me, id: string) {
    if (!(await w.sql`delete from saver.jobs where id = ${id} and who = ${me.who} returning id`).length) throw new No(404, "job", "ไม่พบงานนี้ อาจลบไปแล้วหรือเก็บครบเวลาแล้ว");
    return { deleted: true };
  }

  /** Jobs whose run was cut off by the host, results whose time is over, counts of spans that are over, guests who never came again. */
  async function tidy() {
    const now = w.clock();
    for (const r of await w.sql`select id from saver.jobs where state = 'working' and made < ${now - GUARD.seconds_a_job - 40}`) await failed(r.id);
    await Promise.all([
      w.sql`delete from saver.jobs where state <> 'working' and ended < ${now - GUARD.hours_a_result_is_kept * 3600}`,
      w.sql`delete from saver.seen where day < ${new Date((now - 60 * 86400) * 1000).toISOString().slice(0, 10)}`,
      w.sql`delete from saver.uses where until < ${now}`,
      w.sql`delete from saver.codes where until < ${now}`,
      w.sql`delete from saver.tokens where used < ${now - (180 * 86400)}`,
    ]);
  }

  // ---------------------------------------------------------------- the door

  async function body(r: Request) {
    if (r.method !== "POST") return {};
    const raw = Number(r.headers.get("content-length") ?? 0) > LARGEST ? null : await r.text();
    if (raw === null || raw.length > LARGEST) throw new No(413, "size", "ข้อมูลที่ส่งมาใหญ่เกินไป");
    try {
      const x = JSON.parse(raw);
      if (x && typeof x === "object" && !Array.isArray(x)) return x;
    } catch { /* said below */ }
    throw new No(400, "form", "ข้อมูลที่ส่งมาไม่ถูกรูปแบบ");
  }

  async function answer(r: Request, path: string): Promise<[number, unknown]> {
    const at = `${r.method} ${path}`;
    await fresh();
    if (at === "GET /v1/health") return [200, { ok: true, trial: true, ways: { email: true, google: false }, ai: ready() }];
    if (at === "GET /v1/settings") {
      return [200, { app: set.app, message: set.message, look: set.look, open: set.open, levels: set.levels, plan: set.plan, ai: { on: ready(), name: set.ai.name, note: set.ai.note } }];
    }
    const place = "p" + await mark("place", r.headers.get("cf-connecting-ip") ?? r.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "");
    const given = await body(r);
    if (at === "POST /v1/start") return [200, await start(place)];
    const me = await whoever((r.headers.get("authorization") ?? "").replace(/^Bearer /, "").trim());
    try {
      return await inside(at, r, path, me, given, place);
    } catch (e) {
      if (e instanceof No && e.why === "full") await seen(me.who, 0, 1);
      throw e;
    }
  }

  async function inside(at: string, r: Request, path: string, me: Me, given: any, place: string): Promise<[number, unknown]> {
    switch (at) {
      case "GET /v1/me": return [200, await about(me)];
      case "POST /v1/code": return [200, await code(given, place)];
      case "POST /v1/enter": return [200, await enter(me, given)];
      case "POST /v1/leave": return [200, await leave(me)];
      case "POST /v1/forget": return [200, await forget(me)];
      case "POST /v1/read": return [200, await read(me, given)];
      case "POST /v1/quote": return [200, await quote(me, given)];
      case "POST /v1/jobs": return [202, await job(me, given, place)];
    }
    const m = /^\/v1\/jobs\/([0-9a-f]{24})(\/again)?$/.exec(path);
    if (m && m[2] && r.method === "POST") throw new No(409, "state", "งานนี้ทำต่อไม่ได้"); // a summary is one request: it is whole or it failed
    if (m && !m[2] && r.method === "GET") return [200, await show(me, m[1])];
    if (m && !m[2] && r.method === "DELETE") return [200, await drop(me, m[1])];
    throw new No(404, "path", "ไม่มีหน้านี้");
  }

  return async (r: Request): Promise<Response> => {
    if (r.method === "OPTIONS") return new Response(null, { status: 204, headers: HEAD });
    let status = 500, x: unknown = { no: "ระบบขัดข้อง ลองใหม่อีกครั้ง", why: "fault" };
    try {
      [status, x] = await answer(r, new URL(r.url).pathname.replace(/^(?:\/functions\/v1)?\/thai-saver(?=\/)/, ""));
    } catch (e) {
      if (e instanceof No) [status, x] = [e.status, { no: e.message, why: e.why, ...e.more }];
      else console.log("fault", (e as Error).name, String((e as any).code ?? ""));
    }
    return new Response(JSON.stringify(x), { status, headers: HEAD });
  };
}
