-- The same board, and how many different people asked an AI in 1, 7 and 30 days: the days can't be added up, for one person is in many.
create or replace function saver.board() returns text language sql stable set search_path = '' as $$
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
    'people', json_build_object('1', (select count(distinct who) from saver.seen where asked > 0 and day = d), '7', (select count(distinct who) from saver.seen where asked > 0 and day > to_char(d::date - 7, 'YYYY-MM-DD')), '30', (select count(distinct who) from saver.seen where asked > 0 and day > to_char(d::date - 30, 'YYYY-MM-DD'))),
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
