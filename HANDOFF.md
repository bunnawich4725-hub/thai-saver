# HANDOFF: thai saver on Windows and Mac, and .xlsb

Unfinished work on branch `windows-mac`. `main` and release V.1 are unchanged. Working name in the code: v.1.2 (a file named v1.1 is already out). The owner has not settled the name or the licence.

## Tested so far: Linux only. Nothing has been run on real Windows or Mac.

- `tests/check.py` with `ts.sh`: 47 ok, 0 bad (Python 3.13, stand-in claude). This includes the 31 checks of v.1.
- `tests/e2e.py`: the skill loaded in the real Claude Code 2.1.358 against a stand-in model service: 5 ok, 0 bad.
- .xlsb reader: 19 of 19 public pandas sample files (`pandas/tests/io/data/excel`) gave the same cells as their .xlsx twins. They are not copied here. LibreOffice opened two files that `tests/xlsb.py` wrote.

## Done

- `scripts/reader.py`: .xlsb read with the standard library: shared and inline text, packed numbers, dates (1900 and 1904), booleans, errors, saved formula results, merged cells, hidden sheets.
- `scripts/job.py`: finds `claude` outside PATH too; on timeout ends the whole process tree (`taskkill /T` on Windows).
- `scripts/ts.sh`: extra Python places on Mac; skips the Mac python3 that only opens an install window.
- `scripts/ask.py`: clearer message when a file is locked; drops a leading BOM from stdin.

## Half done (written, never run)

- `scripts/ts.ps1`: the PowerShell twin of `ts.sh`, for Windows without Git Bash.
- The command block in `SKILL.md` is meant to work in both bash and PowerShell: PowerShell should see the bash part as a comment, bash skips the PowerShell part as a heredoc. Only the bash side has run (Claude Code 2.1.243 and 2.1.358).
- The `PowerShell(...)` rule in `allowed-tools`: the docs promise `${CLAUDE_SKILL_DIR}` only in Bash rules, so it may not match.

## Found

- v.1 has no .xlsb reader, and .xlsb is on neither its readable nor its known-but-unreadable list.
- v.1 calls `sh` with a heredoc. Claude Code uses PowerShell on Windows when Git Bash is missing, and a heredoc is not PowerShell, so v.1 should fail there (from the docs, not seen).
- Claude Code starts PowerShell with `-ExecutionPolicy Bypass`; a Group Policy can still block `ts.ps1`.
- Claude Code does not run the block when the arguments were piped in; its message says the same for pasted or attached text. It also refuses a question with a quote right after `{`. The `{` case is the same in v.1.
- Claude Code 2.0.42, 2.1.38 and 2.1.122 gave no usable result in my quick try, with v.1 or with this version. Cause not looked into.
- An .xlsb whose formulas were never calculated cannot be told apart here, so it gets no warning (an .xlsx does).

## Left

1. Run the checks on real Windows (Git Bash; PowerShell 5.1; PowerShell 7; no Git Bash) and Mac. No GitHub Actions workflow has been written.
2. Fix what that shows, then rerun everything on Linux.
3. Update both README files (still the v.1 text: they say Windows needs Git Bash and do not list .xlsb), then build the zip.
4. Real model answers and real token use are untested.

## Run the checks

    python -m pip install openpyxl
    PYTHONUTF8=1 python tests/mk.py /tmp/fx
    python tests/check.py thai-saver /tmp/fx sh          # or powershell, or pwsh
    python tests/e2e.py thai-saver /tmp/fx mylabel       # needs the claude command, no sign-in
    python tests/compare_xlsx.py thai-saver/scripts FOLDER   # FOLDER holds .xlsb files with .xlsx twins

In PowerShell set `$env:PYTHONUTF8 = '1'` first. All test data is made up.
