#!/bin/sh
# Finds a working Python 3.8+ (python3, python or py) and runs the skill. Always exits 0, so that the skill still loads.
here=${0%/*}
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
for p in python3 python py; do
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 8))' </dev/null >/dev/null 2>&1; then
    "$p" "$here/ask.py" "$@"
    exit 0
  fi
done
echo "NO DATA: this computer has no Python 3.8 or newer. Tell the user to install it from python.org (on Windows tick 'Add python.exe to PATH'), reopen Claude Code and try again."
