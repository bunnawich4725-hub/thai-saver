insert into saver.settings (name, value, about) values
  ('open', 'no', 'เปิดให้คนไม่สมัครใช้ AI ตามแผน: yes หรือ no ถ้า no ตัวเลขของคนไม่สมัครยังไม่มีผล'),
  ('guest_summaries', '1', 'คนที่ยังไม่สมัคร สรุปเอกสารได้กี่ไฟล์'),
  ('guest_summary_letters', '20000', 'คนที่ยังไม่สมัคร สรุปได้ยาวสุดกี่ตัวอักษรต่อไฟล์'),
  ('guest_file_mb', '2', 'คนที่ยังไม่สมัคร ไฟล์ใหญ่สุดที่ส่งให้ AI สรุปหรือแปล (MB)'),
  ('member_file_mb', '10', 'สมาชิก ไฟล์ใหญ่สุดที่ส่งให้ AI สรุปหรือแปล (MB)'),
  ('guest_documents_each', 'once', 'สิทธิ์สรุปของคนไม่สมัคร: once ครั้งเดียวต่อเครื่อง หรือ month ทุกเดือน');
update saver.settings set value = '5' where name = 'guest_reads_a_day';
update saver.settings set value = '1', about = 'แอปจำไฟล์ล่าสุดให้คนที่ยังไม่สมัครกี่ไฟล์ มีผลเมื่อ open เป็น yes' where name = 'guest_files_kept';
