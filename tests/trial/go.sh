# The proxy holds the key; the tools run as another user who can reach nothing but the proxy. All that comes back is printed sealed.
K=$PWD/tests/trial; W=$(mktemp -d); MODE=$(cat $K/mode); unzip -q $K/new.zip -d $W/new
M=$(python3 -c "
import sys; sys.path.insert(0,'$W/new/thai-saver/scripts'); import api
k=next(api.KNOWN[x] for x in api.KNOWN if api.KNOWN[x].get('whole')); print(k['url'], k['whole'][0] if '$MODE'=='whole' else k['model'])")
if [ "$MODE" = fake ]; then python3 $K/fake.py & sleep 1; M="http://127.0.0.1:9009 zz"; KEY=x; GAP=0; fi
set -- $M
KEY="$KEY" REAL=$1 REALMODEL=$2 CAP=$(cat $K/cap) GAP=${GAP:-4.3} LOG=$W/log.jsonl python3 $K/proxy.py 2> $W/proxy.err &  # prints number, status and seconds of each request, nothing else
unset KEY; sleep 2
G=$(id -u guest); for t in iptables ip6tables; do sudo $t -I OUTPUT -m owner --uid-owner $G ! -o lo -j REJECT; done
sudo -u guest curl -s -m 5 -o /dev/null https://github.com && { echo "guest has a network: stopped"; exit 1; }
. $K/arms.env; chmod 700 $W
seal() { rm -rf $W/out; mkdir $W/out; sudo find /srv/t/out -maxdepth 1 -type f -exec cp {} $W/out/ \;; sudo chown -R $(id -u) $W/out; tar czf /tmp/all.tgz -C $W --exclude=./new .; echo SEALED; openssl cms -encrypt -aes256 -binary -in /tmp/all.tgz -outform PEM $K/seal.pem; }
for t in $TEXTS; do for a in $ARMS; do [ -f $W/log.jsonl.dead ] && break 2; echo "arm $((++I)) $(date +%T)"; timeout -k 5 1500 sudo -u guest -H env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 H=/srv/t/kit TEXTS="$t" ARMS="$a" bash /srv/t/kit/arms.sh /srv/t/ext /srv/t/kit /srv/t/out >> $W/arms.txt 2>&1 & J=$!; while kill -0 $J 2>/dev/null; do sleep 3; [ -f $W/log.jsonl.dead ] && { sleep 20; sudo pkill -u guest; }; done; seal; done; done
echo DONE
