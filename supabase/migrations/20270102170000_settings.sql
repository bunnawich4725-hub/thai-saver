-- What the owner may change at any time, without a new app and without a new function. Everything is text, so that it can be typed in the table editor of Supabase on a phone.
-- A value that makes no sense is passed over and the one in limits.ts holds. Nobody but the owner of the project reaches this table.
create table saver.settings (name text primary key, value text not null, about text not null default '', changed timestamptz not null default now());
alter table saver.settings enable row level security;
revoke all on saver.settings from public, anon, authenticated, service_role;
insert into saver.settings (name, value, about) values
  ('ai_on', 'yes', 'เปิดใช้ AI: yes หรือ no'),
  ('ai_model', 'gemini-3.5-flash-lite', 'ชื่อรุ่นของ Gemini ที่ใช้'),
  ('ai_name', 'AI มาตรฐาน', 'ชื่อ AI ที่แสดงในแอป'),
  ('ai_requests_a_day', '50', 'เรียก AI รวมทุกคนได้กี่ครั้งต่อวัน สูงสุด 400'),
  ('guest_reads_a_day', '0', 'คนที่ยังไม่สมัคร ให้ AI ช่วยอ่านคำถามได้กี่ครั้งต่อวัน'),
  ('member_reads_a_day', '20', 'สมาชิก ให้ AI ช่วยอ่านคำถามได้กี่ครั้งต่อวัน'),
  ('member_summaries_a_month', '5', 'สมาชิก สรุปเอกสารได้กี่ไฟล์ต่อเดือน'),
  ('member_summary_letters', '60000', 'สรุปได้ยาวสุดกี่ตัวอักษรต่อไฟล์ สูงสุด 100000'),
  ('member_files_kept', '3', 'แอปจำไฟล์ล่าสุดให้สมาชิกกี่ไฟล์'),
  ('app_latest', '0', 'เลขรุ่นใหม่สุดของแอป (versionCode) 0 คือไม่แจ้ง'),
  ('app_least', '0', 'เลขรุ่นต่ำสุดที่ยังใช้ส่วนออนไลน์ได้ 0 คือได้ทุกรุ่น'),
  ('app_name', '', 'ชื่อรุ่นใหม่ที่แสดง'),
  ('app_url', '', 'ลิงก์โหลดรุ่นใหม่ ต้องขึ้นต้นด้วย https://'),
  ('app_news', '', 'รุ่นใหม่มีอะไรเปลี่ยน'),
  ('message', '', 'ประกาศที่แสดงในแอป ว่างคือไม่แสดง');
