"""รันการทดลอง: python run.py SKILL_FOLDER WORK_FOLDER [รอบ]  ต้องมีคำสั่ง claude ที่ลงชื่อเข้าใช้แล้ว เขียนผลลง results.csv และ code/"""
import csv, json, os, shutil, subprocess, sys, time
from check import check

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL, WORK, ROUNDS = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 3
MODEL, EFFORT = "claude-opus-5-6", "medium"
TASKS = {  # ชื่องาน: (คำสั่ง, ไฟล์ที่ให้, ไฟล์ที่ต้องได้)
    "new": ("เขียนไฟล์ bill.py มีฟังก์ชัน vat(price) คืนราคารวม VAT 7% ปัด 2 ตำแหน่ง และ split_bill(total, n) หารบิลเป็น list n คน ละเอียดถึงสตางค์ ผลรวมต้องเท่ายอดพอดี แต่ละคนต่างกันไม่เกิน 1 สตางค์", [], "bill.py"),
    "fix": ("stock.py มีบั๊กในฟังก์ชัน sell(stock, name, qty) กับ total(items) แก้ให้ทำงานตรงตามคำอธิบายฟังก์ชัน", ["stock.py"], "stock.py"),
    "csv": ("เขียนสคริปต์ reorder.py อ่าน stock.csv แล้วหาสินค้าที่คงเหลือไม่เกินจุดสั่งซื้อ สั่งเติมให้ถึง 2 เท่าของจุดสั่งซื้อ คิดเงินจากราคาทุน เขียนผลลง order.csv มีหัวตารางและคอลัมน์ รหัส,จำนวนสั่ง,เงิน เรียงเงินมากไปน้อย ถ้าเท่ากันเรียงตามรหัส "
            "ช่องที่ไม่มีตัวเลขถือเป็น 0 ไม่นับแถวที่ไม่ใช่สินค้า และต้องใช้กับไฟล์เดือนหน้าที่หน้าตาแบบเดียวกันได้", ["stock.csv"], "reorder.py"),
    "ask": ("ใน stock.csv มีสินค้าอะไรบ้างที่คงเหลือไม่เกินจุดสั่งซื้อ", ["stock.csv"], None),  # ตัวเทียบ: ดูว่า skill ถูกเรียกได้จริงในชุดทดลองนี้
}
COLS = ["task", "arm", "round", "tokens", "cost_usd", "cost_even_cache_usd", "seconds", "requests", "tool_calls", "first_request_tokens", "output_tokens", "skill_called", "other_model_job", "passed", "checks", "tools", "model"]
PRICE = {"write": 8, "read": 0.2, "out": 20}  # ดอลลาร์ต่อล้านโทเคนของ Opus 5.6: เขียนแคช 1 ชม. อ่านแคช ขาออก


def even(calls, output):
    """ราคาถ้าทุกรอบเริ่มโดยไม่มีแคชค้างจากรอบก่อน จะได้เทียบกันได้ตรงๆ"""
    cost, before = output * PRICE["out"], 0
    for c in calls:
        cost += min(before, c) * PRICE["read"] + max(0, c - before) * PRICE["write"]
        before = c
    return cost / 1e6


def one(task, arm, k, n):
    prompt, give, made = TASKS[task]
    d, cfg = f"{WORK}/w{n:02}/shop", f"{WORK}/w{n:02}/cfg"
    os.makedirs(d), os.makedirs(cfg)
    for g in give:
        shutil.copy(f"{HERE}/fixtures/{g}", d)
    if arm == "skill":
        shutil.copytree(SKILL, f"{cfg}/skills/thai-saver")
    env = {a: b for a, b in os.environ.items() if a not in ("CLAUDE_CODE_SYNC_SKILLS", "CLAUDE_CODE_SYNC_PLUGINS")}
    env["CLAUDE_CONFIG_DIR"] = cfg
    t = time.time()
    p = subprocess.run(["claude", "-p", prompt, "--model", MODEL, "--effort", EFFORT, "--setting-sources", "user", "--strict-mcp-config", "--output-format", "stream-json", "--verbose",
                        "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Read,Edit,Write,Skill,Glob,Grep",
                        "--disallowedTools", "SendUserFile,PushNotification,SendMessage,ScheduleWakeup,CronCreate,CronDelete,CronList"],
                       cwd=d, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
    secs = time.time() - t
    open(f"{WORK}/w{n:02}/{task}-{arm}-{k}.jsonl", "w").write(p.stdout)
    ev = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    end = [e for e in ev if e["type"] == "result"][-1]
    calls, tools, skill = {}, [], False
    for e in ev:
        if e["type"] == "assistant":
            m, u = e["message"], e["message"]["usage"]
            if not e.get("parent_tool_use_id"):
                calls[m["id"]] = u["input_tokens"] + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            for c in m["content"]:
                if c["type"] == "tool_use":
                    tools.append(c["name"])
                    skill |= c["name"] == "Skill" and "thai-saver" in json.dumps(c["input"]) or "scripts/ts.sh" in json.dumps(c["input"])
    use = end["modelUsage"].values()
    out = sum(u["outputTokens"] for u in use)
    checks = check(task, d) if made else {}
    if made and os.path.exists(f"{d}/{made}"):
        os.makedirs(f"{HERE}/code", exist_ok=True)
        shutil.copy(f"{d}/{made}", f"{HERE}/code/{'extra-' if len(sys.argv) > 4 else ''}{task}-{arm}-{k}.py")
    return {"task": task, "arm": arm, "round": k, "tokens": sum(u["inputTokens"] + u["cacheReadInputTokens"] + u["cacheCreationInputTokens"] + u["outputTokens"] for u in use),
            "cost_usd": round(end["total_cost_usd"], 5), "cost_even_cache_usd": round(even(list(calls.values()), out), 5), "seconds": round(secs, 1), "requests": len(calls), "tool_calls": len(tools),
            "first_request_tokens": next(iter(calls.values())), "output_tokens": out, "skill_called": skill, "other_model_job": "JOB DONE by" in p.stdout or "rows saved" in p.stdout,
            "passed": all(v is True for v in checks.values()) if checks else "", "checks": json.dumps(checks, ensure_ascii=False), "tools": " ".join(tools), "model": "+".join(end["modelUsage"])}


if __name__ == "__main__":
    # python run.py SKILL WORK 5 new  = รันเสริมเฉพาะงานเดียว เขียนลง results-extra.csv
    only = sys.argv[4] if len(sys.argv) > 4 else ""
    extra = [(only, a, k) for k in range(1, ROUNDS + 1) for a in (("plain", "skill") if k % 2 else ("skill", "plain"))]
    n, plan = 0, extra if only else [(t, a, k) for k in range(1, ROUNDS + 1) for t in ("new", "fix", "csv") for a in (("plain", "skill") if k % 2 else ("skill", "plain"))] + [("ask", "plain", 1), ("ask", "skill", 1)]
    with open(f"{HERE}/results{'-extra' if only else ''}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        for t, a, k in plan:
            n += 1
            r = one(t, a, k, n)
            w.writerow(r), f.flush()
            print({c: r[c] for c in COLS if c != "checks"}, r["checks"], flush=True)
