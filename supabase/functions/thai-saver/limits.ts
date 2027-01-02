// Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
// The figures of the trial on the net. Like server/limits.json, but: an AI only for invited members, no translation yet, 50 requests a day in all.

export const LEVELS: Record<string, any> = {
  guest: { files_kept: 0, read: { times: 0, each: "day" }, summary: { times: 0, each: "month", letters: 0 }, translate: { times: 0, each: "month", letters: 0 } },
  member: { files_kept: 3, read: { times: 20, each: "day" }, summary: { times: 5, each: "month", letters: 60000 }, translate: { times: 0, each: "month", letters: 0 } },
};

export const AI = {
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
