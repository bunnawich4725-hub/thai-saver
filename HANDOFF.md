# HANDOFF: thai saver Demo on Windows and Mac, and .xlsb

Releases are made by GitHub Actions from `main` (see Release). `V.1` and `demo` were made by hand. The licence is the owner's to decide.

## Tested

`.github/workflows/check.yml` runs on every push to `main` and `windows-mac`: `tests/check.py` and `tests/block.py` on Linux, Mac and Windows (Git Bash, PowerShell 5.1, PowerShell 7), and `tests/e2e.py` in the real Claude Code on Mac and on Windows with and without Git Bash. The model is a stand-in: real answers and real token use are untested.

The .xlsb reader gave the same cells as the .xlsx twins of 19 public pandas sample files.

## Release

To release: raise `version` in `thai-saver/SKILL.md`, write `.github/releases/VERSION.md` (the release text, in Thai), push to `main`. When every check has passed, the job `release` runs `.github/release.sh`: it zips `thai-saver/` and publishes it as `demo-VERSION`, latest. A version that already has a release is left alone. The job uses the workflow's own token with `contents: write`; no other job can write contents, and pull requests and forks run nothing.

`.github/workflows/retry.yml` runs after a failed check on `main`. It starts the failed jobs again, with `actions: write`, only if all of them were cancelled because GitHub had no machine free. A failed test, or a run cancelled by hand, stays as it is. After 8 attempts it stops.

## Windows without Git Bash

Claude Code uses PowerShell there. Its permission check did not let a skill start its own `ts.ps1` while loading, with any of the `allowed-tools` rules tried (2.1.358). So the skill loads, prints `NOT RUN YET` with the request, and Claude runs `ts.ps1` through the PowerShell tool after the user allows it. That is one more round.

The command block in `SKILL.md` is read by both shells: PowerShell sees the bash half as a comment, bash skips the PowerShell half as a heredoc.

## Formulas and untidy columns (v1.3)

Up to release `demo`, a formula that could not be read in full was cut down to one of its fields and still answered. Now `Table.value()` in `ask.py` uses every word of it or refuses. `cell()` reads one cell:

- blank, `-`, N/A, Excel errors, other words: no number. Left out, and `LEFT OUT` gives how many and which rows.
- `หมด` in a stock field: 0, reported as `COUNTED AS 0`. In any other field it is left out.
- a unit in some rows and none in the rest: one unit, reported as `UNIT`. Two units, or a dozen, box, percent and the like among bare numbers: refused, with the reason.

`คงเหลือ`-like fields are found by `STOCK`, scale words by `SCALE`; both lists are short and can miss a word.

## Worked out before Claude reads it (v1.4)

A second round costs about as much as the whole first one, so `ask.py` works out what the question asks for:

- `facts()`: value of the stock (at cost and at the selling price, unless the question says which), profit, sold out, below the reorder point, "field, comparison, number", a formula in brackets, and mixed units (a total per unit; one total only when the question gives the size, such as 1 โหล = 12). Every line names its formula and how many rows it covers.
- `ask_groups()` / `sum "EXPR" --by FIELD`: totals for every value of a field. A question with a condition or about one item of a group (`PICKED`) does not get them, since a group total would answer something else.

- `numbers_kept()` in `job.py`: compares the numbers of a file with those of its translation, because Haiku kept opening both to check.

Measured on 2026-12-25 against 1.3 with the real Claude, 15 tasks, 2 rounds each (the median per task, summed): tokens -25% on Sonnet 5.6 and on Haiku 5.5, cost -11% and -19%. The 9 tasks that used to need a second round gave all of it on Sonnet (-37% there); 4 control tasks did not move. No wrong answer was found in either version. Another mix of questions gives another figure. Haiku loaded the skill for translating in 4 of 4 runs (1.3: 1 of 4), and none of 14 coding runs loaded it.

The words are found by the short lists at the top of `ask.py`; a wording that is not in them falls back to what 1.3 showed.

## Known limits

- Windows PowerShell 5.1 turns Thai into ??? in a pipe to a program, so the question goes to `ask.py` in the variable `THAI_SAVER_ASKED`.
- A Group Policy can still block `ts.ps1`.
- Without Git Bash, a request with `#>` or a line that starts with `'@` breaks the command block.
- Claude Code refuses a question with a quote right after `{`, and does not run the block when the arguments were piped in.
- Claude Code 2.0.42, 2.1.38 and 2.1.122 gave no usable result in a quick try. Cause not looked into.
- An .xlsb whose formulas were never calculated gets no warning (an .xlsx does).

## Run the checks

    python -m pip install openpyxl
    PYTHONUTF8=1 python tests/mk.py /tmp/fx
    python tests/check.py thai-saver /tmp/fx sh          # or powershell, or pwsh
    python tests/block.py thai-saver sh                      # or powershell, or pwsh
    python tests/e2e.py thai-saver /tmp/fx mylabel       # needs the claude command, no sign-in
    python tests/compare_xlsx.py thai-saver/scripts FOLDER   # FOLDER holds .xlsb files with .xlsx twins

In PowerShell set `$env:PYTHONUTF8 = '1'` first. All test data is made up.
