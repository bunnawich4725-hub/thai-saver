"""What /thai runs in this round instead of ts.sh: one question over every data file of the folder. asked.py SCRIPTS "QUESTION"
The joined answer comes first, then the same question asked of each file alone: a total is never shown without its parts."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, sys.argv[1])
import ask, files, prism

sys.stdout.reconfigure(encoding="utf-8")
words = ask.split_words(" ".join(sys.argv[2:])); every = sorted(files.files_here())
out = prism.ask_many(sys.argv[1], every, list(words))
if "NOT ADDED UP" not in out:
    out += "\nEACH FILE ALONE, the same question:\n" + "\n".join(ask.answer([p] + words) for p in every)
print(out)
