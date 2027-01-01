// The page: a chat on top of the shared core. Everything from a file is put on the screen as text, never as markup.
{
const $ = (id) => document.getElementById(id);
const el = (tag, css, ...inside) => {
  const e = document.createElement(tag);
  if (css) e.className = css;
  e.append(...inside.flat().filter((x) => x !== null && x !== undefined && x !== false && x !== '' && x !== 0));
  return e;
};
const button = (css, text, go) => { const b = el('button', css, text); b.type = 'button'; b.onclick = go; return b; };
const num = (n) => n.toLocaleString('en-US');
const MOST_MB = 20;
const SAMPLE = `สินค้า,ผู้ขาย,หน่วย,คงเหลือ,ต้นทุน
เมล็ดกาแฟคั่วกลาง,ไร่ดอยหมอก,ถุง,18,320
เมล็ดกาแฟคั่วเข้ม,ไร่ดอยหมอก,ถุง,12,310
นมสด,ฟาร์มทุ่งดาว,ถุง,40,46
นมข้าวโอ๊ต,ฟาร์มทุ่งดาว,ถุง,รอนับ,89
ผงโกโก้,ร้านลุงชัย,ถุง,9,185
ผงชาไทย,ร้านลุงชัย,ถุง,14,120
น้ำตาลทราย,ร้านลุงชัย,ถุง,25,24
ไซรัปวานิลลา,ร้านลุงชัย,ถุง,6,210
`;
let file = null;     // {name, bytes}: kept so that it can be opened again after the worker had to be started anew
let about = null;    // what the core said about it
let ready = false, busy = false, turn = 0, loaded = '';

// ---- the worker

let worker, calls = new Map(), next = 1;
function begin() {
  ready = false;
  worker = new Worker('worker.js');
  worker.onmessage = ({ data: m }) => {
    if (m.of) return progress(m);
    if (m.ready) { ready = true; $('loading').hidden = true; return; }
    if (m.dead) return dead(m.dead);
    const c = calls.get(m.id);
    calls.delete(m.id);
    if (!c) return;
    if (m.broken) again();
    m.ok ? c.done(m.ok) : c.fail(new Error(m.fail));
  };
  worker.onerror = (e) => { e.preventDefault?.(); if (ready || calls.size) { again(); } else dead(e.message || 'worker'); };
}
function again() {  // Python is broken or takes too long: a new one, and the questions that waited are told so
  worker.terminate();
  const waiting = [...calls.values()];
  calls.clear();
  begin();
  loaded = '';
  waiting.forEach((c) => c.fail(new Error('restart')));
}
function call(what, given, move = []) {
  return new Promise((done, fail) => { const id = next++; calls.set(id, { done, fail }); worker.postMessage({ id, do: what, ...given }, move); });
}
async function opened() {  // the file is in the worker that runs now
  if (loaded === file) return;
  const copy = file.bytes.slice(0), mine = file;
  const r = await call('open', { name: file.name, bytes: copy }, [copy]);
  loaded = mine;
  return r;
}
function progress({ load, of }) {
  const mb = (n) => (n / 1e6).toFixed(load === of ? 0 : 1);
  $('loadbar').style.width = `${Math.round(100 * load / of)}%`;
  $('loadtext').textContent = load < of ? `โหลดแล้ว ${mb(load)} จาก ${(of / 1e6).toFixed(0)} MB เลือกไฟล์รอไว้ได้` : 'โหลดครบแล้ว กำลังเปิดเครื่องคิดเลข เลือกไฟล์รอไว้ได้';
}
function dead(why) {
  $('loading').hidden = false;
  $('loading').classList.add('short');
  $('loading').replaceChildren(el('span', 'tag', 'เตรียมตัวอ่านไฟล์ไม่สำเร็จ'), el('p', '', 'เน็ตอาจหลุด หรือเครื่องมีหน่วยความจำไม่พอ ลองปิดแอปอื่นแล้วกดโหลดใหม่'), el('p', 'fine', `สาเหตุจากเครื่อง: ${why.trim().slice(-160)}`), button('dark', 'โหลดใหม่', () => location.reload()));
  $('talk').querySelectorAll('.wait').forEach((w) => w.remove());
}

// ---- a file

function shortName(n) {
  const c = typeof Intl.Segmenter === 'function' ? [...new Intl.Segmenter('th').segment(n)].map((x) => x.segment) : [...n];
  return c.length > 30 ? c.slice(0, 15).join('') + '…' + c.slice(-13).join('') : n;
}
async function take(name, blob) {
  if (blob.size > MOST_MB * 1e6) return refuse({ title: 'ไฟล์ใหญ่เกินไป', text: `${name} มีขนาด ${(blob.size / 1e6).toFixed(0)} MB หน้าทดลองนี้รับได้ไม่เกิน ${MOST_MB} MB`, help: 'แยกเป็นไฟล์เล็กลง แล้วเลือกใหม่' });
  const mine = ++turn;
  let bytes;
  try { bytes = await blob.arrayBuffer(); } catch { return refuse({ title: 'เปิดไฟล์นี้ไม่ได้', text: `มือถือไม่ยอมให้อ่าน ${name}`, help: 'ถ้าไฟล์อยู่ใน Google Drive ให้ดาวน์โหลดลงเครื่องก่อน' }); }
  if (calls.size) again();  // still at work on an older file
  file = { name, bytes };
  loaded = ''; about = null;
  $('first').hidden = $('where').hidden = true;
  $('talk').replaceChildren();
  $('form').hidden = true;
  $('file').textContent = shortName(name);
  $('change').hidden = false;
  const wait = waiting('กำลังอ่านไฟล์');
  $('talk').append(wait);
  let r;
  try { r = await opened(); } catch (e) { r = { ok: false, title: 'เปิดไฟล์นี้ไม่ได้', text: `${name} ใหญ่หรือซับซ้อนเกินกว่าที่เครื่องนี้อ่านไหว`, help: 'ลองแยกเป็นไฟล์เล็กลง' }; }
  if (mine !== turn) return;
  wait.remove();
  if (!r.ok) return refuse(r);
  about = r;
  const size = r.kind === 'table' ? `อ่านแล้ว มี ${num(r.rows)} ${r.row_word}` : r.kind === 'raw' ? 'อ่านแล้ว แต่ไม่แน่ใจว่าตารางเริ่มตรงไหน' : `อ่านแล้ว เป็นเอกสาร${r.pages ? ` ${num(r.pages)} หน้า` : ''}`;
  const card = el('section', 'card', el('h2', '', size), el('p', '', name));
  if (r.kind === 'table') for (const t of r.tables.slice(0, 6)) card.append(el('p', '', r.tables.length > 1 ? `${t.name} (${num(t.rows)}): ` : 'ช่อง: ', t.columns.slice(0, 14).join(' · ') + (t.columns.length > 14 ? ' …' : '')));
  if (r.kind === 'document') card.append(el('p', '', 'ไฟล์แบบนี้จะได้ข้อความส่วนที่ใกล้คำถาม ยังสรุปให้ไม่ได้ เพราะ AI ปิดอยู่'));
  if (r.odd_count) card.append(el('div', 'note', el('h2', '', `พบ ${num(r.odd_count)} ช่องที่ไม่ใช่ตัวเลข`), ...r.odd.slice(0, 3).map((o) => el('div', '', `${o.name} ช่อง${o.column}${o.text ? `เขียนว่า “${o.text}”` : 'ว่างอยู่'}`)), r.odd_count > 3 && el('div', '', `และอีก ${num(r.odd_count - 3)} ช่อง`)));
  for (const n of r.notes) card.append(el('p', n.kind === 'info' ? 'fine' : 'note', n.text));
  $('talk').append(el('div', 'turn', card), chips('ลองถามแบบนี้', r.suggest));
  $('form').hidden = false;
  $('q').placeholder = 'ถามเรื่องในไฟล์';
}
function refuse(r) {
  turn++;
  file = null;
  $('first').hidden = $('where').hidden = true;
  $('form').hidden = true;
  $('change').hidden = true;
  $('file').textContent = 'ยังไม่มีไฟล์';
  const choose = el('label', 'dark', 'เลือกไฟล์อื่น', el('input'));
  Object.assign(choose.lastChild, { type: 'file', onchange: picked });
  $('talk').replaceChildren(el('div', 'turn', el('section', 'card short', el('span', 'tag', r.title), el('p', '', r.text), r.help && el('p', '', r.help), choose), el('section', 'card', el('h2', '', 'ไฟล์ที่อ่านได้'), el('p', '', '.xlsx .xlsm .xlsb .csv .tsv .docx .pdf .txt .md .json'))));
}
function picked({ target }) {
  const f = target.files[0];
  if (f) take(f.name, f);
  target.value = '';  // the same file again, after it was mended, must count as a new one
}
$('pick').onchange = $('again').onchange = picked;
$('sample').onclick = () => take('สต็อกร้านกาแฟ (ตัวอย่าง).csv', new Blob([SAMPLE]));

// ---- a question

const waiting = (text) => {
  const t = el('span', '', text), w = el('section', 'card wait', el('i'), t);
  const later = [setTimeout(() => { t.textContent = `${text} ไฟล์นี้ใช้เวลานานหน่อย`; }, 8000), setTimeout(() => w.append(button('line', 'หยุด', () => again())), 20000)];
  const gone = w.remove.bind(w);
  w.remove = () => { later.forEach(clearTimeout); gone(); };
  return w;
};
function chips(title, questions) {
  return questions.length ? el('div', 'chips', el('p', '', title), questions.map((q) => button('', q, () => ask(q)))) : '';
}
function show(e) { const c = $('chat'); c.scrollTop += e.getBoundingClientRect().top - c.getBoundingClientRect().top - 10; }

async function ask(question, pick = null, said = question) {
  question = question.trim();
  if (!question || !file || busy) return;
  busy = $('send').disabled = true;
  $('talk').querySelectorAll('.chips').forEach((c) => c.remove());
  const mine = turn, box = el('div', 'turn', el('div', 'me', said)), wait = waiting('กำลังคิด');
  box.append(wait);
  $('talk').append(box);
  show(box);
  let r;
  try {
    await opened();
    r = await call('ask', { question, pick });
  } catch (e) {
    console.error(e.message);
    r = null;
  }
  busy = $('send').disabled = false;
  wait.remove();
  if (mine !== turn) return;
  if (r) answer(box, r, question);
  else box.append(el('section', 'card short', el('span', 'tag', 'คิดคำถามนี้ไม่สำเร็จ'), el('p', '', 'เปิดเครื่องคิดใหม่ให้แล้ว ไฟล์ยังอยู่ ลองถามอีกแบบได้เลย')));
  show(box);
}
$('form').onsubmit = (e) => { e.preventDefault(); const q = $('q').value; if (busy || !q.trim()) return; $('q').value = ''; $('q').blur(); ask(q); };

// ---- an answer

const says = (m) => m.why ? `เพราะ${m.why}` : m.text ? `เพราะช่อง${m.column}เขียนว่า “${m.text}”` : `เพราะช่อง${m.column}ว่างอยู่`;
function lacking(list, word) {
  return [...list.slice(0, 3).map((m, i) => el('div', 'lack', i ? '' : el('b', '', `${word}: `), `${m.name} ${says(m)}`)), ...(list.length > 3 ? [el('div', 'lack', `และอีก ${num(list.length - 3)} แถว`)] : [])];
}
function table(t) {
  const row = (cells, tag, css) => el('tr', css, cells.map((c, i) => el(tag, t.numeric[i] ? 'n' : '', String(c))));
  const body = t.rows.slice(0, 12), rest = t.rows.slice(12);
  const b = el('tbody', '', body.map((c) => row(c, 'td')), !rest.length && t.sum && row(t.sum, 'td', 'sum'));
  const box = el('div', '', el('p', '', t.title + (t.formula ? ` (${t.formula})` : '')), el('div', 'mini', el('table', '', el('thead', '', row(t.head, 'th')), b)));
  if (t.said) box.append(el('div', 'lack', t.said));
  if (rest.length) { const more = button('line', `ดูอีก ${num(rest.length)} แถว`, () => { b.append(...rest.map((c) => row(c, 'td')), ...(t.sum ? [row(t.sum, 'td', 'sum')] : [])); more.remove(); }); box.append(more); }
  if (t.more) box.append(el('p', 'fine', `ยังมีอีก ${num(t.more)} แถวที่ไม่ได้แสดงตรงนี้`));
  return box;
}
function figure(f) {
  const long = f.value.length > 12 || /[ก-๛]/.test(f.value);
  const box = el('div', 'fig', el('p', '', f.title), f.value && el('div', long ? 'big word' : 'big', f.value, f.small && f.kind !== 'each' && el('small', '', ` ${f.small}`)), !f.value && f.small && el('p', '', f.small), (f.formula || f.how) && el('p', '', f.formula || f.how));
  if (f.rows) box.append(el('ul', 'list', f.rows.slice(0, 10).map(([a, b]) => el('li', '', el('span', '', a), el('span', '', b)))));
  const left = f.rows ? Math.max(0, f.rows.length - 10) + (f.more || 0) : 0;
  if (left) box.append(el('p', 'fine', `และอีก ${num(left)}`));
  return box;
}
function scopeOf(r) {
  const s = r.scope, w = r.row_word;
  if (!s) return '';
  if (s.of === null) return el('div', 'scope', el('b', '', 'นับจาก '), s.label);
  return s.all ? el('div', 'scope', el('b', '', 'นับทั้งไฟล์ '), `${num(s.counted)} จาก ${num(s.of)} ${w}`) : el('div', 'scope', el('b', '', 'นับเฉพาะ '), `${s.label} `, `${num(s.counted === s.asked ? s.asked : s.counted)} จาก ${num(s.counted === s.asked ? s.of : s.asked)} ${w}${s.counted === s.asked ? '' : 'ที่ถามถึง'}`);
}
function answer(box, r, question) {
  if (r.kind === 'clarify') {
    const card = el('section', 'card', el('h2', '', r.title), el('p', '', r.text));
    for (const o of r.options) if (!(r.whole && o.pick && o.pick.all)) card.append(button('line', o.label, () => o.ask ? ask(o.ask) : ask(question, o.pick, o.label)));
    if (r.names) card.append(el('p', 'fine', `ชื่อในไฟล์ เช่น ${r.names.join(', ')}`));
    box.append(card);
    if (r.whole) {
      const f = r.whole.figures[0], s = r.whole.scope;
      box.append(el('section', 'card', el('p', '', 'ถ้าหมายถึง ', el('b', '', 'ทั้งไฟล์ '), `${f.title} ${f.value} ${f.small} `, `นับได้ ${num(s.counted)} จาก ${num(s.of)} ${r.row_word}`), button('line', 'ใช้ทั้งไฟล์', () => ask(question, r.whole.pick, 'ทั้งไฟล์'))));
    }
    return;
  }
  if (r.kind === 'stop' || r.kind === 'none') {
    box.append(el('section', 'card', el('h2', '', r.title), r.text && el('p', '', r.text), r.notes.map((n) => el('p', 'fine', n.text))));
    const asks = r.options.filter((o) => o.ask).map((o) => o.ask);
    box.append(chips('ลองถามแบบนี้', asks.length ? asks : about.suggest));
    return;
  }
  const lack = r.missing.length || r.unsure.length, card = el('section', lack ? 'card short' : 'card');
  if (lack) card.append(el('span', 'tag', r.missing.length ? 'ยอดยังไม่ครบ' : 'อาจยังไม่ครบ'));
  card.append(...r.figures.map(figure), ...r.tables.map(table));
  if (r.kind === 'passage') {
    card.append(el('h2', '', r.title));
    for (const p of r.passages) { const m = /^\[(.+?)\]\s*(.*)$/s.exec(p); card.append(m ? el('div', 'passage', el('b', '', m[1].replace(/^part (\d+)/, 'ส่วนที่ $1')), m[2]) : el('div', '', p)); }
  }
  if (lack) {
    const all = [...r.used, ...r.missing].filter((x) => x.row !== null).sort((a, b) => a.sheet === b.sheet ? a.row - b.row : a.sheet < b.sheet ? -1 : 1);
    if (r.missing.length && all.length <= 30) { const gaps = new Set(r.missing.map(key)); card.append(el('div', 'segs', all.map((x) => el('i', gaps.has(key(x)) ? 'gap' : '')))); }
    card.append(...lacking(r.missing, 'ขาด'), ...lacking(r.unsure, 'ไม่แน่ใจว่าเข้าเงื่อนไขหรือเปล่า'));
  }
  card.append(scopeOf(r));
  for (const n of r.notes) if (n.kind !== 'info') card.append(el('div', 'note', n.text));
  if (r.used.length || r.missing.length) card.append(button('dark', lack ? 'ดูแถวที่ขาด' : 'ดูแถวที่ใช้คิด', () => rows(r)));
  for (const n of r.notes) if (n.kind === 'info') card.append(el('p', 'fine', n.text));
  if (!lack && r.kind !== 'passage' && !r.notes.some((n) => n.kind !== 'info')) card.append(el('p', 'fine', 'ไม่พบปัญหาในแถวที่นับ ตัวเลขสำคัญควรเทียบกับไฟล์อีกครั้ง'));
  box.append(card);
  const asks = r.options.filter((o) => o.ask).map((o) => o.ask);
  box.append(chips('ถามต่อ', [...new Set([...asks, ...about.suggest])].filter((q) => q !== question).slice(0, 3)));
}

// ---- the rows, in full screen

const key = (x) => `${x.sheet}|${x.row}`;
let view = null;
async function rows(r) {
  const f = r.figures[0], lack = [...r.missing, ...r.unsure].filter((x) => x.row !== null);
  view = { used: new Set(r.used.map(key)), lack: new Map(), list: [...r.used, ...lack].sort((a, b) => a.sheet === b.sheet ? a.row - b.row : 0), word: r.row_word };
  for (const m of lack) view.lack.set(key(m), [...(view.lack.get(key(m)) || []), m]);
  $('rowstitle').textContent = f ? `${f.title} ${f.value}` : r.title;
  const several = r.scope && r.used.length !== new Set(r.used.map(key)).size;
  $('rowscount').textContent = `ใช้ ${num(view.used.size)} ${r.row_word}` + (view.lack.size ? ` ขาด ${num(view.lack.size)} ${r.row_word}` : '') + (several ? ' (บางแถวใช้มากกว่าหนึ่งครั้ง)' : '');
  $('why').replaceChildren(...lack.slice(0, 8).map((m) => el('section', 'card', el('span', 'tag', `${m.sheet && about.tables?.length > 1 ? m.sheet + ' ' : ''}${r.row_word} ${m.row}`), el('p', '', m.why ? `${m.name}: ${m.why}` : `${m.name} ช่อง${m.column}${m.text ? `เขียนว่า “${m.text}”` : 'ว่างอยู่'} แก้ในไฟล์แล้วเลือกไฟล์ใหม่ ยอดจะครบ`))), lack.length > 8 ? el('p', '', `และอีก ${num(lack.length - 8)} แถว`) : '');
  $('table').replaceChildren(el('p', 'card', 'กำลังเปิดตาราง'));
  $('sheets').replaceChildren();
  $('pages').replaceChildren();
  $('rows').showModal();
  await part(lack[0] || view.list[0] || {});
}
async function part(given) {
  const mine = view;
  let t;
  try { await opened(); t = await call('rows', { sheet: given.sheet || '', row: given.row ?? null, start: given.start || 0, size: 200 }); } catch { t = null; }
  if (mine !== view) return;
  if (!t || !t.head.length) return $('table').replaceChildren(el('p', 'card', t ? 'ตารางนี้อยู่ในเอกสาร ยังเปิดแบบเต็มจอไม่ได้' : 'เปิดตารางไม่สำเร็จ ปิดแล้วลองใหม่'));
  const head = el('tr', '', el('th', '', view.word === 'แถว' ? 'แถว' : 'ที่'), t.several && el('th', '', 'แผ่น'), t.head.map((h, i) => el('th', t.numeric[i] ? 'n' : '', h)));
  const body = t.rows.map((x) => {
    const bad = view.lack.get(key(x)), used = view.used.has(key(x));
    const tr = el('tr', bad ? 'lack' : used ? 'used' : x.total ? 'total' : '', el('th', '', String(x.row)), t.several && el('td', '', x.sheet), t.head.map((h, i) => el('td', (t.numeric[i] ? 'n' : '') + (bad && bad.some((m) => m.column === h) ? ' bad' : ''), (x.cells[i] ?? '') || (bad && bad.some((m) => m.column === h) ? '(ว่าง)' : ''))));
    return tr;
  });
  $('table').replaceChildren(el('table', '', el('thead', '', head), el('tbody', '', body)));
  if (t.tables.length > 1) $('sheets').replaceChildren(...t.tables.map((s) => { const b = button('', s.name || 'ตาราง', () => part(view.list.find((x) => x.sheet === s.sheet) || { sheet: s.sheet })); b.setAttribute('aria-pressed', s.name === t.name); return b; }));
  const last = t.start + t.rows.length, shown = new Set(t.rows.map(key)), top = t.rows.at(-1);
  const colour = (c, text) => { const i = el('i'); i.style.background = c; return el('span', '', i, text); };
  const line = [el('p', 'key', colour('#ffd338', 'ใช้คิด'), view.lack.size && colour('#c2300c', 'ขาด'), colour('#fff3c4', 'ไม่ได้ใช้'))];
  if (t.count > t.rows.length) {
    const go = (start) => () => { part({ sheet: top.sheet, start }); $('rows').scrollTop = 0; };
    const back = button('', 'ก่อนหน้า', go(Math.max(0, t.start - 200))), on = button('', 'ถัดไป', go(last));
    back.disabled = !t.start; on.disabled = last >= t.count;
    const after = view.list.find((x) => !shown.has(key(x)) && x.sheet === top.sheet && x.row > top.row);
    line.push(el('p', '', `ลำดับที่ ${num(t.start + 1)} ถึง ${num(last)} จาก ${num(t.count)}`), back, on, after && button('', 'ไปแถวที่ใช้ถัดไป', () => { part(after); $('rows').scrollTop = 0; }));
  }
  $('pages').replaceChildren(...line.filter(Boolean));
  const first = $('table').querySelector(view.lack.size ? 'tr.lack' : 'tr.used');
  if (first && body.length > 12) first.scrollIntoView({ block: 'center' });
}
$('close').onclick = () => $('rows').close();
$('rows').onclose = () => { view = null; };

// a half-written question outlives a new version of the page
window.claude?.hot?.snapshot?.(() => ({ q: $('q').value }));
window.claude?.hot?.ready?.((d) => { if (d?.q) $('q').value = d.q; });
begin();
}
