#!/bin/sh
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
# Finds a working Python 3.8+ and runs the skill. Always exits 0, so that the skill still loads. ts.ps1 is the same for PowerShell.
here=${0%/*} run=ask.py program='Claude Code'
[ "$1" = --agent ] && { shift; run=agent.py program='this program'; }  # another program than Claude Code, see agent.py
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
for p in python3 python py /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  # a Mac without Apple's command line tools has a python3 that only opens an install window
  case "$(command -v "$p" 2>/dev/null)" in /usr/bin/python3) [ "$(uname)" = Darwin ] && ! xcode-select -p >/dev/null 2>&1 && continue ;; esac
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 8))' </dev/null >/dev/null 2>&1; then
    "$p" "$here/$run" "$@"
    exit 0
  fi
done
echo "NO DATA: this computer has no Python 3.8 or newer. Tell the user to install it from python.org (on Windows tick 'Add python.exe to PATH'), reopen $program and try again."
