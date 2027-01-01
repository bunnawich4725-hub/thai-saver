// Choosing an AI, seeing the text, sending it: against a stand-in for Claude, never the real one. node web/tests/ai.cjs DIST OUT
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [dist, out] = process.argv.slice(2).map((p) => path.resolve(p));
fs.mkdirSync(out, { recursive: true });
const KIND = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', wasm: 'application/wasm', woff2: 'font/woff2', txt: 'text/plain; charset=utf-8' };
const server = http.createServer((q, r) => { const p = path.join(dist, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!fs.existsSync(p)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': KIND[p.split('.').pop()] }).end(fs.readFileSync(p)); }).listen(0);
let bad = 0;
const ok = (name, yes, more = '') => { console.log(yes ? 'ok  ' : 'BAD ', name, yes ? '' : more); bad += !yes; };
const fake = () => {
  window.sent = []; window.next = { text: 'มูลค่ารวม 16,525 ยังขาดนมข้าวโอ๊ต' };
  const sample = (text, o) => new Promise((done, fail) => {
    window.sent.push({ text, model: o.model, tier: o.modelTier });
    const n = window.next;
    o.signal.addEventListener('abort', () => fail({ code: 'cancelled', message: '', text: 'ครึ่งทาง' }));
    if (n.hang) return setTimeout(() => o.onText({ text: 'ครึ่งทาง', delta: '' }), 50);
    setTimeout(() => n.code ? fail({ code: n.code, message: 'x' }) : (o.onText({ text: n.text, delta: n.text }), done({ text: n.text, truncated: false, modelApplied: n.other ? undefined : o.model })), 80);
  });
  window.claude = { use: async () => sample };
};
(async () => {
  const browser = await chromium.launch(), errors = [];
  const fresh = async (init) => { const ctx = await browser.newContext({ ...devices['Pixel 7'] }); await ctx.grantPermissions(['clipboard-read', 'clipboard-write']); if (init) await ctx.addInitScript(init); const page = await ctx.newPage(); page.setDefaultTimeout(15000); page.on('pageerror', (e) => errors.push(e.message)); await page.goto(`http://localhost:${server.address().port}/`); await page.tap('#sample'); await page.waitForSelector('.chips', { timeout: 25000 }); return page; };
  let page = await fresh(fake);
  const last = () => page.locator('.turn').last().innerText(), sent = () => page.evaluate(() => window.sent);
  const ask = async (q) => { await page.fill('#q', q); await page.tap('#send'); await page.waitForFunction(() => !document.querySelector('.wait') && !document.querySelector('#send').disabled); return last(); };
  const aiChip = () => page.getByRole('button', { name: 'ให้ AI ช่วยอธิบาย' }).last().tap();
  const next = (n) => page.evaluate((x) => { window.next = x; }, n);
  const settled = () => page.waitForFunction(() => !document.querySelector('#send').disabled);
  ok('off at first', /ปิดอยู่/.test(await page.innerText('#ai')));
  await ask('มูลค่าสต็อกรวมเท่าไหร่'); await aiChip();
  ok('AI off: asks which one', await page.locator('#choose').isVisible()); await page.screenshot({ path: `${out}/ai-1-choose.png` });
  await page.tap('#choosedone'); ok('still off: nothing goes on', !await page.locator('#sending').isVisible() && !(await sent()).length);
  await aiChip(); await page.getByText('Claude Sonnet 5.6').last().tap(); await page.tap('#choosedone'); await page.waitForSelector('#sending[open]');
  const text = await page.inputValue('#sendtext'); await page.screenshot({ path: `${out}/ai-2-see.png` });
  ok('the text has the figure and what lacks', /16,525/.test(text) && /นมข้าวโอ๊ต/.test(text) && /7 จาก 8/.test(text), text); ok('no rows unless asked', !/ตารางในไฟล์|น้ำตาลทราย/.test(text), text);
  ok('nothing sent before the button', !(await sent()).length); await page.tap('#sendstop'); ok('nor after "no"', !(await sent()).length);
  await aiChip(); await page.waitForSelector('#sending[open]'); await page.tap('#rowstoo'); await page.waitForFunction(() => /น้ำตาลทราย/.test(document.querySelector('#sendtext').value)); ok('rows go along when ticked', /9 \| ไซรัปวานิลลา/.test(await page.inputValue('#sendtext')));
  await page.tap('#rowstoo'); await page.waitForFunction(() => !/น้ำตาลทราย/.test(document.querySelector('#sendtext').value));
  await page.fill('#sendtext', text.replaceAll('นมข้าวโอ๊ต', 'ของ ก')); await page.tap('#sendgo'); await page.waitForTimeout(300); await settled();
  let s = await sent(); ok('sent once, as edited, to the chosen one', s.length === 1 && /ของ ก/.test(s[0].text) && !/นมข้าวโอ๊ต/.test(s[0].text) && s[0].model === 'claude-sonnet-5-6', JSON.stringify(s));
  let t = await last(); ok('answer says it still lacks', /Claude Sonnet 5.6/.test(t) && /ยอดนี้ยังไม่ครบ ขาด 1 แถว/.test(t) && !/ตัวเลขที่ไม่มี/.test(t), t); await page.screenshot({ path: `${out}/ai-3-answer.png` });
  const go = async (n) => { await next(n); await aiChip(); await page.waitForSelector('#sending[open]'); await page.tap('#sendgo'); };
  await go({ text: '1. รวม ๑๖,๕๒๕ บาท\n2. เฉลี่ย 2,360.71 <img src=x>' }); await page.waitForTimeout(300); await settled(); t = await last();
  ok('a number of its own is pointed at', /ไม่มีในข้อความที่ส่งไป: 2,360\.71 /.test(t), t); ok('its markup stays text', await page.locator('#talk img').count() === 0); await page.screenshot({ path: `${out}/ai-4-number.png` });
  await go({ text: 'ครบ', other: true }); await page.waitForTimeout(300); await settled(); t = await last(); ok('another model is told', /อาจมาจาก Claude รุ่นอื่น/.test(t), t);
  for (const [c, w] of [['not_granted', /อนุญาต/], ['rate_limited', /โควตา/], ['odd_code', /ไม่สำเร็จ/]]) { await go({ code: c }); await page.waitForTimeout(300); await settled(); t = await last(); ok('told: ' + c, w.test(t), t); }
  await go({ hang: 1 }); await page.getByRole('button', { name: 'หยุด' }).tap(); await settled(); t = await last(); ok('stop works', /หยุดแล้ว/.test(t) && /ครึ่งทาง/.test(t), t);
  t = await ask('มีกี่รายการ'); ok('the code still answers after', /8/.test(t), t);
  await page.tap('#ai'); await page.getByText('AI ตัวอื่น (คัดลอก').tap(); await page.tap('#choosedone'); const n = (await sent()).length; await aiChip(); await page.waitForSelector('#sending[open]'); await page.tap('#sendgo'); await page.waitForTimeout(200);
  ok('copied, not sent', /มีกี่รายการ/.test(await page.evaluate(() => navigator.clipboard.readText())) && (await sent()).length === n); await page.tap('#sendstop');
  ok('the choice is kept', await page.reload().then(() => page.innerText('#ainame', { timeout: 5000 }).catch(() => page.textContent('#ainame'))).then((x) => x === 'AI ตัวอื่น'));
  page = await fresh(null); await page.tap('#ai'); await page.waitForSelector('#nosample:visible'); ok('no Claude here: said, and can not be picked', await page.locator('#ais input:disabled').count() === 3);
  ok('no errors', !errors.length, errors.join());
  await browser.close(); server.close(); console.log(bad ? `${bad} BAD` : 'all ok'); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(String(e).slice(0, 600)); process.exit(2); });
