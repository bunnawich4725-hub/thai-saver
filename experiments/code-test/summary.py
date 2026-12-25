"""พิมพ์ค่าเฉลี่ยจาก results.csv และ results-extra.csv"""
import csv, os
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
for name in ("results.csv", "results-extra.csv"):
    rows = list(csv.DictReader(open(f"{HERE}/{name}", encoding="utf-8")))
    print(name, f"รวม ${sum(float(r['cost_usd']) for r in rows):.2f}")
    for t in dict.fromkeys(r["task"] for r in rows):
        for a in ("plain", "skill"):
            x = [r for r in rows if r["task"] == t and r["arm"] == a]
            m = lambda k: mean(float(r[k]) for r in x)
            print(f"{t:4}{a:6} โทเคน {m('tokens'):>8,.0f} ({min(int(r['tokens']) for r in x):,}-{max(int(r['tokens']) for r in x):,})  จ่ายจริง ${m('cost_usd'):.3f}  แคชเท่ากัน ${m('cost_even_cache_usd'):.3f}  {m('seconds'):.0f} วิ  "
                  f"รอบ {m('requests'):.1f}  ขาออก {m('output_tokens'):,.0f}  เรียก skill {sum(r['skill_called'] == 'True' for r in x)}/{len(x)}  ผ่าน {str(sum(r['passed'] == 'True' for r in x)) + '/' + str(len(x)) if x[0]['passed'] else '-'}")
