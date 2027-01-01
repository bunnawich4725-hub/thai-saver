// The built page in Chromium as a Pixel phone, under the same content rules as an artifact: node web/tests/phone.cjs DIST FILES OUT
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [dist, files, out] = process.argv.slice(2).map((p) => path.resolve(p));
fs.mkdirSync(out, { recursive: true });
const KIND = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', wasm: 'application/wasm', woff2: 'font/woff2', txt: 'text/plain; charset=utf-8' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; worker-src 'self' blob:; connect-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src data: blob:; font-src 'self' data:";
const asked = [];
const server = http.createServer((q, r) => {
  asked.push(q.url);
  const p = path.join(dist, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
  if (!p.startsWith(dist) || !fs.existsSync(p)) return r.writeHead(404).end();
  r.writeHead(200, { 'content-type': KIND[p.split('.').pop()], 'content-security-policy': CSP }).end(fs.readFileSync(p));
}).listen(0);
let bad = 0;
const ok = (name, yes, more = '') => { console.log(yes ? 'ok  ' : 'BAD ', name, yes ? '' : more); bad += !yes; };
let page, errors = [], outside = [];
(async () => {
  const browser = await chromium.launch(), ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'th-TH', timezoneId: 'Asia/Bangkok' }); page = await ctx.newPage();
  page.setDefaultTimeout(15000); process.on('unhandledRejection', () => {});
  page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
  page.on('request', (q) => { if (!/^(blob:|data:)/.test(q.url()) && new URL(q.url()).hostname !== 'localhost') outside.push(q.url()); });
  const snap = (n) => page.screenshot({ path: `${out}/${n}.png` });
  const open = async (f) => { await page.locator('input[type=file]:visible, label:visible input[type=file]').first().setInputFiles({ name: f, mimeType: 'application/octet-stream', buffer: fs.readFileSync(path.join(files, f)) }); await page.waitForFunction(() => !document.querySelector('.wait') && document.querySelector('#talk .card'), null, { timeout: 25000 }); };
  const ask = async (q) => { await page.fill('#q', q); await page.tap('#send'); await done(); return last(); };
  const done = () => page.waitForFunction(() => !document.querySelector('.wait'), null, { timeout: 25000 });
  const last = () => page.locator('.turn').last().innerText();
  const clean = async (n) => { const x = await page.innerText('body'); ok('no stray words: ' + n, !/false|undefined|null|NaN|\[object/.test(x), x.slice(0, 300)); };
  const wide = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('#chat').scrollWidth <= document.querySelector('#chat').clientWidth);
  const t0 = Date.now();
  await page.goto(`http://localhost:${server.address().port}/`); await snap('1-first');
  await open('สต็อกร้านกาแฟ.xlsx');  // chosen while Python is still on its way
  console.log('     first file open after', Date.now() - t0, 'ms'); await snap('2-opened');
  ok('opened', /มี 8 แถว/.test(await last()) && /รอนับ/.test(await last()));
  ok('AI off', /ปิดอยู่/.test(await page.innerText('#ai')));
  let t = await ask('ของจากร้านลุงชัย มูลค่าเท่าไหร่'); await snap('3-scope');
  ok('5,205 of 4 of 8', /5,205/.test(t) && /นับเฉพาะ.*ร้านลุงชัย.*4 จาก 8/s.test(t), t);
  await page.locator('.turn').last().getByText('ดูแถวที่ใช้คิด').tap(); await page.waitForSelector('#table tr.used'); await snap('4-rows');
  ok('4 rows are marked', await page.locator('#table tr.used').count() === 4 && await page.locator('#table tr.used th').allInnerTexts().then((x) => x.join() === '6,7,8,9'));
  ok('key has no stray 0', !/0/.test(await page.innerText('.key')));
  await page.tap('#close');
  t = await ask('มูลค่าสต็อกรวมเท่าไหร่'); await snap('5-short');
  ok('16,525 and what lacks', /ยอดยังไม่ครบ/.test(t) && /16,525/.test(t) && /นมข้าวโอ๊ต.*รอนับ/s.test(t) && await page.locator('.turn').last().locator('.short').count() === 1, t);
  await page.getByText('ดูแถวที่ขาด').last().tap(); await page.waitForSelector('#table tr.lack'); await snap('6-lack');
  ok('row 5 is red', await page.locator('#table tr.lack th').innerText() === '5' && await page.locator('#table td.bad').innerText() === 'รอนับ');
  await page.keyboard.press('Escape'); ok('back closes the rows', !await page.locator('#rows').isVisible());
  t = await ask('เหลือนมกี่ถุง'); await snap('7-asks');
  ok('asks back', /“นม” หมายถึงตัวไหน/.test(t) && /124 ถุง/.test(t) && /7 จาก 8/.test(t), t);
  await page.getByRole('button', { name: 'นมสด' }).last().tap(); await done(); t = await last(); ok('the milk that was chosen', /40\s*ถุง/.test(t) && /1 จาก 8/.test(t), t);
  t = await ask('เหลือนมกี่ถุง'); await page.getByRole('button', { name: 'ทั้งสองอย่าง' }).last().tap(); await done(); t = await last(); await snap('8-both'); ok('both milks: one lacks', /ยอดยังไม่ครบ/.test(t) && /40/.test(t), t);
  t = await ask('แยกมูลค่าตามผู้ขาย'); await snap('9-groups'); await clean('groups'); ok('groups', !/ยังไม่ได้คูณ/.test(t) && /9,480/.test(t) && /ขาด 1 แถว/.test(t), t);
  t = await ask('<img src=x onerror=alert(1)>'); ok('markup stays text', await page.locator('#talk img').count() === 0);
  ok('nothing is wider than the phone', await wide());
  for (const f of ['เก่า.xls', 'สแกน.pdf', 'เสีย.xlsx', 'ลึก.json', 'รูป.jpg', 'ว่าง.csv']) { await open(f); ok('refused: ' + f, await page.locator('.short .tag').count() === 1 && !await page.locator('#form').isVisible()); if (f === 'เก่า.xls') await snap('10-refused'); }
  await open('สัญญาเช่า.docx'); t = await ask('ค่าเช่าเท่าไหร่'); await snap('11-document'); ok('document', /8,500/.test(t) && !/นับ/.test(t), t);
  const t1 = Date.now(); await open('ใหญ่.csv'); const t2 = Date.now(); t = await ask('มูลค่าสต็อกรวมเท่าไหร่'); console.log('     20,000 rows: open', t2 - t1, 'ms, answer', Date.now() - t2, 'ms');
  ok('20,000 rows', /19,980 จาก 20,000/.test(t) && /248,143,066/.test(t), t); await page.getByText('ดูแถวที่ขาด').last().tap(); await page.waitForSelector('#table tr.lack'); await snap('12-large');
  ok('its first missing row', await page.locator('#table tr.lack th').first().innerText() === '998'); await page.tap('#close');
  // a worker that dies under a question: the page must come back by itself
  await page.evaluate(() => { const w = Worker.prototype.postMessage; window.hit = 0; Worker.prototype.postMessage = function (m, x) { if (m.do === 'ask' && ++window.hit === 1) m = { ...m, pick: 5 }; if (m.do === 'ask' && window.hit === 3) return this.onerror(new Event('error')); return w.call(this, m, x); }; });
  t = await ask('มีกี่รายการ'); ok('an error is told', /ไม่สำเร็จ/.test(t), t); t = await ask('มีกี่รายการ'); ok('and the next question works', /20,000/.test(t), t);
  t = await ask('มีกี่รายการ'); ok('a dead worker is told', /ไม่สำเร็จ/.test(t), t); t = await ask('มีกี่รายการ'); ok('and a new one has the file again', /20,000/.test(t), t);
  await page.setViewportSize({ width: 320, height: 560 }); ok('fits 320 px', await wide()); await snap('13-narrow');
  ok('no request leaves the page', !outside.length, outside.join()); ok('no errors', errors.filter((e) => !/Traceback|^restart$/.test(e)).length === 0, errors.join('\n').slice(0, 1500));
  const mem = await page.evaluate(() => performance.memory?.usedJSHeapSize); console.log('     page heap', Math.round(mem / 1e6), 'MB');
  await browser.close(); server.close(); console.log(bad ? `${bad} BAD` : 'all ok'); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(String(e).slice(0, 400), errors, asked); page?.screenshot({ path: `${out}/failed.png` }).finally(() => process.exit(2)); });
