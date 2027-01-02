-- The owner's dashboard. Two doors, both only for the owner of the database: saver.board() tells, saver.change() sets one value.
-- No address, question, file name or text is told: only counts, and for each member a short code made from the mark.

-- Counts that the other tables forget. Only numbers; the day is the one the AI's quota runs by, as in saver.spent and saver.seen.
create table saver.days (day text, what text, n int not null, primary key (day, what));
alter table saver.days enable row level security;
revoke all on saver.days from public, anon, authenticated, service_role;

-- Who changed what in the settings, by the dashboard or by the table editor.
create table saver.changes (id bigint generated always as identity primary key, at timestamptz not null default now(), name text not null, old text not null, new text not null);
alter table saver.changes enable row level security;
revoke all on saver.changes from public, anon, authenticated, service_role;

create function saver.ai_day() returns text language sql stable set search_path = '' as $$ select to_char(now() at time zone 'America/Los_Angeles', 'YYYY-MM-DD') $$;

create function saver.count_day() returns trigger language plpgsql set search_path = '' as $$
declare w text := tg_argv[0];
begin
  -- a count that fails must never stop the service
  begin
    if w = 'token' then w := case new.level when 'member' then 'sign_in' else 'new_guest' end;
    elsif w = 'job' then w := 'job_' || new.state; end if;
    insert into saver.days values (saver.ai_day(), w, 1) on conflict (day, what) do update set n = days.n + 1;
  exception when others then null;
  end;
  return null;
end $$;
create trigger count_day after insert on saver.tokens for each row execute function saver.count_day('token');
create trigger count_day after update of state on saver.jobs for each row when (old.state = 'working' and new.state in ('done', 'failed')) execute function saver.count_day('job');

create function saver.keep_change() returns trigger language plpgsql set search_path = '' as $$
begin
  new.changed := now();
  insert into saver.changes (name, old, new) values (new.name, old.value, new.value);
  return new;
end $$;
create trigger keep_change before update of value on saver.settings for each row when (old.value is distinct from new.value) execute function saver.keep_change();

/* What may be set from the dashboard, with the bounds of limits.ts, which passes over what is outside them: here it is refused aloud.
   Not here, so refused: the model, the look, and anything about warnings, which is no setting at all. */
create function saver.change(the_name text, the_value text) returns text language plpgsql set search_path = '' as $$
declare
  v text := btrim(the_value, E' \t\r\n'); bound int[]; other text;
begin
  select b into bound from (values
    ('ai_requests_a_day', array[0, 400]), ('guest_reads_a_day', array[0, 50]), ('member_reads_a_day', array[0, 400]),
    ('guest_summaries', array[0, 20]), ('member_summaries_a_month', array[0, 100]),
    ('guest_summary_letters', array[1000, 100000]), ('member_summary_letters', array[1000, 100000]),
    ('guest_file_mb', array[1, 50]), ('member_file_mb', array[1, 50]), ('guest_files_kept', array[0, 50]), ('member_files_kept', array[0, 50]),
    ('app_latest', array[0, 1000000]), ('app_least', array[0, 1000000])) as t(n, b) where n = the_name;
  if bound is not null then
    if v is null or v !~ '^[0-9]{1,7}$' or v::int not between bound[1] and bound[2] then
      raise exception 'ใส่ได้ตั้งแต่ % ถึง %', bound[1], bound[2];
    end if;
    v := v::int::text;
    if the_name in ('app_latest', 'app_least') then
      select value into other from saver.settings where name = case the_name when 'app_latest' then 'app_least' else 'app_latest' end;
      if other ~ '^[0-9]{1,7}$' and (case the_name when 'app_least' then v::int > other::int else v::int < other::int end) then
        raise exception 'รุ่นต่ำสุดที่ใช้ได้ต้องไม่สูงกว่ารุ่นล่าสุด';
      end if;
    end if;
  elsif the_name in ('ai_on', 'open') then
    if v is null or v not in ('yes', 'no') then raise exception 'ใส่ได้แค่ yes หรือ no'; end if;
  elsif the_name = 'guest_documents_each' then
    if v is null or v not in ('once', 'month') then raise exception 'ใส่ได้แค่ once หรือ month'; end if;
  elsif the_name = 'app_url' then
    if v is null or v <> '' and (length(v) > 400 or v !~ '^https://github\.com/bunnawich4725-hub/thai-saver/\S+$') then raise exception 'ลิงก์ต้องอยู่ใน github.com/bunnawich4725-hub/thai-saver แอปเปิดได้เฉพาะที่นั่น'; end if;
  elsif the_name = 'app_name' then
    if v is null or length(v) > 40 or v ~ E'[\r\n]' then raise exception 'ชื่อรุ่นยาวได้ 40 ตัวอักษร บรรทัดเดียว'; end if;
  elsif the_name in ('app_news', 'message') then
    if v is null or length(v) > 600 then raise exception 'ยาวได้ 600 ตัวอักษร'; end if;
  else
    raise exception 'ค่านี้ปรับจากแดชบอร์ดไม่ได้';
  end if;
  update saver.settings set value = v where name = the_name;
  if not found then raise exception 'ไม่พบค่านี้ในตาราง'; end if;
  return saver.board();
end $$;

/* Everything the dashboard shows, as JSON in base64: what the owner once typed can then not be taken for anything else on its way. */
create function saver.board() returns text language sql stable set search_path = '' as $$
  with today as (select saver.ai_day() as d, extract(epoch from now()) as s, to_char(now() at time zone 'Asia/Bangkok', 'YYYY-MM-DD') as thai),
  span as (select to_char(x, 'YYYY-MM-DD') as day from today, generate_series(d::date - 59, d::date, interval '1 day') x),
  daily as (select span.day,
      (select count(*) from saver.seen where seen.day = span.day and asked > 0) as people,
      (select coalesce(sum(refused), 0) from saver.seen where seen.day = span.day) as turned_away,
      (select coalesce(sum(requests), 0) from saver.spent where spent.day = span.day and kind = 'read') as reads,
      (select coalesce(sum(requests), 0) from saver.spent where spent.day = span.day and kind = 'summary') as summaries,
      (select coalesce(sum(requests), 0) from saver.spent where spent.day = span.day) as requests,
      (select coalesce(sum(sent), 0) from saver.spent where spent.day = span.day) as sent,
      (select coalesce(sum(got), 0) from saver.spent where spent.day = span.day) as got,
      (select coalesce(sum(n), 0) from saver.days where days.day = span.day and what = 'new_guest') as new_guests,
      (select coalesce(sum(n), 0) from saver.days where days.day = span.day and what = 'sign_in') as sign_ins,
      (select coalesce(sum(n), 0) from saver.days where days.day = span.day and what = 'job_done') as jobs_done,
      (select coalesce(sum(n), 0) from saver.days where days.day = span.day and what = 'job_failed') as jobs_failed
    from span),
  people as (select who, count(*) as devices, max(used) as used from saver.tokens where level = 'member' group by who)
  select translate(encode(convert_to(json_build_object(
    'now', floor(s), 'today', d,
    'day_ends', floor(extract(epoch from ((d::date + 1)::timestamp at time zone 'America/Los_Angeles'))),
    'counted_since', (select min(day) from saver.days),
    'days', (select json_agg(daily order by day) from daily),
    'guests', json_build_object('all', (select count(*) from saver.tokens where level = 'guest'), 'week', (select count(*) from saver.tokens where level = 'guest' and used > s - 7 * 86400)),
    'members', json_build_object('all', (select count(*) from people), 'week', (select count(*) from people where used > s - 7 * 86400), 'invited', (select count(*) from saver.invited)),
    'list', (select coalesce(json_agg(json_build_object('code', upper(right(p.who, 5)), 'devices', devices, 'used', floor(used),
        'reads', (select coalesce(sum(n), 0) from saver.uses u where u.who = p.who and what = 'read' and u.span = thai),
        'summaries', (select coalesce(sum(n), 0) from saver.uses u where u.who = p.who and what = 'summary' and u.span = left(thai, 7))) order by used desc), '[]') from (select * from people order by used desc limit 100) p),
    'working', (select count(*) from saver.jobs where state = 'working'),
    'bytes', pg_catalog.pg_database_size(pg_catalog.current_database()),
    'settings', (select json_object_agg(name, value) from saver.settings),
    'changes', (select coalesce(json_agg(json_build_object('at', floor(extract(epoch from at)), 'name', name, 'old', old, 'new', new) order by id desc), '[]') from (select * from saver.changes order by id desc limit 20) c)
  )::text, 'UTF8'), 'base64'), E'\n', '') from today
$$;

revoke all on function saver.ai_day(), saver.count_day(), saver.keep_change(), saver.change(text, text), saver.board() from public, anon, authenticated, service_role;
