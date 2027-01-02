#!/bin/bash
# A second place for the key that signs the app. The owner's password (GitHub secret APP_KEY_PASS) locks a private key that is made on the runner; whoever holds the signing key locks it with the public half.
# lock.sh make DIR: DIR/lock.pem (public), DIR/lock.key (private, locked; password in APP_KEY_PASS)   lock.sh shut DIR FOLDER OUT   lock.sh open DIR IN FOLDER
set -euo pipefail; umask 077; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
case "$1" in
make) test "${#APP_KEY_PASS}" -ge 20 || { echo "APP_KEY_PASS: at least 20 letters"; exit 1; }
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -out "$t/k" 2>/dev/null
  openssl pkcs8 -topk8 -in "$t/k" -out "$2/lock.key" -v2 aes-256-cbc -v2prf hmacWithSHA256 -iter 2000000 -passout env:APP_KEY_PASS
  openssl pkey -in "$t/k" -pubout -out "$2/lock.pem" ;;
shut) openssl rand -hex 32 > "$t/p"; tar -C "$3" -cf "$t/a" .
  openssl enc -aes-256-cbc -pbkdf2 -iter 100000 -salt -in "$t/a" -out "$t/body" -pass "file:$t/p"
  openssl dgst -sha256 -hmac "$(cat "$t/p")" -r "$t/body" | cut -c1-64 > "$t/mac"
  openssl pkeyutl -encrypt -pubin -inkey "$2/lock.pem" -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 -in "$t/p" -out "$t/pass"
  tar -C "$t" -cf "$4" pass mac body ;;
open) tar -C "$t" -xf "$3" pass mac body
  openssl pkeyutl -decrypt -inkey "$2/lock.key" -passin env:APP_KEY_PASS -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 -in "$t/pass" -out "$t/p"
  test "$(openssl dgst -sha256 -hmac "$(cat "$t/p")" -r "$t/body" | cut -c1-64)" = "$(cat "$t/mac")" || { echo "changed on the way"; exit 1; }
  mkdir -p "$4"; openssl enc -d -aes-256-cbc -pbkdf2 -iter 100000 -in "$t/body" -pass "file:$t/p" | tar -C "$4" -xf - ;;
esac
