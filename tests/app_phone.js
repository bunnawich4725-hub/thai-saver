// The Android app on a phone or an emulator, by touch. node app_phone.js OUT_FOLDER: needs adb, one device with the app (built with --debuggable) on it, and npm playwright-core.
// What it opens is made here. It writes one line for each check and a picture of each step.
const { _android } = require("playwright-core"), { execFileSync } = require("child_process"), fs = require("fs"), path = require("path");
const OUT = process.argv[2], APP = "app.thaisaver.phone", lines = []; let bad = 0, shot = 0;
const adb = (...a) => execFileSync("adb", a, { encoding: "utf8", maxBuffer: 1 << 28, timeout: 120000 }), sh = s => adb("shell", s), wait = ms => new Promise(f => setTimeout(f, ms));
const say = x => { console.log(x); lines.push(x); fs.writeFileSync(path.join(OUT, "result.txt"), lines.join("\n") + "\n"); };
const check = (name, ok, seen = "") => { if (!ok) bad++; say(`${ok ? "right" : "WRONG"} | ${name}${ok && !seen ? "" : " | " + String(seen).slice(0, 300)}`); return ok; };
const snap = name => { try { fs.writeFileSync(path.join(OUT, `${String(++shot).padStart(2, "0")}-${name}.png`), execFileSync("adb", ["exec-out", "screencap", "-p"], { maxBuffer: 1 << 28 })); } catch (e) { say("no picture: " + e.message); } };
const tree = () => { for (let i = 0; i < 4; i++) try { sh("uiautomator dump /sdcard/ui.xml"); return adb("exec-out", "cat", "/sdcard/ui.xml"); } catch (e) { } return ""; };
const spot = (xml, test) => { for (const m of xml.matchAll(/<node [^>]*>/g)) { const at = k => (m[0].match(new RegExp(` ${k}="([^"]*)"`)) || [])[1] || ""; if (test(at)) { const b = at("bounds").match(/\d+/g).map(Number); return [(b[0] + b[2]) >> 1, (b[1] + b[3]) >> 1]; } } };
async function tap(test, tries = 15) { for (let i = 0; i < tries; i++) { const p = spot(tree(), test); if (p) { sh(`input tap ${p[0]} ${p[1]}`); await wait(900); return true; } await wait(800); } return false; }
const named = x => at => at("text").includes(x) || at("content-desc").includes(x);

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const [device] = await _android.devices(); let page;
  const attach = async () => { const v = await device.webView({ pkg: APP }); page = await v.page(); page.on("pageerror", e => check("no error in the page", false, e.message)); return page; };
  // a point of the page, in points of the screen: touched as a finger would
  const touch = async sel => { const p = await page.evaluate(s => { const e = document.querySelector(s); e.scrollIntoView({ block: "nearest" }); const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, devicePixelRatio]; }, sel); const m = tree().match(/class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]/) || [0, 0, 0]; sh(`input tap ${Math.round(p[0] * p[2] + +m[1])} ${Math.round(p[1] * p[2] + +m[2])}`); await wait(900); };
  const ready = () => page.waitForFunction(() => document.getElementById("state").hidden, null, { timeout: 180000 });
  const ask = async q => { const k = await page.locator(".slip").count(), t = Date.now(); await page.fill("#q", q); await touch("#send"); await page.waitForFunction(k => { const s = document.querySelectorAll(".slip"); return s.length > k && !s[k].querySelector(".wait") && s[k].children.length > 1; }, k, { timeout: 120000 }); return [await page.locator(".slip").nth(k).innerText(), Date.now() - t]; };
  const pick = async (name, rows) => { const t0 = Date.now(); await touch(await page.locator("#drop").isVisible() ? "#drop" : "#clip"); await wait(4500); snap("picker"); fs.writeFileSync(path.join(OUT, `tree-${shot}.xml`), tree()); const exact = at => at("text") === name; let hit = await tap(exact, 3); for (let i = 0; i < 5 && !hit && /documentsui/.test(tree()); i++) { sh("input swipe 540 1900 540 1000 400"); await wait(900); hit = await tap(exact, 1); } if (!hit) { await tap(named("Show roots"), 2); await tap(named("Downloads"), 3); await tap(named(name), 5); } const t = Date.now(); await page.waitForFunction(r => document.getElementById("size").textContent.includes(r), rows, { timeout: 60000 }); return Date.now() - t; };

  const asked = sh(`dumpsys package ${APP}`); const rights = [...new Set((asked.match(/android\.permission\.[A-Z_]+/g) || []))]; check("the app asks for the internet and nothing else", rights.every(x => /INTERNET$/.test(x)), rights.join());
  sh("cmd connectivity airplane-mode enable"); await wait(1500);
  sh(`am start -W -n ${APP}/.Main`); let t = Date.now(); await wait(2500); snap("first");
  await attach(); say("WebView " + await page.evaluate(() => navigator.userAgent.match(/Chrome\/[\d.]+/)[0]) + ", " + await page.evaluate(() => innerWidth + "x" + innerHeight + " at " + devicePixelRatio));
  await ready(); check("opens with the phone offline", true, `${Math.round((Date.now() - t) / 100) / 10} s from the start`); snap("ready");
  check("the font is the one inside the app", await page.evaluate(async () => { await document.fonts.load('400 17px "Noto Sans Thai Looped"', "ยอด"); return [...document.fonts].some(f => f.status === "loaded"); }));

  await touch("#who"); await wait(1500); check("offline, the page for members says so, and takes no address", await page.evaluate(() => /ต่อระบบไม่ได้/.test(document.getElementById("sheet").innerText) && document.querySelector("#sheet .field").disabled && document.querySelector("#sheet .rows").disabled)); snap("member"); sh("input keyevent BACK"); await wait(900);
  const want = JSON.parse(fs.readFileSync(path.join(OUT, "..", "phone-files", "want.json"), "utf8"));
  let ms = await pick("sales-small.csv", "300 แถว"); check("a .csv picked by touch is opened", true, ms + " ms"); snap("opened");
  // the keyboard
  await touch("#q"); await wait(2500); snap("keyboard");
  const up = /mInputShown=true|mImeShowing=true|isInputViewShown=true/.test(sh("dumpsys input_method")), box = await page.evaluate(() => { const r = document.getElementById("form").getBoundingClientRect(); return [Math.round(r.bottom), Math.round(visualViewport.height), innerHeight, document.documentElement.clientHeight]; });
  check("the keyboard is up and the line to type in stands over it", up && box[0] <= box[1] + 1, `up ${up}, ${box}`);
  let [a] = await ask("ยอดขายรวมแยกตามสาขา"); check("a sum", a.includes(want.small), a); snap("answer");
  await touch(".slip .sum"); await wait(2500); snap("rows"); check("the rows it was made of", await page.locator(".near td.v").count() > 3);

  // Excel by the phone's own window for saving
  const open = () => page.evaluate(() => [...document.querySelectorAll(".slip")].at(-1).querySelector('[data-say="takeText"]').click());
  const opt = async x => { await page.evaluate(x => [...document.querySelectorAll("#sheet .opt")].find(b => b.textContent === x).id = "go_", x); await touch("#go_"); };
  await open(); await wait(600); snap("take"); await opt("บันทึก Excel"); await wait(3500); snap("save");
  const saved = await tap(at => /^save$/i.test(at("text")) || at("text") === "บันทึก", 8); await wait(2500); snap("saved");
  const list = sh("ls /sdcard/Download"); check("the Excel file is in the folder", saved && /\.xlsx/.test(list.replace(/sales-large\.xlsx/g, "")), list.replace(/\n/g, " ")); check("the page says so", /บันทึก Excel แล้ว/.test(await page.evaluate(() => document.body.innerText)));
  const file = list.split("\n").map(x => x.trim()).find(x => x.endsWith(".xlsx") && x !== "sales-large.xlsx"); if (file) adb("pull", "/sdcard/Download/" + file, path.join(OUT, "saved.xlsx"));
  await open(); await wait(600); await opt("บันทึกเป็นรูป"); await wait(3500); await tap(at => /^save$/i.test(at("text")), 8); await wait(2500);
  check("the picture is in the folder", /\.png/.test(sh("ls /sdcard/Download")));
  await open(); await wait(600); await opt("แชร์เป็นรูป เช่น ส่งทาง LINE"); await wait(4000); snap("share"); check("the window for sharing is there", /chooser|resolver|intentresolver/i.test(sh("dumpsys activity activities | grep -i resumed"))); sh("input keyevent BACK"); await wait(1500);
  await open(); await wait(600); await opt("คัดลอกยอด"); await wait(800); check("copied", /คัดลอกแล้ว/.test(await page.evaluate(() => document.body.innerText)));

  // the back key shuts a sheet first, then leaves without losing the answers; so does turning the phone
  await open(); await wait(600); sh("input keyevent BACK"); await wait(900); check("back shuts the sheet", !await page.evaluate(() => document.getElementById("sheet").open));
  sh("input keyevent BACK"); await wait(900); check("back goes to the first page", await page.locator("#drop").isVisible() && await page.locator("#last button").first().isVisible()); snap("home");
  await touch("#last button"); check("and from there to the answers again", await page.locator(".slip").isVisible()); await touch("#home"); check("the bar at the top goes to the first page", await page.locator("#drop").isVisible());
  sh("input keyevent BACK"); await wait(1500); sh(`am start -n ${APP}/.Main`); await wait(1500); check("the answers are still there after back and return", await page.locator(".slip").count() === 1);
  sh("settings put system accelerometer_rotation 0; settings put system user_rotation 1"); await wait(2500); snap("turned"); check("and after the phone is turned", await page.locator(".slip").count() === 1); sh("settings put system user_rotation 0"); await wait(1500);

  // 10,000 rows
  ms = await pick("sales-large.xlsx", "10,000 แถว"); check("10,000 rows of .xlsx", true, `${ms} ms to open`);
  const [b, ms2] = await ask("ยอดขายรวมแยกตามสาขา"); check("its sum", b.includes(want.large), `${ms2} ms, ${b}`); snap("large");
  const [d] = await ask("มีกี่รายการของตรัง"); check("a count after it", d.includes(want.count), d);
  const [e] = await ask("ยอดขายรวมและจำนวนรวม แยกตามสาขา"); check("two figures in one question", e.includes(want.large) && e.includes(want.pieces), e); check("the line on tokens", /ใช้ AI 0 โทเคน/.test(e)); snap("two-figures");
  say("memory of the page: " + (sh("dumpsys meminfo | grep -i 'sandboxed\\|thaisaver' | head -4").trim().replace(/\s*\n\s*/g, "; ")));
  // a PDF or Word is not made here; a file that another app opens with this one
  sh("am force-stop com.google.android.documentsui"); let id = (sh(`content query --uri content://media/external/file --projection _id:_display_name | grep sales-small.csv | head -1`).match(/_id=(\d+)/) || [])[1];
  if (id) { sh(`am start -a android.intent.action.VIEW -t text/csv -d content://media/external/file/${id} --grant-read-uri-permission ${APP}/.Main`); try { await page.waitForFunction(() => document.getElementById("size").textContent.includes("300 แถว"), null, { timeout: 30000 }); check("a file opened from another app", true); } catch (e) { check("a file opened from another app", false, await page.evaluate(() => document.body.innerText.slice(0, 200))); } snap("from-outside"); } else say("not tried: a file from another app, its number was not found");
  // dark
  const ground = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor), dark = x => x.match(/\d+/g).slice(0, 3).every(k => k < 60);
  sh("cmd uimode night yes"); await wait(2500); check("stays light in a dark phone, as the owner drew it", !dark(await ground())); snap("light-answer");
  await page.evaluate(() => { localStorage.setItem("thai-saver-look", '{"dark":true}'); phone.follow(true); }); await wait(1500); check("goes dark with the phone, and the answer stays", dark(await ground()) && await page.evaluate(() => document.getElementById("size").textContent.includes("300 แถว")), await ground()); snap("dark-answer");
  sh("am force-stop " + APP); sh(`am start -W -n ${APP}/.Main`); await wait(3000); await attach(); await ready(); check("dark when the phone is dark", dark(await ground())); snap("dark"); sh("cmd uimode night no");
  // the files used last are still there after the app was shut, and can be taken away
  const kept = await page.locator("#last").innerText(); check("the files used last are remembered", /sales-small/.test(kept) && /sales-large/.test(kept), kept);
  await page.evaluate(() => { [...document.querySelectorAll("#last button")].find(b => /sales-large/.test(b.textContent)).id = "old_"; }); await touch("#old_"); await page.waitForFunction(() => document.getElementById("size").textContent.includes("10,000"), null, { timeout: 60000 }); snap("remembered");
  check("a remembered file says that it is a copy", /เปิดจากสำเนาเมื่อ/.test(await page.locator("#about").innerText())); const [f] = await ask("ยอดขายรวม"); check("and gives the same sum", f.includes(want.large), f);
  await page.evaluate(() => { document.querySelector(".card").open = true; [...document.querySelectorAll("#others button")].at(-1).click(); }); await page.evaluate(() => { [...document.querySelectorAll("#sheet button")].find(b => b.textContent === "หยุดจำไฟล์และลบทั้งหมด").id = "off_"; }); await touch("#off_"); await wait(800); snap("forgotten");
  sh("am force-stop " + APP); sh(`am start -W -n ${APP}/.Main`); await wait(3000); await attach(); await ready(); await wait(800); check("taken away, they do not come back", !await page.locator("#last").isVisible());
  // a PDF, a Word file and the older kinds of table, by touch
  for (const [name, size, q, word] of [["handbook.pdf", "หน้า", "ลาป่วยต้องมีใบรับรองแพทย์เมื่อไร", "ใบรับรองแพทย์"], ["handbook.docx", "", "ลาป่วยต้องมีใบรับรองแพทย์เมื่อไร", "ใบรับรองแพทย์"]]) {
    ms = await pick(name, size); await page.waitForFunction(x => document.getElementById("name").textContent === x && document.querySelector("#tips button"), name, { timeout: 60000 }); await page.waitForFunction(() => !document.getElementById("size").classList.contains("wait")); const head = await page.locator("#tips button").first().innerText(); check(`${name}: opens, and offers its headings`, true, `${ms} ms, ${head}`); snap("document");
    const k = await page.locator(".slip").count(); await touch("#tips button"); await page.waitForFunction(k => { const s = document.querySelectorAll(".slip"); return s.length > k && s[k].children.length > 1 && !s[k].querySelector(".wait"); }, k, { timeout: 60000 }); check(`${name}: a heading by touch gives its part`, await page.locator(".slip").nth(k).locator(".bit").count() > 0, await page.locator(".slip").nth(k).innerText()); snap("heading");
    const [x, took] = await ask(q); check(`${name}: a question finds its words`, x.split("\n").slice(1).join("\n").includes(word), `${took} ms`); await page.evaluate(() => { [...document.querySelectorAll(".slip")].at(-1).querySelector(".bit").id = "bit_" + Date.now(); }); await touch(".slip:last-child .bit"); await page.waitForSelector(".slip:last-child .sheet .lit, .slip:last-child .sheet mark", { timeout: 30000 }); check(`${name}: the page it stands on`, true); snap("page");
  }
  for (const name of ["sales.xls", "sales.ods", "sales.tsv"]) if (sh("ls /sdcard/Download").includes(name)) { await pick(name, "300 แถว"); await page.waitForFunction(x => document.getElementById("name").textContent === x, name); const [x] = await ask("จำนวนรวม"); check(`${name}: the sum`, x.includes(want.fewer), x); } else check(`${name} was made`, false);
  // with the internet: the real service, as far as it goes without an AI and without a letter
  sh("cmd connectivity airplane-mode disable"); let net = false; for (let i = 0; i < 40 && !net; i++) { await wait(2000); net = /VALIDATED/.test(sh("dumpsys connectivity | grep -i 'NetworkAgentInfo' | head -5")); } say("network " + net);
  sh("am force-stop " + APP); sh(`am start -W -n ${APP}/.Main`); await wait(3000); await attach(); await ready(); await page.waitForFunction(() => localStorage.getItem("thai-saver-settings"), null, { timeout: 30000 }).catch(() => { }); check("the settings come from the service", await page.evaluate(() => /levels/.test(localStorage.getItem("thai-saver-settings") || "")));
  await touch("#who"); await page.waitForSelector(".pill.on", { timeout: 30000 }); check("the page for members: connected", /เชื่อมต่อระบบแล้ว/.test(await page.locator(".pill").innerText())); snap("connected");
  await touch("#sheet .field"); await wait(1500); sh("input text someone@example.com"); await wait(1500); snap("address"); const seen = await page.evaluate(() => { const r = document.querySelector("#sheet .rows").getBoundingClientRect(); return [Math.round(r.bottom), Math.round(visualViewport.height)]; }); check("the button stands over the keyboard", seen[0] <= seen[1] + 1, seen);
  await page.evaluate(() => { document.querySelector("#sheet input[type=checkbox]").id = "yes_"; }); await touch("#yes_"); await touch("#sheet .rows"); await page.waitForFunction(() => { const x = document.querySelector("#sheet .note"); return x && !x.hidden && x.innerText.length > 5; }, null, { timeout: 40000 }); check("an address that is not invited is told so", /เชิญ/.test(await page.locator("#sheet .note").innerText()), await page.locator("#sheet .note").innerText()); snap("not-invited");
  check("no other address can be reached", await page.evaluate(async () => { const r = []; for (const u of ["https://example.com/", "https://fuayroibmxgjgkpwofvb.supabase.co/auth/v1/health"]) r.push(await fetch(u, { mode: "no-cors" }).then(() => "reached", () => "refused")); return r.join(); }) === "refused,refused");
  sh("input keyevent HOME"); await wait(1500); sh("input swipe 540 1900 540 500 300"); await wait(2500); snap("launcher"); check("the name under the icon", /ไทยเซฟเวอร์/.test(tree()));
})().catch(e => { check("ran to the end", false, e.stack); snap("stopped"); }).finally(() => {
  try { const log = adb("logcat", "-d"); fs.writeFileSync(path.join(OUT, "log.txt"), log.split("\n").filter(x => /thaisaver|chromium|AndroidRuntime|FATAL/i.test(x)).slice(-300).join("\n")); check("no crash", !/FATAL EXCEPTION[\s\S]{0,300}thaisaver/.test(log)); } catch (e) { }
  say(`app ${lines.filter(x => x.startsWith("right")).length} right, ${bad} wrong`); process.exit(bad ? 1 : 0);
});
