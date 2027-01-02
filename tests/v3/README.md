# The locked exam of steps 0 to 2

`locked.sha256` was committed before any change of the code. The questions are made up (282) and public small tables (90), kept outside this repository.
Opened once, with the code of commit "A small table goes whole":

| 282 questions, tables | before | after |
|---|---|---|
| silently wrong | 80 | 4 |
| right | 194 | 242 |
| told that it was not worked out, or a warning | 8 | 36 |
| right, with a needless warning | 0 | 8 |

The four left: "ที่หาย", of a table that has no such word. "หาย" is read as the everyday word "หา" and a letter. Not mended, so that the exam stays an exam.

The 83 of the 90 public tables with up to 40 rows, input tokens by two estimates, not counted by a service: 6 and 11 % more than the raw file, 40 % fewer than before. The aim, no more than the raw file, is not met here; on the 35 tables used in development it was +2 and -1 %.
The table itself is shorter than the file. The rest is the order to the AI (about 22 tokens a question more than a bare question) and the lines that say what code did not work out (about 19).
No AI has been asked with these packs yet.

# The second locked exam: totals that were wrong without a word

`locked2.sha256` was committed before the code was changed (copied sheets, several currencies, `200-`, counts of different ones, the row of the highest). 112 made-up questions, each asked alone and with slots, kept outside this repository. Opened once, with the code of commit "Copied sheets, several currencies, 200- ...":

| 224 answers | before | after |
|---|---|---|
| silently wrong | 90 | 0 |
| right | 86 | 180 |
| told, or a warning | 15 | 23 |
| told, and nothing was wrong | 1 | 1 |
| the table itself, for the AI to read | 32 | 20 |

With slots: 44 right before, 104 after, 8 told (`200-` among `200`: not read, and told). Tokens of the answers, by estimate: 101,824 before, 108,129 after.
The questions that were used while the code was written (240, 282 and 3,088 of SQUALL): none that was right is wrong now. tests/silent.py holds small cases of the same kinds.

# The third locked exam: what tables could not do, or lost to others

`locked3.sha256` was committed before the code was changed. 114 made-up questions, each asked alone and with slots, kept outside this repository. Before: with slots 48 right, 66 told that it can't be worked out, none silent; alone 38 right, 27 silently wrong.

The closed list of this round. What is not on it waits for the next one, and a change that makes a right answer wrong is taken out:

| | Change | Passes when |
|---|---|---|
| 1 | A first column of numbers (a year, a rank) and places written 1st, 2nd can be compared, never added up | more of the 3,088 SQUALL questions right, no more silent |
| 2 | The middle value (มัธยฐาน, median), also for each group | the exam |
| 3 | A figure from two tables that share one column, where every code stands once in the second table; else refused | the exam; a code twice, or without a row, is never silent |
| 4 | Without slots: "ตั้งแต่วันที่ 5 ถึง 20", two columns to group by, one column times another | none of the 27 silent |
| 5 | A file of 300,000 rows | 10 seconds or less, the same answers |
| 6 | The orders of SKILL.md that come again with every question | at least 40 % fewer tokens, no order lost |
