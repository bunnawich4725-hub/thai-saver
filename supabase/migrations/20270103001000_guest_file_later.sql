-- 0: the app does not yet treat guests and members apart; 1 on the day that signing up is opened.
update saver.settings set value = '0', about = 'แอปจำไฟล์ล่าสุดให้คนที่ยังไม่สมัครกี่ไฟล์ 0 คือยังไม่แยกจากสมาชิก เปลี่ยนเป็น 1 วันที่เปิดสมัคร' where name = 'guest_files_kept';
