// Runs Thai saver 2.0 in Python, away from the page, so that a slow or a broken file never freezes the screen.
// Messages in:  {id, do: 'open', name, bytes} | {id, do: 'ask', question, pick} | {id, do: 'rows', sheet, row, start, size} | {id, do: 'brief', result, table} | {id, do: 'unseen', sent, answer}
// Messages out: {load: bytes, of: bytes} | {ready: true} | {id, ok: answer} | {id, fail: text}
const SIZES = /*SIZES*/{};
const here = (p) => new URL(p, self.location.href).href;
const wanted = Object.keys(SIZES);
const total = wanted.reduce((a, n) => a + SIZES[n], 0);
const got = {};
let core, path = '';

function tell(name, n) {
  got[name] = Math.min(n, SIZES[name]);
  postMessage({ load: Object.values(got).reduce((a, b) => a + b, 0), of: total });
}

async function fetched(name) {
  const r = await fetch(here(name));
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  const parts = [], reader = r.body.getReader();
  let n = 0, last = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    n += value.length;
    if (n - last > 200000) { tell(name, n); last = n; }
  }
  tell(name, SIZES[name]);
  return new Blob(parts);
}

const CRC = new Uint32Array(256).map((_, i) => { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
function crc32(b) { let c = -1; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; }

// Python wants its own library as a zip, and the page may not ship one: it is put together here, with nothing compressed.
function zipped(files) {
  const out = [], index = [], enc = new TextEncoder();
  let at = 0, size = 0;
  const push = (v) => { out.push(v); at += v.length; };
  for (const [name, text] of files) {
    const n = enc.encode(name), b = enc.encode(text), crc = crc32(b), start = at;
    const head = new DataView(new ArrayBuffer(30));
    head.setUint32(0, 0x04034b50, true); head.setUint16(4, 20, true); head.setUint16(6, 0x800, true); head.setUint16(12, 0x5a21, true);
    head.setUint32(14, crc, true); head.setUint32(18, b.length, true); head.setUint32(22, b.length, true); head.setUint16(26, n.length, true);
    push(new Uint8Array(head.buffer)); push(n); push(b);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x800, true); c.setUint16(14, 0x5a21, true);
    c.setUint32(16, crc, true); c.setUint32(20, b.length, true); c.setUint32(24, b.length, true); c.setUint16(28, n.length, true); c.setUint32(42, start, true);
    index.push(new Uint8Array(c.buffer), n); size += 46 + n.length;
  }
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true); end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Blob([...out, ...index, new Uint8Array(end.buffer)], { type: 'application/zip' });
}

async function start() {
  wanted.forEach((n) => tell(n, 0));
  const blobs = Object.fromEntries(await Promise.all(wanted.map(async (n) => [n, await fetched(n)])));
  importScripts(here('python/pyodide.js'));  // from the browser's store: it was fetched a moment ago
  const stdLibURL = URL.createObjectURL(zipped(JSON.parse(await blobs['python/stdlib.json'].text())));
  const py = await loadPyodide({ indexURL: here('python/'), stdLibURL, env: { HOME: '/home/pyodide', THAI_SAVER_CACHE: '0' } });
  URL.revokeObjectURL(stdLibURL);
  py.FS.mkdirTree('/saver'); py.FS.mkdirTree('/file');
  for (const [n, text] of JSON.parse(await blobs['saver.json'].text())) py.FS.writeFile('/saver/' + n, text);
  core = py.runPython(`
import json, os, shutil, sys
sys.path.insert(0, "/saver")
import saver_core

def _put(name, data):
    shutil.rmtree("/file", ignore_errors=True)
    os.makedirs("/file")
    name = os.path.basename(name.replace("\\\\", "/")).lstrip(".") or "file"
    stem, end = os.path.splitext(name)
    while len((stem + end).encode()) > 240:
        stem = stem[:-1]
    path = "/file/" + stem + end
    with open(path, "wb") as f:
        f.write(data.to_bytes() if hasattr(data, "to_bytes") else bytes(data))
    return path

def _do(what, path, given):
    given = json.loads(given)
    os.environ["ASK_TODAY"] = given.pop("today")
    r = saver_core.look(path) if what == "open" else saver_core.ask(path, **given) if what == "ask" else saver_core.brief(path, **given) if what == "brief" else saver_core.unseen(**given) if what == "unseen" else saver_core.rows(path, **given)
    return json.dumps(r, ensure_ascii=False)

(_put, _do)
`).toJs();
  postMessage({ ready: true });
}

const begun = start().catch((e) => { postMessage({ dead: String(e && e.message || e) }); throw e; });
begun.catch(() => {});

function today() { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; }

let line = Promise.resolve();
onmessage = ({ data: m }) => { line = line.then(() => work(m)); };
async function work({ id, do: what, name, bytes, ...given }) {
  try {
    await begun;
    if (what === 'open') path = core[0](name, new Uint8Array(bytes));
    postMessage({ id, ok: JSON.parse(core[1](what, path, JSON.stringify({ ...given, today: today() }))) });
  } catch (e) {
    const text = String(e && e.message || e);
    // a Python error leaves Python well; anything else (out of memory, too deep) has broken it
    postMessage({ id, fail: text.slice(-600), broken: !(e && e.constructor && e.constructor.name === 'PythonError') || /MemoryError|RecursionError/.test(text) });
  }
}
