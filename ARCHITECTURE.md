# How the code is laid out

A question goes down the layers and its answer comes back up. A file may use the files of its own layer and of the layers below it, never one above. `tests/layers.py` checks this at every push.

| | Layer | Files in `thai-saver/scripts/` |
|---|---|---|
| 1 | Words and numbers | `words.py` lists of Thai words that two or more files share. `figures.py` Thai digits, a cell as a number, how a figure is written, counting tokens. `sums.py` the sums an answer shows, done again |
| 2 | Reading files | `heads.py` which rows of a sheet are its heading (one or several), days side by side, and why a heading cannot be read. `reader.py` csv, Excel, json, text. `office.py` .ods, old .xls, .pptx, and web pages saved as .xls. `pdf.py`, `word.py` the letters and tables of a page. `markup.py` books (.epub) and subtitles, and a tree of a page that writes itself again letter for letter. `build.py` makes them passages with headings and pages. `marks.py` what "-" or an empty cell means. `kept.py` remembers a file already read. `thai.py` cutting text, names in a question, and whether a short name stands there as a word of its own |
| 3 | The words of a question | `dates.py` periods. `query.py` ranges, limits, counting words. `refs.py` "page 3", "clause 5.2". `items.py` which "1." is item 1 and which an option under it, by the run of the numbers. `spell.py` misspelled names |
| 4 | Calculating | `table.py` a table, its groups and formulas. `worth.py` price times quantity, rates, units. `units.py` the column that says in which unit a quantity is: a total for each unit, none across them. `again.py` kinds of rows that tell the same things twice, found by their sums |
| 5 | What a question wants | `files.py` which file. `joins.py` several files as one table, and why they may not be added up. `said.py` everyday ways to ask, turned into ones the code answers. `slots.py` what the calling AI wrote behind ขอ= เฉพาะ= ไม่นับ= แยก= เทียบ=, matched with the file. `heard.py` the rows that the question itself means when it comes with slots, and its words that nobody could read. `lookup.py` rows and figures for a table. `paper.py` passages for a document. `guard.py` the last look at a table's figures: nothing uncertain leaves unmarked |
| 6 | Checking an answer | `proof.py` figures, quotes, conditions of what an AI wrote. `placed.py` whether each figure stands at its own name, column and unit. `origin.py` the sheet and rows an answer stands in. `turned.py` whether an answer turns its own quote around: must for need not, at least for at most. `translated.py` a translation against its source, off unless `THAI_SAVER_CHECK_TRANSLATION=1`; parts of it from OpenNative (MIT, `LICENSE-OpenNative.txt`) |
| 7 | Jobs over a whole file | `job.py` in pieces, `book.py` a whole text translated line by line: numbered lines, names, what is kept for the next run, `slips.py` what may be wrong in it, `shaped.py` the same for a book, a Word file or subtitles, so that the result is that kind of file with its formatting, `paged.py` the same for a PDF, on its own pages, `typeset.py` Thai words set into lines and written into a PDF with the font in `font/`, `rows.py` row by row |
| 8 | The way in | `ask.py` for Claude Code, `agent.py` for other agent programs (it asks no second AI, and puts the skill in their folder), `wrap.py` for an AI service, or a text to paste into a chat |
| | Services, beside the layers | `api.py`, `claude.py`. They know nothing of the rest. Only layers 7 and 8 call them |

## Where a new piece goes

- **Another slot, or another word for what a slot asks**: `slots.py`, with a question in `tests/slots.py`. A word that fits no heading or value for certain is told, never guessed. Slots work on tables only; without them the file is not used. The rows are always those that the question (`heard.py`) and the slots both mean: a slot never makes a question wider. Tests for the two together: `tests/slots_question.py` and `tests/slots_random.py`.
- **A new way people ask for the same thing**: not a new rule. See the line above. `said.py` only shrinks from here.
- **A new check of an answer**: `proof.py`. **One retry that tells the AI what looked wrong**: `wrap.py`.
- **A question over several files**: `joins.py`, for tables. It has three conditions (one kind, no row twice, all told), found in the files and never in the words of the question. A case that gets past them goes into the README as a limit, not into a fourth condition. Several documents: not there yet.
- **Checking a translation**: a file of its own in layer 6, called by `job.py` only when switched on. What code can see line by line (a line, a number, a link that is gone) is always looked at, in `book.py`. For a translation into Thai `slips.py` also fixes the names before the first piece, sees words that are no Thai words, and has the AI read its own translation again beside the source in very short portions: it names the wrong clause and the right one, and code puts it in only when nothing that code can see gets worse. The order "ไม่ต้องตรวจทาน" turns the reading off.
- **A translated file that keeps its shape**: `shaped.py`. Each paragraph is one line for `book.py`; what is no writing inside it goes as a short mark, `<a>so</a>` or `<a/>`. A mark that is lost is asked for once more, then told, and never breaks the file. A new kind of file is a class there with `read`, `all` and `save`; `tests/shape.py` makes its files itself. The page `docs/translate.html` does not have this.
- **A translated PDF**: `paged.py` takes the words of a paragraph out of the commands that draw the page and sets the translation in their place; pictures, lines and everything else are left as the file draws them. A formula goes along as one mark, in its own font. After that every page is read again: if anything else on it moved, the old page is used. What could not be set stays in the original language, is told with its page, and is in the .md file beside the PDF. No library is needed. `tests/font_table.py` makes the table of the font again (it alone needs fonttools and uharfbuzz); `tests/paged.py` makes its files itself.
- **Translating by hand in any chat**: `docs/translate.html`, one page. It cuts, asks and reads as `book.py` does; change both together, `tests/book.py` compares them (with node). The page does not have what `slips.py` does. A PDF is read by the skill's own files, carried in `docs/translate-pdf.json` and run in the browser by Pyodide: after a change to one of them run `python3 tests/page_reader.py thai-saver --write`.
- **A new kind of file, or scans**: a reader in layer 2 that gives the same rows or passages as the others.
- **A new AI service**: a line in the list in `api.py`.
- **Another agent program**: nothing, when it reads `.agents/skills`. Gemini CLI also gets a command, `COMMAND-gemini.toml`, by which the code runs before the AI is asked. What it is told stands in `SKILL-other-agents.md`; `SKILL.md` is for Claude Code only.

## What does not belong

- A list of words copied into a second file. Move it to `words.py`, under a name for its meaning, with one line on who uses it. Lists that only look alike stay apart, each where it is used.
- An import that goes up, or inside a function to hide a circle. The three late imports named in `tests/layers.py` are there for start time only.
- A call to a service from layers 1 to 6.
- A figure without its source, or a doubt without a line that says so.
- A package to install, or a layer nobody uses yet.

## Changing code without changing answers

`python tests/same.py --base thai-saver` compares every question of the tests with the commit in `tests/same_base.txt`, byte for byte. Moving code: not one may differ. Mending a fault: a failing test first, then look at every answer that changed. When a change is meant, put the new commit in that file.
