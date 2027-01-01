// The core in Pyodide, with the library and code that the page ships. node web/tests/same.cjs DIST PYODIDE CASES.json OUT.json [FOLDER]
// CASES: [{file, question, pick, today} or {text, question, today}]; OUT: the answers in the same order.
const fs = require('fs'), path = require('path'), { loadPyodide } = require(path.resolve(process.argv[3]));
const [dist, , cases, out, folder] = process.argv.slice(2);
(async () => {
  const py = await loadPyodide();
  const std = JSON.parse(fs.readFileSync(dist + '/python/stdlib.json'));
  // only what the page ships may be imported
  py.runPython('import sys'); py.globals.set('shipped', py.toPy(std.map(([n]) => n)));
  for (const [n, t] of JSON.parse(fs.readFileSync(dist + '/saver.json'))) { py.FS.mkdirTree('/saver'); py.FS.writeFile('/saver/' + n, t); }
  py.FS.mkdirTree('/f');
  if (folder) for (const f of fs.readdirSync(folder)) py.FS.writeFile('/f/' + f, fs.readFileSync(path.join(folder, f)));
  py.globals.set('cases', fs.readFileSync(cases, 'utf8'));
  const r = py.runPython(`
import sys, json, os
sys.path.insert(0, "/saver")
import saver_core
out = []
for c in json.loads(cases):
    os.environ["ASK_TODAY"] = c["today"]
    if "text" in c:
        p = "/f/shop.csv"
        open(p, "w", encoding="utf-8", newline="").write(c["text"])
    else: p = "/f/" + c["file"]
    try: out.append(saver_core.look(p) if c["question"] is None else saver_core.ask(p, c["question"], c.get("pick")))
    except Exception as e: out.append({"crash": repr(e)})
used = sorted({m.__file__ for m in sys.modules.values() if getattr(m, "__file__", None) and "python313.zip" in m.__file__})
json.dumps([[u.split(".zip/")[1] for u in used if u.split(".zip/")[1] not in shipped], out], ensure_ascii=False)`);
  const [lost, answers] = JSON.parse(r);
  console.log('library files used but not shipped:', lost.join(' ') || 'none');
  fs.writeFileSync(out, JSON.stringify(answers));
})().catch((e) => { console.error(String(e).slice(-800)); process.exit(1); });
