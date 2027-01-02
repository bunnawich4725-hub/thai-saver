// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
// The figures of the service on the net. The plan is that of server/limits.json; until it is opened, only invited members reach the AI.

// What stands here holds where the table saver.settings says nothing that makes sense.

type Rule = { times: number; each: string; letters?: number };
export type Level = { files_kept: number; file_mb: number; read: Rule; summary: Rule; translate: Rule };
// The plan. file_mb: the largest file for a summary or translation, looked at by the app, which has the file; the letters are looked at here. "once": for each phone one time and never again; the setting guest_documents_each can make it a month.
const PLAN: { guest: Level; member: Level } = {
  guest: { files_kept: 1, file_mb: 2, read: { times: 5, each: "day" }, summary: { times: 1, each: "once", letters: 20000 }, translate: { times: 1, each: "once", letters: 20000 } },
  member: { files_kept: 3, file_mb: 10, read: { times: 20, each: "day" }, summary: { times: 5, each: "month", letters: 60000 }, translate: { times: 2, each: "month", letters: 30000 } },
};
const shut = (x: Rule): Rule => ({ ...x, times: 0, ...(x.letters === undefined ? {} : { letters: 0 }) });

const AI = {
  id: "standard",
  name: "AI มาตรฐาน",
  service: "gemini",
  model: "gemini-3.5-flash-lite",
  url: "https://generativelanguage.googleapis.com/v1beta/openai",
  requests_a_day: 50,
  kept_for_questions: 10,
  day_of: "America/Los_Angeles",
  note: "เมื่อให้ AI ช่วยอ่านคำถาม แอปจะส่งคำถามและชื่อคอลัมน์ไปที่ Google Gemini ผ่านเซิร์ฟเวอร์ของแอป ไม่ส่งตัวเลขในตาราง ถ้าสั่งสรุปเอกสาร จะส่งข้อความทั้งเอกสาร รอบทดลองนี้ใช้ Gemini แบบฟรี Google อาจนำข้อความไปปรับปรุงบริการ และอาจมีคนอ่าน จึงใช้ได้กับไฟล์ที่แต่งขึ้นเท่านั้น ห้ามใส่ข้อมูลส่วนตัวหรือความลับ",
};

export const GUARD = {
  tries_for_each_time: 3,
  new_guests_from_one_place_a_day: 20,
  new_guests_a_day: 200,
  codes_for_one_address_an_hour: 3,
  codes_from_one_place_an_hour: 10,
  jobs_started_a_day: 10,
  guest_jobs_from_one_place_a_day: 5, // a new installation is a new guest, so what guests may have together is bounded too
  guest_jobs_a_day: 15,
  seconds_a_question: 25,
  seconds_a_job: 120,
  hours_a_result_is_kept: 24,
};

export type Settings = { open: boolean; plan: typeof PLAN; levels: Record<string, Level>; ai: typeof AI & { on: boolean }; app: { latest: number; least: number; name: string; url: string; news: string }; message: string; look: Record<string, string | number | boolean> };

// What of the app's look may come from here. Warnings, how a question was understood and where a file goes are not among them, so they can't be switched off.
const LOOK = ["main", "ground", "size", "round", "touch", "mouse", "hint", "next", "sampleText", "rowsText", "takeText", "tips", "sample", "lines", "bars", "picture", "excel"];

function look(typed = "{}"): Settings["look"] {
  try {
    const x = JSON.parse(typed);
    return Object.fromEntries(LOOK.filter((k) => ["number", "boolean"].includes(typeof x[k]) || typeof x[k] === "string" && x[k].length <= 200).map((k) => [k, x[k]]));
  } catch {
    return {};
  }
}

/** The settings with what the owner typed in the table; a value that makes no sense is passed over. */
export function settings(rows: { name: string; value: string }[] = []): Settings {
  const typed = new Map(rows.map((r) => [r.name, r.value.trim()]));
  const number = (name: string, most: number, usual: number) => {
    const x = typed.get(name) ?? "";
    return /^\d{1,9}$/.test(x) && Number(x) <= most ? Number(x) : usual;
  };
  const text = (name: string, usual: string, good = /^[^]{1,600}$/) => good.test(typed.get(name) ?? "") ? typed.get(name)! : usual;
  const g = PLAN.guest, m = PLAN.member, each = text("guest_documents_each", "once", /^(once|month)$/), open = typed.get("open")?.toLowerCase() === "yes";
  const letters = (name: string, usual: number) => Math.max(1000, number(name, 100000, usual));
  const plan = {
    guest: {
      files_kept: number("guest_files_kept", 50, g.files_kept), file_mb: number("guest_file_mb", 50, g.file_mb), read: { ...g.read, times: number("guest_reads_a_day", 50, g.read.times) },
      summary: { times: number("guest_summaries", 20, g.summary.times), each, letters: letters("guest_summary_letters", g.summary.letters!) }, translate: { ...g.translate, each },
    },
    member: {
      ...m, files_kept: number("member_files_kept", 50, m.files_kept), file_mb: number("member_file_mb", 50, m.file_mb), read: { ...m.read, times: number("member_reads_a_day", 400, m.read.times) },
      summary: { ...m.summary, times: number("member_summaries_a_month", 100, m.summary.times), letters: letters("member_summary_letters", m.summary.letters!) },
    },
  };
  return {
    open, plan,
    levels: { // what holds now: translation is not built here, and guests get nothing from an AI before the service is opened
      guest: open ? { ...plan.guest, translate: shut(plan.guest.translate) } : { files_kept: 0, file_mb: plan.guest.file_mb, read: shut(plan.guest.read), summary: shut(plan.guest.summary), translate: shut(plan.guest.translate) },
      member: { ...plan.member, translate: shut(plan.member.translate) },
    },
    ai: { ...AI, on: typed.get("ai_on")?.toLowerCase() !== "no", model: text("ai_model", AI.model, /^gemini-[a-z0-9.-]{1,60}$/), name: text("ai_name", AI.name, /^.{1,40}$/), requests_a_day: number("ai_requests_a_day", 400, AI.requests_a_day) },
    app: { latest: number("app_latest", 1e9, 0), least: number("app_least", 1e9, 0), name: text("app_name", "", /^.{1,40}$/), url: text("app_url", "", /^https:\/\/\S{4,400}$/), news: text("app_news", "") },
    message: text("message", ""),
    look: look(typed.get("look")),
  };
}
