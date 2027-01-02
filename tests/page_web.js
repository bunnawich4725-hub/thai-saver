// The page for a host of our own (pack.py --net) with the real service: no letter and no AI is asked for. page_web.js ADDRESS FILES [PICTURES]
const { chromium } = require("playwright"), fs = require("fs"), path = require("path");
const [ADDRESS, FILES, OUT] = process.argv.slice(2), want = JSON.parse(fs.readFileSync(path.join(FILES, "want.json"), "utf8"));
let good = 0, bad = 0; const check = (name, ok, seen = "") => { ok ? good++ : bad++; console.log(`${ok ? "right" : "WRONG"} | ${name}${ok ? "" : " | " + String(seen).replace(/\s+/g, " ").slice(0, 400)}`); };
(async () => {
  const via = process.env.HTTPS_PROXY, b = await chromium.launch(via ? { proxy: { server: via, bypass: "127.0.0.1" } } : {});
  for (const [name, view] of [["phone", { width: 384, height: 800 }], ["computer", { width: 1280, height: 800 }]]) {
    const c = await b.newContext({ viewport: view, ignoreHTTPSErrors: !!via }), p = await c.newPage(), out = []; p.setDefaultTimeout(30000);
    p.on("pageerror", e => check(name + ": no error in the page", false, e.message)); p.on("request", r => { if (!r.url().startsWith(ADDRESS) && /^http/.test(r.url())) out.push([r.method(), r.url(), r.postData() || ""]); });
    const text = s => p.$eval(s, x => x.innerText), shot = async x => { if (OUT) { await p.waitForTimeout(400); await p.screenshot({ path: path.join(OUT, `web-${name}-${x}.png`) }); } };
    await p.goto(ADDRESS); await p.waitForFunction(() => document.getElementById("state").hidden, null, { timeout: 60000 });
    await p.waitForFunction(() => localStorage.getItem("thai-saver-settings")); check(name + ": the settings of the app's service", await p.evaluate(() => JSON.parse(localStorage.getItem("thai-saver-settings")).levels.member.read.times > 0)); await shot("home");
    const n0 = out.length; await p.setInputFiles("#file", path.join(FILES, "shop.csv")); await p.waitForSelector("#tips button"); await p.fill("#q", "รวมจำนวนของตรัง"); await p.click("#send"); await p.waitForSelector("#out .sum"); check(name + ": the figure, and nothing sent for it", (await text("#out")).includes("\n" + want.trang) && out.length === n0, out.slice(n0));
    await p.click("#who"); await p.waitForSelector(".pill.on"); const s = await text("#sheet"); check(name + ": members, connected, no promise of kept files", /เชื่อมต่อระบบแล้ว/.test(s) && !/จำ \d/.test(s), s); await shot("enter");
    if (name === "phone") { await p.fill("#sheet .field", "someone@example.com"); await p.check("#sheet input[type=checkbox]"); await p.click("#sheet .rows"); await p.waitForFunction(() => /เชิญ/.test(document.querySelector("#sheet .note").innerText)); check("who is not invited is told so", await p.isVisible("#sheet .note")); await shot("not-invited"); }
    check(name + ": no other address can be reached", await p.evaluate(() => fetch("https://pypi.org/", { mode: "no-cors" }).then(() => "reached", () => "refused")) === "refused"); await c.close();
  }
  await b.close(); console.log(`web ${good} right, ${bad} wrong`); process.exit(bad ? 1 : 0);
})().catch(e => { check("ran to the end", false, e.stack); process.exit(1); });
