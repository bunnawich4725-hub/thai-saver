set -e
mkdir -p /srv/t/ext/venv; cd /srv/t/ext
get() { git init -q $2; git -C $2 fetch -q --depth 1 https://github.com/$1/$2 $3; git -C $2 checkout -q FETCH_HEAD; }
get KazKozDev book-translator 01907d87d163b44c68f2cbde6cb4a121d4750d90
get hydropix TranslateBooksWithLLMs bb48f9ab540b8f71939c9d17081196eac713bd10
get yihong0618 bilingual_book_maker 2dd1d59e46bb4b01d9c1a313ff3d0095f384b128
for v in bt tbl bbm; do python3 -m venv venv/$v; done
venv/tbl/bin/pip -q install -r TranslateBooksWithLLMs/requirements.txt & venv/bbm/bin/pip -q install -r bilingual_book_maker/requirements.txt &
venv/bt/bin/pip -q install torch --index-url https://download.pytorch.org/whl/cpu
grep -v comet book-translator/requirements.txt | grep -v '^#' > /tmp/bt-req.txt; venv/bt/bin/pip -q install -r /tmp/bt-req.txt protobuf tiktoken; wait
unzip -q ../kit/new.zip -d thai-saver
# the models it would fetch at first use, now, as it has no network later
venv/bt/bin/python -c "
from gliner import GLiNER; GLiNER.from_pretrained('urchade/gliner_multi-v2.1')
from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-m3')
"  || { echo MODELS MISSING; exit 1; }
venv/tbl/bin/python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"
echo installed
