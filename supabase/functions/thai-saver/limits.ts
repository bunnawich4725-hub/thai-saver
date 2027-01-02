// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
// The figures of the trial on the net. Like server/limits.json, but: an AI only for invited members, no translation yet, 50 requests a day in all.

// What stands here holds where the table saver.settings says nothing that makes sense.

// deno-lint-ignore no-explicit-any
const LEVELS: Record<string, any> = {
  guest: { files_kept: 1, read: { times: 0, each: "day" }, summary: { times: 0, each: "month", letters: 0 }, translate: { times: 0, each: "month", letters: 0 } },
  member: { files_kept: 3, read: { times: 20, each: "day" }, summary: { times: 5, each: "month", letters: 60000 }, translate: { times: 0, each: "month", letters: 0 } },
};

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
  seconds_a_question: 25,
  seconds_a_job: 120,
  hours_a_result_is_kept: 24,
};

export type Settings = { levels: typeof LEVELS; ai: typeof AI & { on: boolean }; app: { latest: number; least: number; name: string; url: string; news: string }; message: string; look: Record<string, string | number | boolean> };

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
  const g = LEVELS.guest, m = LEVELS.member;
  return {
    levels: {
      guest: { ...g, files_kept: number("guest_files_kept", 50, g.files_kept), read: { ...g.read, times: number("guest_reads_a_day", 50, g.read.times) } },
      member: {
        ...m, files_kept: number("member_files_kept", 50, m.files_kept), read: { ...m.read, times: number("member_reads_a_day", 400, m.read.times) },
        summary: { ...m.summary, times: number("member_summaries_a_month", 100, m.summary.times), letters: Math.max(1000, number("member_summary_letters", 100000, m.summary.letters)) },
      },
    },
    ai: { ...AI, on: typed.get("ai_on")?.toLowerCase() !== "no", model: text("ai_model", AI.model, /^gemini-[a-z0-9.-]{1,60}$/), name: text("ai_name", AI.name, /^.{1,40}$/), requests_a_day: number("ai_requests_a_day", 400, AI.requests_a_day) },
    app: { latest: number("app_latest", 1e9, 0), least: number("app_least", 1e9, 0), name: text("app_name", "", /^.{1,40}$/), url: text("app_url", "", /^https:\/\/\S{4,400}$/), news: text("app_news", "") },
    message: text("message", ""),
    look: look(typed.get("look")),
  };
}
