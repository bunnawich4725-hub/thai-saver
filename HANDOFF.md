# HANDOFF: thai saver Demo on Windows and Mac, and .xlsb

**Where things are now:** `ARCHITECTURE.md`. Older notes below name `ask.py` and `paper.py` for code that has since moved: tables to `table.py` and `lookup.py`, finding the file to `files.py`, reading Word and PDF to `build.py`, shared Thai words to `words.py`.

Releases are made by GitHub Actions from `main` (see Release). `V.1` and `demo` were made by hand. The owner, Bunnawich, chose PolyForm Noncommercial 1.0.0 on 28 Dec 2026, from 2.0-beta on: `LICENSE.md` is the standard text, unchanged, `NOTICE.md` holds the Required Notice line. Both are also in `thai-saver/`, so that they are in the zip; keep the copies alike.

## Tested

`.github/workflows/check.yml` runs on every push to `main` and `windows-mac`: `tests/check.py` and `tests/block.py` on Linux, Mac and Windows (Git Bash, PowerShell 5.1, PowerShell 7), and `tests/e2e.py` in the real Claude Code on Mac and on Windows with and without Git Bash. The model is a stand-in: real answers and real token use are untested.

The .xlsb reader gave the same cells as the .xlsx twins of 19 public pandas sample files.

## Release

To release: raise `version` in `thai-saver/SKILL.md`, write `.github/releases/VERSION.md` (the release text, in Thai), push to `main`. When every check has passed, the job `release` runs `.github/release.sh`: it zips `thai-saver/` and publishes it as `demo-VERSION`, latest. A version that ends in `-beta` is published as a prerelease and never as latest; one that ends in `-dev` is not published. A version that already has a release is left alone. The job uses the workflow's own token with `contents: write`; no other job can write contents, and pull requests and forks run nothing.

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

## Which rows a question means (`thai.py`)

`scope()` finds the names and values the question says, those after a word such as ยกเว้น, and the words no row has. Two of one sort are added together, two sorts narrow each other. It gives rows, or a reason (`stop`) why they can't be told; then nothing is added up (`NOT CALCULATED`). A leftover word gets a `CHECK` line, a condition nobody worked out `NOT APPLIED`. `ASKING` lists the words that never name rows: a common word missing there is taken for a condition and costs a refusal.

`tests/totals.py` adds up the right figure on its own and compares. `questions_dev.py` was used while writing. The four `questions_new*.py` were each run once on code that had not seen them, then used to fix it: 37 of 43, 33 of 37, 20 of 27 and 27 of 29 right the first time; 11 of the 19 misses were a wrong figure, the rest no figure. All pass now, so they no longer say how it does on new questions: write new ones for that.

Not worked out yet: ranges (ระหว่าง 10 ถึง 20), numbers in words (2 พัน), months, "ยังไม่...", a nickname or another spelling (vios).

A line of the file that looks like one of the skill's own gets `›` in front (`quiet()`).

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
    python tests/totals.py thai-saver                        # figures against figures added up apart
    python tests/labels.py thai-saver                        # labels land on their own rows
    python tests/block.py thai-saver sh                      # or powershell, or pwsh
    python tests/e2e.py thai-saver /tmp/fx mylabel       # needs the claude command, no sign-in
    python tests/compare_xlsx.py thai-saver/scripts FOLDER   # FOLDER holds .xlsb files with .xlsx twins

In PowerShell set `$env:PYTHONUTF8 = '1'` first. All test data is made up.

Real Claude, 25 Dec 2026, commit c30d290 against 1.4 (208 runs, by another session): it often passes the file name twice ("parts.csv ดูไฟล์ parts.csv ..."), and the new row filter took the second one for a product name and refused. `unnamed()` in ask.py now takes every mention of the chosen file out of the question; `tests/questions_real.py` holds these wordings. "If all of it sells, how much money" (`SELL`) is the value of the stock, no longer the sold-out list. Run again on ceed8e7: 30 of 30 right, no refusal.

After ceed8e7 (114 real runs) four faults were fixed. rows.py: each row ends with a random two-letter tag that its answer must repeat; an answer with the tag of another row throws the whole part away (the small model had slipped by one row in 4 of 26 runs, silently, in 1.3 and 1.4 too). A label right beside the right tag but wrong in itself can't be seen by code. Answers with two labels ("ราคา, แย่") are joined to one when most rows have them; when most answers fit no label it stops before paying the bigger model. ask.py: after a condition, cells with no number in its field are told again. thai.py: a name that begins with a common word (มาสด้า) is one name, `HEAD` and `AFTER`. A word that no name or value of the file explains now always stops the figure (it was only a CHECK line), unless it is a way of speaking (`TALK`); the refusal says to ask once more without a word that is only talk. `tests/questions_talk.py` holds both sides: names the shop does not have, and whole-shop questions as people speak. `tests/labels.py` holds the labelling cases; `tests/fake_claude.py` now returns the tag, so the suites of 1.2 and 1.3 pass only with this newer stand-in.

26 Dec 2026, amounts with units: ชิ้น, ตัว, อัน and pcs (`ONE` in ask.py) count alike, with or without cells that have no unit; the UNIT line gives the total of each word so the reader can check. Every other mix still gives one total per unit, now with NOT CALCULATED and with the cells that have no number told; per group too, where the field used to be passed over in silence. "เท่าไหร่" adds the price only when the question names no field. `tests/questions_units.py` holds these cases.

Then 36 runs with real Claude on 9757815: 35 right. Haiku once counted 3 sold-out items instead of 4 although the question said "-" means no stock, because the script left the cell out. `marks.py` now reads what a question says about a mark ("ขีดคือหมด", "ช่องว่างแปลว่าไม่มีของ", "ของหมดร้านจะเขียน -") and counts it as 0 in the stock field only, with a COUNTED AS 0 line; what it can't read as "nothing left" is quoted in a NOT APPLIED line. `tests/questions_marks.py`: four sets of wordings, each tried once on code that had not seen them: 22 of 24, 18 of 24, 9 of 15, 9 of 10. The misses gave no figure or a warning, none a silent wrong count.

26 Dec 2026, v1.5 (not released), questions as Thai people ask them. Before a figure is worked out the rows are cut to what the question says, and a line tells which rows were kept:

- `dates.py`: the date column (ISO, d/m/y, Thai months, Thai or western years) and the period in the question. Two periods joined by และ/กับ are added; two that limit each other are met. A month without a year, in a file with several, is refused. `ASK_TODAY=2026-12-25` fixes today for tests.
- `query.py`: "100 ถึง 700", "แพงกว่า", "2 พัน", "หมื่นห้า", and the months, quarters and years for "รายเดือน".
- `spell.py`: one slip of the keyboard, or the same sound in the other script (vios, วีออส). Always told in a READ AS line. One letter that differs in a short name (อาคารซี, อาคารบี) is not a slip.
- `figure_only()` in ask.py: a question that asks for a figure gets the figure, not the rows behind it.
- `averages()` in query.py: "average per day, month, branch, glass" is the total over their number; days are those that have rows. `tests/questions_average.py`.

- `counted()` in query.py: "กี่แก้ว" when no field is called แก้ว. The verb picks the field (ขาย, เหลือ, เบิก, รับเข้า); a READ AS line names it; two that fit are both given; none that fits gives no figure. `questions_counted.py`, and `questions_counted2.py` 22 of 23 right the first time it ran, no silent wrong figure.
- When nothing can be added up, the rows are sent only if they are few (600 tokens).

None of these modules know anything of Claude. Exams, each run once on code that had not seen it, then kept as tests: `questions_exam.py` 229 of 234 right, no silent wrong figure; `questions_exam2.py` 75 of 83 (one of the 8 was a wrong key), 5 silent wrong; `questions_exam3.py` 57 of 59, none silent. On the first exam 1.4 had 101 right and 33 silent wrong.

26 Dec 2026, v1.6 (not released), another AI than Claude. The core (ask, query, dates, thai, spell, marks, reader) prints text and calls no model. What is tied to Claude Code is `claude.py` (the claude command), `ts.sh`, `ts.ps1` and `SKILL.md`. `job.call()` is the one door to another model: the claude command, or `job.API` when `wrap.py` set it. The skill never sets it, so a key lying in the environment sends nothing anywhere.

- `api.py`: OpenAI-style chat requests, standard library only. https or this computer only; the key comes from the environment, follows no redirect and is cut from error texts; 429 and 5xx are tried again up to three times.
- `wrap.py`: works the question out first, then one request with the result, so no tool calling and no extra step. It cuts what does not fit and says so, and warns when the answer holds a figure that was not in the result.
- Typhoon takes 8,192 tokens in one request, question and answer together (its API reference and its tokens page, read 26 Dec 2026; its models page says 128K, so test before trusting more).
- `tests/wrap.py` runs against a stand-in on every system. `tests/typhoon/`: the round for the real service, 13 questions on files that fit one request (with and without the skill) and on bigger ones (with the skill only), the answers written beforehand in `answers.json`. Run once with the real Typhoon on 26 Dec 2026 at ab298b9 (run 51873117999), every answer read by hand: through the skill 26 of 26 right, one request each, 442 tokens on average; the whole file 4 of 13, 9 wrong with nothing said, 4,554 tokens. On the 11 questions about files above 2,000 tokens: 5,780 against 57,489 tokens. Fault found: in 20 of 26 answers it filled in labels from our own rules (COUNTED AS 0, UNIT) and 8 got a false warning about the figure 0. `rules()` now speaks of labels only when the result has one, and `tidy()` drops the made-up ones; asked again the same day (run 51875429791, code 1e0b2d3): 26 of 26 right, no made-up label, no false warning, 389 tokens on average. The two rows with no number, the misspelled brand and the item not in the file were told in all 6 answers that needed it. `.github/workflows/typhoon.yml` runs it on a push to the branch `typhoon-run`, with the secret `TYPHOON_API_KEY`.

26 Dec 2026, v1.7 (not released), Word and PDF files, standard library only (PyMuPDF is AGPL; pypdf gives no places of letters; nothing to install keeps the skill easy to set up).

- `pdf.py`: objects, streams, fonts, then every letter with its place; marks go to the letter they stand on; lines, tables with and without ruled lines, two columns of writing. A scan, a locked file and a file that does not say which letter a shape is are refused with a reason; partly scanned, damaged or wrongly stored text gives a WARNING line.
- `word.py`: headings by style, automatic numbers (ข้อ 1, 1.1, ก), tables with merged cells, text boxes, footnotes; tracked changes are taken as accepted and told.
- `paper.py`: passages and tables with their page or heading, a table over several pages joined into one, the question's parts chosen by rare letter groups, places by number (หน้า 5, ข้อ 12, หมวด 3). Figures from a table go through the same code as a CSV.
- Known limits: PDFs made by WeasyPrint with the Loma font name some marks wrongly in the file itself, so any reader gets them wrong; encrypted PDFs, also those that open without a password, are not read; a question in quite other words than the document may miss.
- `tests/papers.py`: odd files built byte by byte, and files of real programs in `tests/docs/files` (made with `tests/docs/make.py`; Chrome, LibreOffice, Typst, ReportLab, fpdf2, python-docx). Edge on Windows, and Chrome and WebKit (Safari) on macOS, were checked by hand and are not kept, because their fonts belong to those systems.
- Exams for documents, 30 questions each with the key written first, looked for in the text that would reach the AI (no real AI yet). Right on the first run, all formats together: 130 of 180, 129 of 150, 122 of 150, 117 of 150, 143 of 150. After fixes: 232 of 240, 150, 139, 146, 150 of 150. What is left asks in other words than the document uses, or is a file whose marks are stored wrongly (WeasyPrint with Loma).
- First round with a real AI (Typhoon, 26 Dec, `tests/typhoon/documents.py`): 23 of 30 right, 6 wrong with no warning, 1 with no answer in time; 21,147 tokens against 190,746 for the whole files. Causes, each now a test: ทุกกอง chose the rows with กอง in the name; a running number was listed as a figure; "least" had to be read from the end of a long list; above the budget was not worked out; nothing found and no second look. One was the AI misreading a right passage. `documents_key2.py` is the second set.
- Round two on 05b6e1f, answers read by eye: Typhoon 28 of the old 30 and 28 of 30 new (50,653 tokens, about 3.6 s a question), SEA-LION v5 27B 28 and 29 (34,108 tokens, about 1.7 s); no request was slow. The target (29 of 30 new, none silently wrong) is not met. Left: a rule with two cases misread by Typhoon, a rate for one loan given for another by SEA-LION, "how many ลาน" read as names and not as จำนวนลาน by both. A count with a limit that missed its table and a second look that dropped the right passage are fixed since. `documents_key3.py` (word `third`) is a new set, not run against any code yet.
- Round three on b2e22f4, 30 new questions, answers read by eye: Typhoon 23 right, 6 silently wrong, 1 wrong with a warning (21,665 tokens, about 13 s, 3 retries for slowness); SEA-LION 25 right, 5 silently wrong (16,296 tokens, about 1.5 s). Missed by both, so ours: f2, f3, f7, h6. Ours for one: f5. The AI's own: f6, h3, i9 (Typhoon).
- What changed after it. `sure()` in paper.py says how much of the question's rare letter groups the best passage holds, without the words of the document's title. Below 0.45 a document of up to 3,500 tokens goes whole, or by the whole sections of the closest passages (from 0.3); a longer one is searched once more by wrap.py with headings and other words the AI picks in one request. The most or least row is said in full first. ทุกชั้นเดือนละ leaves no row out. A word of liking (ชอบ) beside a value is not a condition.
- `proof.py`: the AI copies the words it rests on (QUOTE:), code looks them up in what was sent, checks figures, bans, sides of a contract, a time asked for, and the row code ranked first. Replay of 210 recorded answers with the closest sentence in place of a quote (they hold none): of 17 wrong answers that claimed something 3 are doubted, of 161 right ones 5. This shows false alarms, not how well made-up quotes are caught. Two rules (a limit told as a fixed figure; no shared word) doubted 13 more right answers and caught none, so they are left out.
- True sentences about something else (26 Dec, branch `claude/inspiring-archimedes-7sojy5`, from fc22167): `another()` in proof.py doubts a quote that does not hold the kind of thing asked for (`KINDS`), a thing asked about that is nowhere in what was sent (`missing()`), and a quote when another line stands much closer to the question (`far()`). Code only, so it is the same for every AI. `tests/guess.py` measures it with a stand-in that always guesses; `tests/guess_key.py` holds the questions. Set 10, written before the last fixes and run once: 88 of 156 guesses caught (18 before), 1 of 44 right questions doubted (1 before, the same one). Sets 1 to 9 were used while writing: 462 of 735 (159 before), 1 of 194 doubted (1 before). The first run of sets 4, 5, 6 and 8 doubted 4 of 61 and that of set 9 4 of 51, so new kinds of documents may bring new false doubts. The first stand-in (`tests/typhoon/guess.py` in 6566b09) gets 39 of 65 wrong and 8 of 14 absent answers past the checks, 53 and 12 on fc22167; its one right answer doubted (f5) quoted the wrong clause. The stand-in answers in the document's words and no real AI was asked. Guesses from the right passage, or in nearly the same words, still pass. A new doubt also widens the search, so it can cost one or two more requests. `proof.trial("blind", "decline")` switches on two ways for a round with a real AI, both off otherwise: the second request without the answer in it (arXiv 2411.06037), and exact words for "not found" (arXiv 2310.11877, which cost 7 to 8 points on answerable questions there). `proof.trial()` puts them off. `cut_off()` doubts a quote that stands where `fit()` in wrap.py cut a passage for want of room, since an exception may follow; it knows the place by the line "INCOMPLETE: the passage above is cut", so keep those words. The rest of a clause split over two passages was sent along in two made-up documents from 1,500 tokens of room up, not at 800.
- Round four on e1fc0ce, 30 questions by a session that had not seen the word lists: SEA-LION 27 right (5 of them doubted), 1 wrong with a warning, 2 silently wrong, 37,148 tokens; Typhoon 19 right (4 doubted), 5 wrong with a warning, 6 silently wrong, 39,464 tokens; the whole files 190,349. Eight wrong answers never got the deciding line, two were tables that code refused, four were Typhoon's own. The false doubts came from passages read only to their first line break.
- What changed after it. Right answers decide a pass and tokens are only reported. `ROOM` (6,000): a document up to here goes whole; `LONG` (4,000): the closest passages of a longer one, in its own order; `LEFT`: what the asked AI has room for, set by wrap.py. A table brings its totals, most and least, worked out by code. A quote that fails widens the search, and `Talk.second()` asks the same AI YES or NO whether the quote answers the question. `MORE` in paper.py holds everyday words that are only looked for beside the question's own.
- Practice without a real AI: 109 new questions over five made-up documents (5,264 to 7,812 tokens), a third held aside. The deciding line is sent for 93 of 93 that have one; with the documents joined into two (13,562 and 17,672) 93 of 93, into one of 31,234 tokens 93 of 93. At 2,500 tokens instead of 4,000 for a long document, measured before the last fixes: 91 of 93 and 87 of 93.
- `elsewhere()` in proof.py doubts a quote from another heading than the one the question names: 29 of 324 wrong quotes caught, 0 of 174 right ones doubted. Tried and left out: the thing asked about has to stand in the quoted passage (85 to 143 caught, 15 to 32 of 174 right doubted), and the thing asked about is nowhere in the document (7 to 10 of 16 caught, 10 to 16 of 93 right doubted).
- Shared first places are told: all names up to eight, else three and how many more; the same for the head of a long ranking of a data file. What code works out from a table, and the rows of a table that goes whole, are sent once. `KINDS` in paper.py: a rabbit is looked for as สัตว์เลี้ยง when the document has no rabbit.
- `tests/typhoon/guess.py` is the guessing stand-in: 52 of 65 wrong and 13 of 14 absent answers pass the checks of code.
- Words without spaces. Letters are compared in threes and fours, and a short word that stands alone (`SHORT`) or a tone mark adds to the score. Looked at first: Elastic's guide to Japanese search (character pairs decide what matches, whole words add to the score) and a Microsoft study of Chinese (words and character groups are about as good, joined they are best). A Thai word splitter such as PyThaiNLP would need an install. 16 passages that share only the key word with the question, against 16 that hold its letters in other words: first in 5 before, 14 after.
- Tried and left out: raising passages with ห้าม, อนุญาต or ต้อง when the question asks "ได้ไหม". One more of 93 at 2,000 tokens in one of two long sets, nothing at 4,000.
- `one_head()` writes a heading of two rows out in full (Japanese RAG benchmarks report merged headings as the weak point of small models). Before it the second row counted as data and columns were called col3. Three rows of headings are not handled.
- A name in the other script (spell.py). ฮุนได was taken for Honda, 0.89 alike, and Honda's total was given. Names are taken for each other only from `SURE` (0.92) on; below it, down to 0.7, nothing is worked out and the user is asked. Three sound rules were wrong and pushed true pairs down: แกร็บ (a cluster), เมก้า (เ-า read over two consonants), ย against y. On 75 names both ways (150 tries): 123 found, none wrong, none matched when the name is not in the file. A long name one letter off in the same script is still taken for a slip and told as READ AS: พรรณนิภา and พรรณวิภา.
- `.github/workflows/documents-round.yml` asks Typhoon, SEA-LION and Gemini the same fifth set on a push to `ai-run`. The set is added only on that branch.
- `documents.py ... nocheck` leaves the YES or NO request out, to see in one round what it is worth.
- Known limit: a guess with a true quote. A stand-in that always guesses gets 52 of 65 wrong answers and 13 of 14 answers to absent questions past the checks made by code. The YES or NO request is meant for these and is not measured with a real AI yet.
- Services are entries of `KNOWN` in api.py, with all that differs between them; no other file knows a name. `THAI_SAVER_API` is the user's own choice, else Typhoon. Gemini (`gemini-3.5-flash-lite`) is there and has not been asked anything yet. Google's pages, read 26 Dec 2026: free of charge with "used to improve our products: yes" (pricing), "human reviewers may read, annotate, and process your API input and output" (terms), "Reasoning cannot be turned off for Gemini 3 or Gemini 4 models" (OpenAI compatibility, in beta). The limits are not on the pages, only in the account's own AI Studio.
- 28 rephrased questions without any AI, three sizes: the text sent held the answer in 17 before and 27 after. Tokens per question on the 90 known questions: documents below 2,100 tokens 498 to 1,034, below 8,000 650 to 1,187, above 766 to 653. The smallest gain nothing any more when the code is unsure.
- Python 3.9 on Windows cuts a long source line inside a Thai letter when the file is run directly ("Non-UTF-8 code"): a file with long Thai lines needs the coding line at its top.
- `lasting()` in query.py: "เช่า 7 วันขึ้นไป" is a condition when one field counts days.

## Round five with real AIs (26 Dec, 35c3192, 36 unseen questions) and what followed
- Not passed. Right, silent wrong: SEA-LION 35, 1. Typhoon 32, 3 (1 more warned). Gemini 3.5 Flash-Lite 31, 5. Tokens 57,924 / 82,945 / 65,241 against 212,360 for whole files (our estimate). Every deciding line had been sent, so all of it is about the answer, not the search.
- A quote that stops early (a forgotten phone: "valuables go to the manager at once" left out): `after()` shows what the paragraph says next, at most 160 letters, a long one with its first exception. Work on omissions (arXiv 2611.25539) finds plain word matching near chance at telling what is left out, so code does not judge it, it shows the text.
- Ties and the most or the least: `ends()` reads what code worked out, `tied()` adds the rows left out, `doubts()` warns when another row is named. Silent when the question is about some rows, names another table, or two tables have the column.
- "Not found" though it is there: models refuse wrongly even with the answer in front of them (arXiv 2509.01476). Our own rule "never add up" forbade the sums, so documents now get `wrap.SUM` in its place; `paper.card()` works out a profit from income and cost; `proof.LOOK` asks once more which lines come closest (one more request, only after "not found"), and only true lines are shown, as not sure. A "not found" that itself gives figures of the document is doubted.
- Sums of the AI: `working()` does them again from the quoted figures (a count times its own rate, sums of one unit) and shows the working. The doubt goes only when every quoted figure went into it: 10 x 50 = 500 with 100 left out stays doubted.
- Replay of the recorded answers of rounds four and five (168): wrong ones warned or completed 10 -> 16 of 24, right ones doubted 26 -> 14 of 144; rounds one to three (207, before quotes, the nearest line stands for one): 7 -> 7 of 25 and 37 -> 36 of 182. `SUM` and `LOOK` change what the AI says, so a replay can't show what they are worth: that needs a round.

## Last pass before the last round of step 4 (26 Dec, after 5a17a8b)
- `paper.repeated()`: below 8 or more headings of one kind, a sentence that at least half of them have (only the name changed, 40 letters or more) is written once with the headings that have it or the few that do not, and left out of the passages. So the one line in which a heading differs finds room. Published work on dropping near copies (arXiv 2604.24334) warns that variants with news in them get lost, so nothing is dropped: figures that differ stay, and the headings are named. Not used when it would take over 40% of the room, nor for the heading the question names.
- `column()`: the unit below which a figure stands against the unit asked for (คน, บาท, หลัง). The row of totals and any line of code need no "closer sentence" test. `by_rate()`: a cell below บาทต่อวัน counts as a rate. นับ...ด้วย is a sum.
- `far()`: the other line must share a content word that the quoted line lacks. Short words (หมา) count, and no longer match inside เหมาะ.
- `ends()` gives the columns a most or least can mean: a doubt only when the answer names the first of none of them. ราคาดีสุด is the cheapest, ชม. is a time. `losses()` adds the rows below 0 that an answer leaves out. A ranking by a column the question does not speak of doubts nothing when the answer rests on a row.
- A small document in none of whose words is asked goes whole (it was NO DATA). No total for a price per unit.
- Measured, before and after: true answers with true quotes over the five known sets doubted 14 -> 8 of 128; own papers in `ชุดซ้อม/last.py` 22 -> 35 of 36; stand-in guesses caught 552 -> 542 of 891, right ones doubted 4 -> 2 of 476.
- Known: a bare "ได้" with a true quote from another subject still passes.

### Four small causes after it (26 Dec)

- **A good price** (`proof.good`): the highest for one who sells (ขาย, รับซื้อ, ให้เช่า, a column ราคารับซื้อ), the lowest for one who buys or pays (ซื้อ, เช่า, จ่าย, a column ค่า...). When neither shows, or both do, code says nothing and doubts nothing. A column ราคาขาย alone tells neither.
- **`working()`**: an unused figure of quite another unit than the result no longer blocks (5 กิโลเมตร beside รอบละ 30 บาท). One of the same unit, without a unit, or a multiple still does, and so do two counts that fit one rate (a limit, a least).
- **`units()`**: one spelling for กก./กิโล/โล, ชม., กม., ตร.ม., ซม., มล. Nothing is converted: กรัม against กิโลกรัม stays doubted.
- **`differing()` in paper.py**: up to 8 headings without the sentence written once are named with their own words, 160 letters each. More than 8 are only named. That line is never shown as the closer passage.
- **Ties in a long document** (`facts()`): "the least in X: …" and "…; low to high: …" are read like the short line of both ends, so an answer that names one of several tied rows gets the others added. Not when the list stops before another value (`...`, `44 more`) or the table was cut to some rows. `in_thai()` shows such a quote in Thai.
- Known: when more rows tie than the ranking shows (14 at 10 baht), nothing is added; only the AI is told how many.
- **FROZEN here for the last round with a real AI.** Only a wrong answer in that round is a reason to change the code of step 4.

## Step 4 closed: round six (26 Dec, 4792720, version 1.7, not released)
36 questions unseen by the coder, every answer read by eye by the coordinator. Passed: SEA-LION 36 right (3 of them doubted), no silent wrong.

| | right (doubted) | wrong, warned | silent wrong | no answer | tokens | median seconds |
|---|---|---|---|---|---|---|
| SEA-LION v5 27B | 36 (3) | 0 | 0 | 0 | 68,373 | 3.3 |
| Gemini 3.5 Flash-Lite | 34 (4) | 2 | 0 | 0 | 85,201 | 1.3 |
| Typhoon 2.5 30B | 31 (9) | 2 | 1 | 2 | 86,245 | 12.5 |

Whole files: 206,252 by our estimate; the services count their own.

Left for step 6 (checking answers):
- Doubts on right answers, 16 of 101. The most in a table on another page than its heading ("คนละหัวข้อกับที่ถาม", all three AIs); วันจันทร์ไปได้ไหม against หยุดวันจันทร์; "2 รอบ" is not matched with ครั้งละ; a count of the list beside a right "ไม่พบ".
- An answer to half of the question (the deposit without the hire) passes when the quote is true.
- Quotes of other lines of code still show English (total, most, least, all 8 rows for), and 08.30 is shown as 8.3.

For step 5: a document of 1,600 tokens costs as much as the whole file or more (18,252 to 24,792 against 19,404 over its questions).

## Step 5: long documents (26 Dec, version 1.8, not released)
Everything here was measured on made-up documents that we know. No real AI was asked.
- **Finding the place.** `choose()` also reads the wider headings (`ABOVE`), and in a document of more than `MANY` passages prefers what stands below a heading the question names (`called()`, `NAMED`). A passage that holds the kind of thing asked for (a length of time, a price, a place, a person: `ANSWERS`) weighs 1.3 times as much.
- **Everyday words.** Lists of word pairs do not carry over to topics nobody looked at: 100 more pairs written from general knowledge left the topics held aside at 48 of 59 without `ANSWERS` and at 52 of 59 with it, and made the other set slightly worse. Taken out. An AI knows the words, so it says them: after ` // ` in the request of the skill (`ask.hinted`), and for another AI in one small request that holds only the question (`wrap.likely`, about 150 tokens, long documents only). They count half and are no part of the question. Held aside: 59 of 59, with words written by the coder from the questions alone, so a real AI may do worse.
- Right passage in the first five, 337 questions over all our made-up documents joined (186,349 tokens): 84 -> 94% when the question names the chapter, 78% when it doesn't (many of these documents answer the same question).
- **The second search** (`wrap.again`) offered the first 80 headings of a book. It now offers those above the closest passages.
- **Meaning without a download**: letter groups that keep company inside the document itself (from the closest passages, and by how often they occur together). 49 to 51 of 59 against 52, no gain on the joined set. Left out. A model that must be downloaded was not tried.
- **Memory** (`kept.py`): the parts of a Word or PDF file that took a second or more to read, by the sha256 of the file and of the reading code. 519 pages of PDF: 43 s and 177 MB, then 1.3 s and 136 MB. 102 pages: 7.4 s, then 0.35 s. Word, 519 pages of text: 1.6 s each time.
- **Short files**: `may_need()` leaves out what code worked out from a table when the question asks for no figure or choice and names nothing of the table. The rows are always sent. The waste report: 27,071 -> 24,836 tokens over 12 questions by our estimate.
- `tests/ranked.py thai-saver FILE QUESTION [N] [--json]` prints the closest passages, for measuring.

### Four faults found by a review of 1.7 (26 Dec), fixed before 1.8
- **Head and foot of the pages.** word.py read neither, without a word. Now `Reader.margins()`: default, first and even ones of every section, each text once, page number fields out, as one passage each ("หัวกระดาษ", "ท้ายกระดาษ") after all others, in no heading list, at 0.7 of their score. One that the file has but no page shows is named in a WARNING. PDF had the same fault: `margins()` found the repeated lines and `from_pdf()` dropped them; `same_line()` keeps each once and takes out the number that goes up with the pages.
- **One block larger than a piece.** `thai.cut()`: after a line, a sentence, a space, a cell, else between letters, never inside a number or a Thai letter with its marks; the parts joined are the text. Used by job.pieces, by paper.Build.para for a paragraph over `HUGE` letters (a question on such a file sent 108,000 tokens) and by ask.load_text, which cut every 1,200 letters, also inside numbers.
- **Pace** (`api.Pace`): one for each address, shared by all threads. From `gap` of the list: as many as fit a minute may go in a row, the next waits. Retry-After is kept by all. An unknown service's pace is learnt from the first refusal after five or more requests. A job waits up to 90 s of refusals, then takes it for a quota of the day. A single question is never held back by it. `NO TIME` before anything is sent when a job can't fit 560 s.
- **JSON** (`reader.json_of`): the whole text first (a list, one object, lists of records under names, up to four deep), then a record a line, then objects one after another. What stands beside the records is shown as lines above the table, long values are named as LEFT OUT. A broken line is named. A .json file that is not JSON is read as text, with a WARNING. Before, a broken .jsonl could be taken for a table cut at its colons.
- Tests: tests/jobs.py (98) and papers.py (389).
- **A thing asked for by its number** (ห้องประชุมหมายเลข 17): letters are compared in threes, so a number of two digits after a space weighed nothing. `named_numbers()` tells a number that names a thing from one that counts, measures or dates (by the words before and after it); `holds_number()` looks for it as a whole number (17 is not 170, 1.7, 1/17 or B17; Thai digits too), first behind the same word, else as any name. `missing_number()` says when a document that numbers such things has no such number. Numeric search work separates values with units from names in the same way. Known: a plain number with no naming word before it, such as a price typed without บาท, is taken for a name when no word in front says otherwise. tests/numbered.py (59).

### A value that was the sum of the prices (26 Dec, in 1.7 and in 788d22f), fixed for 1.8

A table with สินค้า, ราคา, จำนวน and "มูลค่าสต็อกรวมเท่าไร" gave the sum of the unit prices. The same happened to cost, profit and sales, and to every heading but คงเหลือ and สต็อก. `worth.py` now decides what such a question multiplies:

- **Quantity:** stock columns for stock, sold columns for sales and profit, else the one column that says "how many" and nothing more (จำนวน, ชิ้น, Qty, Units). Two that could be it are named and asked about, unless the question names one. จำนวนต่อกล่อง, จำนวนลูกค้า and จุดสั่งซื้อ are never taken.
- **Nothing to multiply by:** NOT CALCULATED with what is missing, and the bare sum of the prices is left out. "รวมทั้งหมดกี่บาท" on a list of what was paid still adds the column, with a CHECK line.
- **A column that is the money of the row** (รวมเงิน, มูลค่า, Amount) is added up. So is ต้นทุน beside ยอดขาย, or in a table by month, branch or project: it is the cost of the whole row. กำไร there is ยอดขาย less ต้นทุน.
- **Units:** ราคาต่อกก. goes with the column in กก.; a price for a box and a count of pieces are not multiplied. ราคารวม and น้ำหนักรวม add the column and tell price or weight times quantity beside it. A ส่วนลด column is told as not taken off.
- **Tables in documents:** the figures worked out for each column give price times quantity in place of the sum of the prices.

Tests: `tests/questions_value.py` (239, 177 of the first 206 failed before the change) and 6 in `papers.py`. Comparing the answers to 109 document questions before and after caught a fault the tests had passed: the cost of a month was multiplied by the pieces sold. Not done: a value question about a table in a long document whose text has no word of the question still ends in NO DATA.

### A number behind หน้า or ข้อ that was no place (26 Dec, in 1.7, found by the user's report), fixed for 1.8

`proof.py` took references such as หน้า 12 and ข้อ 4 out before it compared figures, with a bare pattern written twice. Thai has no space between words, so it also took 60 out of ล่วงหน้า 60 วัน, and a wrong number passed. `paper.asked_place()` had the same fault in questions: จองล่วงหน้า 60 วัน was read as page 60.

`refs.py` is now the one place that tells them apart. As in cutting Thai text into words, the longest word wins: Thai letters in front that are not a word leading to a place (ตาม, ใน, ดู, จาก ...) make another word of it. A unit behind the number (วัน, บาท, คน) makes it a figure. When neither tells, it is a figure and gets checked. To allow a new word in front, add it to `LEAD`; do not write the pattern anywhere else.

Tests: `tests/refs.py`, 312 and 147 held aside; with the old pattern only 20 of the first 198 wrong figures raised a doubt. The 481 recorded answers of rounds one to six come out the same (68 of 431 right ones doubted, 20 of 50 wrong ones), so none of them had this fault, and the guessing exam is unchanged (542 of 891, 4 of 476). Not told apart: a reference behind a word that is not in `LEAD` gets one doubt too many.

### Totals of wages, rent and expenses (26 Dec), fixed for 1.8

17 questions of the review found 5 more totals that were wrong or missing, so `tests/grid.py` now sets 32 common tables against 12 ways to ask for a total and the spoken ones, and judges each pair by code: right, refused, left to the AI, or silent wrong. A second set of 16 tables (`--more`) was written after the code, before looking at it: 20 of the 276 shown pairs were still silent wrong then, which led to the rule for any rate and to `unsure()`.

| | pairs | 788d22f: silent wrong | now: silent wrong | now: right |
|---|---|---|---|---|
| common tables | 948 | 318 | 0 | 946 |
| later tables | 413 | 140 | 0 | 376 |

Boxes, pieces in a box, price of a piece: `worth.chain` multiplies the count, the column that ties the two units, and the price; without such a column, or with a bare ราคา, it refuses. `worth.pieces` does the same for มีของรวมกี่ชิ้น. A rate over time (ขายต่อเดือน) ties no counts together. The first version took ขายต่อเดือน for such a column and refused 12 right stock values; comparing every old answer with the new one showed it.

In `worth.py`:
- `by_name()` adds up the columns the question names, by their heading or another word for it (`NOUNS`); two of them are also added together. A column that is the same in every row counts too.
- A rate (ค่าแรงต่อวัน, ราคาไร่ละ, Rate per hour, also units nobody listed: ต่อคาบ) is multiplied by the column that counts its unit; without one the figure is refused. A monthly rate with no count of months is added up and told as one month's.
- `unsure()`: a question for a total that names no column gets a CHECK line with the totals, and no bare sum of a rate.
- กำไร with a cost of the whole row (ต้นทุนรวม) is ยอดขาย less that cost.
- `thai.py`: a month written ม.ค. stood in รวมค่า (มค), so "รวมค่าไฟเท่าไร" added up January only. A word shortened with dots now counts only where it stands alone or has its dots.

One old check changed on purpose: "จำนวนรวมเท่าไหร่ ขายรวมเท่าไหร่" used to expect the sum of the unit prices.

## What the first round on real Claude showed (1.8 code, 79 runs)

`scripts/said.py` turns a question as people say it into one the code already answers, and returns nothing when the file does not make the meaning certain: two groups compared, a figure for every month, a share of the whole, the average of a sale, what is below the reorder point, what has run out, the most days, a column left out (ไม่รวมโอที), what is left of a budget or a debt. `tests/questions_said.py` holds the questions, on three sets of tables; 16 of the last 20 were right at first sight, one of the four faults was silent (จังหวัดไหนขายได้เท่าไร added up bare prices).

- What is left out ends at a space, unless the next word is of the same column or stands beside it in a name. ไม่นับที่ยกเลิก ผัดไทย... keeps the dish; the same at the end of a question is refused as not clear.
- `sum "ราคา"` by command gives the money too when a quantity stands beside the price.
- `FILE // question` is read as the question. 16 of 25 Haiku runs wrote it so, each costing one more step.
- A title with no text of its own is part of the document.
- Two tables that fit a question alike were chosen by their address in memory, so that the same question could send another part. Now the closer one, then the first.

`scripts/guard.py` looks at every table answer last, by the columns and not by the words. A price beside a quantity never goes out as a bare total, average, group or order without a CHECK line that gives the money or its formula. A word that leaves something out (ไม่, ยกเว้น, นอกจาก, ตัด...ออก, หัก) gives NOT APPLIED when no row was left out. On 23 wordings nobody had tuned for, silent wrong answers went from 4 to 0; 42 usual jobs cost 2% more tokens for it. New wordings are not to be answered by more rules in `said.py`.

## 2.0 as the main version, 1 Jan 2027

The owner chose 2.0 as the main version. It holds the four mends and the unit fix described below, and takes the place of `demo-2.0-beta`, whose file (commit 67d8746) was never replaced. On 36 made-up questions to two live models it was right 58 times of 72 against 55 for 1.7, doubted 7 right answers against 17, and used 22 to 36% more tokens. Limits of the unit fix left as they are: นับเป็น, หน่วยบรรจุ, ชนิดหน่วย and บรรจุภัณฑ์ are not seen as unit columns, and units are not converted. The pictures in `docs/images` are of that round.

## One round of fixes, 30 Dec 2026 (branch claude/v2-fix-four, from 2a8e5a0)

Four faults of the code review, measured on the 150 recorded answers of the small round of 29 Dec (no AI was asked):

- **Short names** (`thai.Alone`): a row named ก, ยอด or เดือน is taken only where the name stands as a word of its own. 912 made-up questions: 40 totals did not come from all rows before; now 18, of which 16 are a row named "รวม" (a total row by its name) and 2 a question for a column the file does not name so.
- **Shown sums** (`sums.py`): the working in an answer is done again; a figure passes when the working holds and starts from figures of the document or the question. Right answers doubted 36 -> 24.
- **Joined quotes** (`proof.parted`): a quote of several real sentences below one heading counts as those sentences. 24 -> 15 of 101. 218 invented endings, words and figures put into such quotes: all still doubted.
- **Tokens** (`api.MEASURED`, `wrap.beside`): counted as Typhoon, SEA-LION and Gemini counted 577 requests, never below them. The second look never puts out lines found first (10 questions lost some before).

What it cost: three of the 26 right doubts are gone (one wrong answer, two half right), because the reason given for them had been one of these faults. 14 answers now go on to the YES or NO request that they never had in the recording, so 15 is a figure without that request. The last request holds about a quarter more tokens for Typhoon and SEA-LION. What this does to the answers is not known without asking them.

## One round on the structure of files, 31 Dec 2026 (branch claude/v2-structure, from 4ee2b9c)

One principle: a structure read for certain is calculated by code; one that is not goes to the AI as it stands, and the answer says so. No rule here looks for a sentence. Similar work read about (titles only): Pytheas (VLDB 2020) and header trees (Chen and Cafarella, VLDB 2013).

- **Headings** (`heads.py`): the rows of a heading are told from the rows of data by what stands in them, and several are joined ("ไตรมาส 2 · จริง"). Days side by side, tables divided by empty rows, monthly sheets chosen by the month asked. A heading that cannot be read sends the table raw: no column name is ever made up. 1,500 made-up tables: none with a wrong name.
- **Who works it out** (`wrap.left_to_ai`): the ban on the AI's own arithmetic stays wherever code calculated. A short text or a raw table sent whole may be worked out, with the working shown, and code does the working again.
- **Row and column** (`placed.other_cell`): a figure from another row or column of the table is doubted, though it is in the file.
- **Item numbers** (`items.py`): "ข้อ 1" is found by the run of the numbers over the whole file: the items are the run that leaves only runs from 1 (options) between its numbers. Several sets give every place, and the reader is told. 300 made-up exams with 0 to 5 options and lost lines: a single place was always the right one.

Measured without any AI: 15 of 101 right answers of the saved round still doubted (as before), none newly; two of 4,634 table outputs and one command (with its twin for another AI) gained one line (a small text file now says that it is whole).

Limits: tables side by side go raw. "ทั้งสาขา" in "OT รวมทั้งสาขา" is still read as a name nobody has (old). A PDF whose items are pictures, or whose running number was dropped as a page header, has no run of numbers and is searched by words as before. Options written on one line are read only when they go on from the first (1. 2.). More than 12 places for one number: searched by words as before. The formats were made up here; real files decide.

## Four faults of that round mended, 31 Dec 2026 (branch claude/v2-structure-2, from 93cdd41)

Before the first change every output of 93cdd41 was kept: 4,039 from the questions of 14 test files and 4,634 of tests/same.py. After each of the four fixes, each a commit of its own, all were compared: none changed.

- **Answers at the end of an exam** (`items.answers`): 12. 1, 12) 1, (12) 1, one below the other, several on a line or in columns come with the item, also when the options use the same mark.
- **Title lines** (`heads.blocks`): lines of one cell above the first table belong to it, however many. A small table of two columns above it stays a table.
- **Sheets called Jan or ม.ค. without a year** (`lookup.in_time`): they stand for that month in every year in question. A month that two sheets have in two years sends both.
- **A name behind // that stands in a raw table** (`ask.in_raw`): its rows are sent in place of "is not in the file". A name that stands nowhere is still told.

Limits: an answer key that is a table of its own (ข้อ | เฉลย) is not joined to the item. A sheet name counts as a month without a year only when it is nothing but the month. Old and not touched: the sum of a row whose headings are the days 1 to 30 gives the first four columns only; "OT รวมทั้งสาขา".

## Totals of different units kept apart, 1 Jan 2027 (branch claude/v2-units, from 45856fa)

12 ชิ้น and 5 ลิตร in one column gave "total 17" with no warning, in 1.7 as in 2.0. SAP's list tables show a total for each unit in the same case ("a total appears for each unit", help.sap.com); so does this code now (`units.py`).

- When the rows that are left hold more than one unit in a unit column (หน่วย, หน่วยนับ, ลักษณนาม, unit, UOM), a quantity gets a total, an average, a highest and a share for each unit, also inside every group and between two sides, and a line UNITS DIFFER. It still answers.
- Money adds up as ever: a price times a quantity, a column of money, and a column with a measure of its own (น้ำหนัก (กก.), จำนวนวัน).
- It goes by headings and by the cells of the rows left after filtering. No word of the question decides it. Spellings of one unit (กก., KG, กิโลกรัม) are one.

What it could have broken, each with a test in `tests/units.py` (1,234, of which 45856fa passed about a fifth): money, rows of one unit, one item, blanks beside one unit, departments under a heading หน่วย, months side by side, averages for each month, two sides with a unit each, a table in a Word file. Every table there is asked as csv, tsv and xlsx, turned around, and with a report's lines on top. All 4,160 kept outputs and the 4,634 of `tests/same.py` are the same; the saved real answers stay at 15 of 101 doubted. No real AI was asked.

Cost: only mixed tables grow. 24 questions on four mixed files: 2,447 -> 6,190 tokens, most of it where eight units stand in each of fifteen groups (307 -> 1,360).

Limits: units are not converted (g and kg, ตัน and กก. stay apart). A unit column whose heading has no หน่วย or unit in it (นับเป็น, an empty heading), whose words are not all known units (ปี๊บ), or that stands beside a second one (หน่วยซื้อ and หน่วยขาย) is not seen: one total as before, with no warning. Under หน่วย or unit at least one cell has to be a known unit. The unit belongs to every quantity column of the row. A heading that says only รวม, ยอดขาย or total is money when a price or a quantity stands beside it. A quantity in the first column is still taken for a name (old). Units written inside the cells (12 ชิ้น) were kept apart before, and with slots are still refused (old). The highest of single rows is compared by its number, each with its unit beside it.

Checked again the same day: หน่วยขาย, หน่วย/Unit, หน่วยนับสินค้า and a column of บาท beside หน่วยนับ still gave 17 with no warning. A longer heading now counts as a unit column when every cell is a known unit and no plainer heading is there; a column of nothing but บาท is no second unit column.
