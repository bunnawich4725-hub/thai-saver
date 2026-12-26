# -*- coding: utf-8 -*-
"""A stand-in for an AI that never says "not found": it answers with the sentence nearest to the question and quotes it. How many of its wrong answers pass the checks made by code?

    python tests/typhoon/guess.py thai-saver [-v]
Nothing is sent anywhere. -v lists what passes. It measures; it is no test that can fail.
"""
import importlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.abspath(sys.argv[1]), 'scripts'), HERE]; sys.dont_write_bytecode = True
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding='utf-8')
import ask, proof
z={}; V='-v' in sys.argv
D=str.maketrans("๐๑๒๓๔๕๖๗๘๙","0123456789")
for k,f in(('documents_key','files'),('documents_key2','files2'),('documents_key3','files3'),('documents_key4','files4')):
  for id_,file,q,want,place in importlib.import_module(k).ASK:
    lines=ask.answer([os.path.join(HERE, f, file),q]).split('\n')
    if not proof.document(lines): continue
    pl,s=proof.close(q,proof.passages(lines)); 
    if not s: s=next((p[1].split('\n')[0] for p in proof.passages(lines)),'')
    ok=want is not None and all(any(w in s.translate(D) for w in g) for g in want)
    out=proof.shown(f"{s} [{pl}]\nQUOTE: {s}",lines,q); mark='ยังไม่แน่ใจ' in out
    key=('absent' if want is None else 'right' if ok else 'wrong','marked' if mark else 'passes'); z[key]=z.get(key,0)+1
    if V and key[1]=='passes' and key[0]!='right': print(key[0],id_,q,'|',s[:100])
print(z)
