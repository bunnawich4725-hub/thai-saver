// The dashboard page against the real saver.board() and saver.change() of a Postgres on this computer; only the connector is played.
//   SAVER_TEST_DB=postgres://... PLAYWRIGHT=/path/to/playwright-core SHOTS=/folder node tests/dashboard.js
//   (the database as tests/board.ts leaves it, filled with made-up rows)
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright-core');
const DB = process.env.SAVER_TEST_DB, psql = (q) => execFileSync('psql', ['-XAtq', '-v', 'ON_ERROR_STOP=1', DB, '-c', q], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
let bad = 0; const ok = (what, x) => { console.log(x ? 'ok  ' : 'BAD ', what); if (!x) bad++; };
(async () => {
  const exe = process.env.CHROMIUM, b = await chromium.launch(exe ? { executablePath: exe } : {});
  const html = fs.readFileSync(path.join(__dirname, '../dashboard/index.html'), 'utf8'), asked = []; let fail = null;
  const open = async (opt = {}, hash = '') => {
    const c = await b.newContext({ viewport: { width: 384, height: 800 }, deviceScaleFactor: 2, ...opt }), p = await c.newPage(); p.faults = [];
    p.on('pageerror', (e) => p.faults.push(String(e)));
    await p.exposeFunction('__ask', async (server, tool, input) => {
      asked.push({ server, tool, input });
      if (fail) return { error: fail };
      try { const x = psql(input.query); return { content: [{ type: 'text', text: JSON.stringify({ result: 'Below is the result <untrusted-data-1>\n' + JSON.stringify([{ b: x }]) + '\n</untrusted-data-1>' }) }] }; }
      catch (e) { return { error: { code: 'tool_error', message: 'Failed to run sql query: ERROR:  P0001: ' + String(e.stderr).replace(/^ERROR:\s*/, '') } }; }
    });
    await p.addInitScript(() => { window.claude = { use: async () => ({ callTool: async (...a) => { const r = await window.__ask(...a); if (r.error) throw r.error; return r; } }) }; });
    await p.route('http://board/**', (r) => r.fulfill({ contentType: 'text/html', body: html }));
    await p.route(/googleapis|gstatic/, (r) => r.abort());
    await p.goto('http://board/' + hash); await p.waitForSelector('#wait', { state: 'hidden' });
    return p;
  };
  const shot = async (p, n) => process.env.SHOTS && p.screenshot({ path: `${process.env.SHOTS}/${n}.png`, fullPage: true });
  const wide = (p) => p.evaluate(() => document.documentElement.scrollWidth > innerWidth);

  let p = await open();
  const used = +psql(`select sum(requests) from saver.spent where day = saver.ai_day()`), people = +psql(`select count(*) from saver.seen where day = saver.ai_day() and asked > 0`);
  ok('requests used are those of the table', (await p.innerText('.tiles .card >> nth=2')).replace(/\s+/g, ' ').endsWith(` ${used} / 50`));
  ok('people today', (await p.innerText('.tiles .card >> nth=1')).endsWith(String(people)));
  for (const t of ['members', 'settings', 'news', 'overview']) { await p.click(`[data-p=${t}]`); await p.waitForSelector('#p-' + t, { state: 'visible' }); ok('no page is wider than the phone: ' + t, !await wide(p)); await shot(p, t); }
  await p.click('[data-r="30"]'); ok('30 days drawn, and people counted once', await p.locator('#c-ai [data-i]').count() === 30 && (await p.innerText('.tiles .card >> nth=1')).endsWith(psql(`select count(distinct who) from saver.seen where asked > 0 and day > to_char(saver.ai_day()::date - 30, 'YYYY-MM-DD')`)));

  await p.click('[data-p=settings]');
  await p.fill('#f-ai_requests_a_day', '999'); ok('a figure out of bounds is told at once', (await p.innerText('#e-ai_requests_a_day')).includes('400') && await p.isDisabled('#look'));
  await p.fill('#f-ai_requests_a_day', '55'); await p.click('[data-of=ai_requests_a_day] >> nth=1'); await p.check('#f-open');
  await p.click('[data-p=news]'); await p.fill('#f-app_latest', '7'); await p.fill('#f-app_least', '6'); ok('one tab at a time', (await p.innerText('#look')).includes('(2)')); await p.click('[data-p=settings]');
  await p.click('#look'); await shot(p, 'sure');
  const sure = await p.innerText('#sure'); ok('opening to all is warned of', sure.includes('ทุกคนจะใช้ AI ได้ทันที') && sure.includes('50 เป็น 60'));
  ok('nothing is saved before the yes', psql(`select value from saver.settings where name = 'open'`) === 'no');
  await p.click('#yes'); await p.waitForSelector('#sure', { state: 'hidden' });
  ok('the other tab is not saved with it', psql(`select value from saver.settings where name = 'app_latest'`) === '0');
  await p.click('[data-p=news]'); await p.click('#look'); ok('older versions are warned of', (await p.innerText('#sure')).includes('ต่ำกว่า 6')); await p.click('#yes'); await p.waitForSelector('#sure', { state: 'hidden' }); await p.click('[data-p=settings]');
  ok('two and two saved', psql(`select string_agg(value, ',' order by name) from saver.settings where name in ('ai_requests_a_day','app_latest','app_least','open')`) === '60,7,6,yes');
  ok('the page shows them', await p.inputValue('#f-ai_requests_a_day') === '60' && await p.isDisabled('#look'));

  await p.click('[data-p=news]');
  const odd = `ปิดคืนนี้ '); drop table saver.settings; -- <img src=x onerror="window.hit=1"> \\ 🙂`;
  await p.fill('#f-message', odd); await p.reload(); await p.waitForSelector('#wait', { state: 'hidden' });
  ok('what was typed is still there after a reload', await p.inputValue('#f-message') === odd);
  await p.click('#look'); await p.click('#yes'); await p.waitForSelector('#sure', { state: 'hidden' });
  ok('odd text is saved as text', psql(`select value from saver.settings where name = 'message'`) === odd);
  await p.click('[data-p=settings]'); ok('and runs nowhere', !await p.evaluate(() => window.hit) && !await p.locator('main img').count());

  psql(`update saver.settings set value = '9' where name = 'app_least'; update saver.settings set value = '9' where name = 'app_latest'`); // somebody else changed it meanwhile
  await p.click('[data-p=news]'); await p.fill('#f-app_latest', '8'); await p.fill('#f-app_name', 'x'); await p.click('#look'); await p.click('#yes'); await p.waitForSelector('#sure', { state: 'hidden' });
  ok('a refusal of the server is told and nothing of the lot is saved', (await p.innerText('#trouble')).includes('รุ่นต่ำสุด') && psql(`select value from saver.settings where name = 'app_name'`) === '');

  fail = { code: 'server_unavailable', message: 'x' }; await p.click('#look'); await p.click('#yes'); await p.waitForSelector('#sure', { state: 'hidden' });
  ok('an unsure save says so', (await p.innerText('#trouble')).includes('ไม่แน่ใจ')); 
  for (const code of ['server_not_connected', 'needs_reauth', 'blocked_by_policy', 'approval_required']) { fail = { code, message: 'x' }; await p.click('#reload'); await p.waitForFunction(() => !document.getElementById('reload').disabled); ok(code + ': told, and no figures stay', await p.isVisible('#trouble') && await p.isHidden('#p-news')); }
  fail = null; await p.click('#reload'); await p.waitForSelector('#p-news', { state: 'visible' }); ok('comes back', await p.isHidden('#trouble'));
  ok('only the two doors are ever asked', asked.every((a) => a.server === 'Supabase' && a.tool === 'execute_sql' && /^select (saver\.board\(\) as b$|b from \(values \(0, saver\.change\('[a-z_]+', convert_from\(decode\('[A-Za-z0-9+/=]*', 'base64'\), 'UTF8'\)\)\))/.test(a.input.query)));
  ok('no fault of the page', !p.faults.length || console.log(p.faults));
  p = await open({ colorScheme: 'dark' }); await shot(p, 'dark');
  p = await open({ viewport: { width: 1100, height: 800 }, deviceScaleFactor: 1 }); ok('wide screen', !await wide(p)); await shot(p, 'wide');
  await b.close(); console.log(bad ? bad + ' BAD' : 'all right'); process.exit(bad ? 1 : 0);
})();
