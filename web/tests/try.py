import sys,os,json
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../..'));sys.path[:0]=[R+'/thai-saver/scripts',R+'/web/core']
import saver_core as c
def brief(r):
    o=[f"[{r['kind']}{'' if r['complete'] else ' ไม่ครบ'}] {r['title']} {r['text']}"]
    for f in r['figures']: o.append(f"  = {f['title']}: {f['value']} {f['small']} ({f.get("formula","")}|{f.get("how","")}) {f.get('rows','')}")
    for t in r['tables']: o.append(f"  T {t['title']} {t['head']} {t['rows'][:5]} {t.get('sum','')}")
    if r['scope']: o.append(f"  scope {r['scope']}")
    if r['used']: o.append("  used "+",".join(str(x['row']) for x in r['used'][:12]))
    if r['missing']: o.append(f"  missing {r['missing'][:3]}")
    if r['unsure']: o.append(f"  unsure {r['unsure'][:3]}")
    for n in r['notes']: o.append(f"  {n['kind']}: {n['text']}")
    if r['options']: o.append(f"  options {[x['label'] for x in r['options']]}")
    if r.get('whole'): o.append(f"  whole {r['whole']['figures'][0]['value']} {r['whole']['scope']['counted']}")
    return "\n".join(o)
if __name__=='__main__':
    print(json.dumps(c.look(sys.argv[1]),ensure_ascii=False))
    for q in sys.argv[2:]: print("==",q);print(brief(c.ask(sys.argv[1],q)))
