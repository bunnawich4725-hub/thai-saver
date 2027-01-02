"""Our own way: thai saver's whole-text translation, as its branch does it."""
import os,sys,json
S,f,task=sys.argv[1:4]; sys.path.insert(0,S); sys.stdout.reconfigure(encoding="utf-8")
import api,job,ask
one=next(k for k in api.KNOWN if api.KNOWN[k].get("whole")); os.environ[api.KNOWN[one]["key"]]="x"
api.KNOWN[one].update(url="http://127.0.0.1:11434/v1",gap=0)
job.API=api.known(one)
print("\n".join(map(str,job.job(f,ask.load(f),task,ask_big=False))))
