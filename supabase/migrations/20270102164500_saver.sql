-- Everything of the service stands in a schema that the public API of Supabase does not show. Only the function, which signs in as the owner of the tables, reads it.
create schema saver;
revoke all on schema saver from public;

create table saver.secret (one boolean primary key default true check (one), key bytea not null);
insert into saver.secret (key) values (extensions.gen_random_bytes(32));
create table saver.invited (who text primary key);
create table saver.tokens (mark text primary key, who text not null, level text not null, used double precision not null);
create index on saver.tokens (who);
create table saver.codes (who text primary key, mark text not null, until double precision not null, wrong int not null default 0);
create table saver.uses (who text, what text, span text, n int not null, until double precision not null, primary key (who, what, span));
create table saver.spent (ai text, day text, kind text, requests int not null default 0, sent int not null default 0, got int not null default 0, primary key (ai, day, kind));
create table saver.jobs (id text primary key, who text not null, tap text not null, kind text not null, state text not null, ai text not null, span text not null, made double precision not null, ended double precision,
  part int not null, sent int not null default 0, got int not null default 0, told jsonb not null default '[]', result text, no text not null default '', unique (who, tap));

-- A second lock, should the schema ever be shown by mistake: no rule lets anyone in.
alter table saver.secret enable row level security;
alter table saver.invited enable row level security;
alter table saver.tokens enable row level security;
alter table saver.codes enable row level security;
alter table saver.uses enable row level security;
alter table saver.spent enable row level security;
alter table saver.jobs enable row level security;
revoke all on all tables in schema saver from public, anon, authenticated, service_role;
