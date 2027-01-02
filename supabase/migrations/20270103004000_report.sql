-- For the day when free is not enough: how many asked, how many were turned away because the day was full. Marks only, kept 60 days.
create table saver.seen (day text, who text, asked int not null default 0, refused int not null default 0, primary key (day, who));
alter table saver.seen enable row level security;
revoke all on saver.seen from public, anon, authenticated, service_role;
create view saver.report with (security_invoker = true) as
  select day, count(*) filter (where asked > 0) as people, coalesce(sum(refused), 0) as turned_away, count(*) filter (where refused > 0) as people_turned_away,
    (select coalesce(sum(requests), 0) from saver.spent s where s.day = n.day) as requests, (select coalesce(sum(sent), 0) from saver.spent s where s.day = n.day) as tokens_sent, (select coalesce(sum(got), 0) from saver.spent s where s.day = n.day) as tokens_got
  from saver.seen n group by day order by day desc;
revoke all on saver.report from public, anon, authenticated, service_role;
