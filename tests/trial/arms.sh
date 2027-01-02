# arms.sh EXT TEXTS OUT : every tool on every text, one after another; only talks to localhost:11434
E=$1; T=$2; O=$3; A=http://127.0.0.1:11434; mkdir -p $O/w; cd $O/w; export NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost HF_HUB_DISABLE_TELEMETRY=1
for f in $TEXTS; do
  n=${f%.*}; x=${f##*.}
  if [[ $ARMS == *tbl* ]]; then curl -s $A/arm/tbl-$n; mkdir -p tbl-$n; cp $T/$f tbl-$n/; (cd $E/TranslateBooksWithLLMs && timeout 1400 $E/venv/tbl/bin/python translate.py -i $O/w/tbl-$n/$f -o $O/tbl-$n.$x -sl English -tl Thai --provider openai --api_endpoint $A/v1/chat/completions --openai_api_key x -m m --auto-glossary --refine --no-color) > $O/tbl-$n.log 2>&1
    # its own second pass falls over on a Thai file (the copy it makes is not seen as text), so it is asked for by itself, as its manual offers
    if [ -f $O/tbl-$n.$x.pre-refine ]; then cp $O/tbl-$n.$x $O/tbl-$n-first.$x; curl -s $A/arm/tblrefine-$n; (cd $E/TranslateBooksWithLLMs && timeout 1400 $E/venv/tbl/bin/python translate.py -i $O/tbl-$n-first.$x -o $O/tbl-$n.$x -sl English -tl Thai --provider openai --api_endpoint $A/v1/chat/completions --openai_api_key x -m m --refine-only --no-color) >> $O/tbl-$n.log 2>&1; fi; fi
  if [[ $ARMS == *bbm* ]]; then curl -s $A/arm/bbm-$n; mkdir -p bbm-$n; cp $T/$f bbm-$n/; (cd $E/bilingual_book_maker && timeout 1400 $E/venv/bbm/bin/python make_book.py --book_name $O/w/bbm-$n/$f --api_base $A/v1 --key x --model m --language th --use_context session --single_translate --quiet) > $O/bbm-$n.log 2>&1; cp bbm-$n/*_bilingual.$x $O/bbm-$n.$x; fi
  if [[ $ARMS == *bt* ]]; then curl -s $A/arm/bt-$n; mkdir -p bt-$n; (cd bt-$n && PORT=5077 PYTHONPATH=$E/book-translator/src exec $E/venv/bt/bin/python $E/book-translator/src/translator.py) > $O/bt-$n.srv.log 2>&1 & P=$!; for i in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:5077/health && break; sleep 1; done; timeout 1400 $E/venv/bt/bin/python $H/bt.py $T/$f $O/bt-$n.txt 5077 > $O/bt-$n.log 2>&1; kill $P; wait $P 2>/dev/null; fi
done
for f in $TEXTS; do
  n=${f%.*}; x=${f##*.}
  if [[ $ARMS == *ours* ]]; then curl -s $A/arm/ours-$n; mkdir -p ours-$n/home; cp $T/$f ours-$n/; (cd ours-$n && HOME=$PWD/home timeout 1400 python3 $H/ours.py $E/thai-saver/thai-saver/scripts $f แปลทั้งไฟล์เป็นไทย) > $O/ours-$n.log 2>&1; cp ours-$n/*แปล* $O/ours-$n.$x; fi
  if [[ $ARMS == *raw* ]]; then curl -s $A/arm/raw-$n; python3 $H/raw.py $T/$f $O/raw-$n.$x > $O/raw-$n.log 2>&1; fi
done
