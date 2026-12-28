# thai saver: Selective and Checked Context for Thai Documents and Tables

**Technical White Paper, version 2.0**

December 28, 2026

Author: Bunnawich

> **Status.** "2.0" is the version of this paper, not of the software. The public software release is thai saver Demo 1.7. Version 2.0-dev is under development and has not been released. The planned large test with live AI models and the test on real documents have not been run. All project documents used here were invented for testing; the only outside texts are two public question sets.

## Abstract

Thai text costs more tokens than the same text in English. On the 48 parallel articles of XQuAD [1], Thai needs 1.94 times as many tokens with OpenAI's o200k tokenizer and 4.26 times as many with the older cl100k. thai saver reduces this cost by letting ordinary code read a file first. The code calculates a figure from a table, or picks the passages of a document that a question needs, and only that is sent to the AI.

This paper puts the project's designs, theories and results in one place, including the ones that failed. In the newest test, a sealed exam of 240 answerable questions over 11 invented Thai documents, the text sent contained all the needed evidence for 239 questions when the question came with hint words, and for 236 without them. No AI was called, so this shows that the evidence was sent, not that an answer was right. The average input fell by 61%, but the whole saving came from one document of 18,157 tokens. For each of the ten documents under 3,500 tokens, the selector sent 21 to 33% *more* than the bare file.

In older rounds with live models, the best of three services answered 36 of 36 document questions correctly, and the other two 34 and 31. We also analyze two further ideas, short evidence codes with a checker and sending low-risk text as images. Neither has yet shown a saving that we would rely on.

## 1. The problem

Three problems meet when people use an AI with Thai files.

1. **Cost.** Tokenizers split Thai into more pieces. Petrov et al. [2] report differences between languages of up to 15 times for the same text. Our own count on XQuAD is in Table 1.
2. **Attention.** Models use information less reliably when it stands in the middle of a long input [3].
3. **Silent errors.** If a tool removes text to save tokens and removes the wrong part, the AI can give a confident wrong answer, and the reader has no sign that anything is missing.

**Table 1. Tokens for the same 48 XQuAD articles in Thai and English**

| Tokenizer | Thai | English | Ratio | Range per article |
|---|---:|---:|---:|---:|
| o200k | 75,352 | 38,742 | 1.94 | 1.45 to 2.36 |
| cl100k | 166,568 | 39,086 | 4.26 | 3.09 to 5.31 |

The third problem shapes the project. Its first rule is that a correct answer comes before a small bill: a change that saves tokens but causes a silent error is a failure.

## 2. How to read the results

Four kinds of evidence appear in this paper. They answer different questions and must not be mixed.

| Label | Meaning | What it cannot show |
|---|---|---|
| **[Code]** | Measured on the text that code sends. No AI was called | That an AI answers correctly |
| **[Live]** | Measured with a live AI model | How the current code does, because these rounds used earlier commits |
| **[Formula]** | Token counts put into a price formula | A real bill |
| **[Proved]** | Follows by mathematics from stated assumptions | That the assumptions hold in practice |

Three terms are used throughout.

- **Complete:** every passage needed for the answer is in the text sent.
- **Silent miss:** something needed is missing and the output carries no warning.
- **False warning:** the text sent is complete, but the output warns anyway.

"Tokens" means o200k tokens unless stated otherwise. No figure counts Claude's own tokenizer except those that Claude Code itself reported (Section 6.5). Intervals are 95% Wilson intervals. They treat questions as independent, which they are not, since many share a document. The true uncertainty is wider.

Every figure is traced to its source, commit and evidence type in [figure-provenance.md](figure-provenance.md).

## 3. Design

![Figure 1. The path of a question. Blue steps are ordinary code; the orange step is the AI.](figures/fig1-pipeline.png)

**Figure 1.** The path of a question. Blue steps are ordinary code; the orange step is the AI.

The software is a set of Python files with no required package. Eight layers each use only the layers below: words and numbers, reading files, the words of a question, calculating, what a question wants, checking an answer, whole-file jobs, and the way in. A test enforces the order at every push (`ARCHITECTURE.md`, `tests/layers.py`).

**Tables.** Code computes the figure and sends the result, with the rows it used. The AI does not add up numbers. In version 2.0-dev the calling AI can also state what it understood in short slots (what to sum, which rows to keep, which to leave out, how to group). A slot can narrow a question but never widen it.

**Documents.** Thai is written without spaces between words, so passages are scored by groups of three and four letters, not by words. The calling AI may add a few hint words that the document is likely to use. A document of up to about 4,000 tokens goes whole. From a longer one, the closest passages go, about 3,200 to 4,500 tokens in our tests, in the order of the document.

**Warnings.** Lines in capitals tell the AI what is uncertain: `CHECK`, `NO DATA`, `NOT APPLIED`, `INCOMPLETE` and others.

**Checking.** When a service other than Claude answers a question about a document, it must copy the words that its answer rests on. Code looks for these words, and for the figures of the answer, in the text that was sent. If they do not match, the answer starts with a doubt and points to the place to read.

**Evidence codes.** The ThaiSaver Protocol, described in versions 1.0 to 1.2 of this paper, is a separate design by the same project. It gives each evidence line a short code such as `[E1]`, asks for short answers that cite codes, and checks the numbers of each clause against the cited line. The current plan is to merge its checking into thai saver. This has not been done.

## 4. Theory

### 4.1 Completeness and silent error

Let $E$ be the set of passages needed for an answer and $S$ the set sent. Evidence is complete when $E \subseteq S$. Let $m$ be the rate of incomplete evidence, $d$ the share of those misses that carry a warning, and $P_c$ the chance of an unwarned wrong answer with complete evidence. Then

$$P_{\text{silent}} \le m(1-d) + P_c \qquad (1)$$

The selector controls only the first term. The second must be measured with a live model. This is why a completeness score is not an accuracy score. Joren et al. [4] study the same distinction and find that larger models often answer wrongly instead of abstaining when context is insufficient. **[Proved]**

### 4.2 When selecting is worth it

Let $T$ be the size of the document, $B$ the size of the selection, and $a$ the rate at which a warning leads to sending the whole document as well. The average input is $B + a T$, so selection costs less than the whole file only if

$$T > T_0 = \frac{B}{1-a} \qquad (2)$$

**[Proved]** With the newest results on long documents, $B$ is 3,227 to 4,495 tokens and $a$ is 0 to 4%, which puts $T_0$ at roughly 3,200 to 4,700 tokens. Below that size, selection cannot pay for itself in tokens. Sending a short document whole is then a choice for completeness.

If a wrong answer costs $H$ tokens and sending the whole document removes $\Delta m$ of the misses, the whole document is worth sending even above $T_0$ when

$$H > \frac{T-B}{\Delta m} \qquad (3)$$

### 4.3 What a test of a given size can show

If $n$ independent trials show no failure, the 95% upper bound of the failure rate is

$$p_{\text{up}} = 1 - 0.05^{1/n} \approx \frac{3}{n} \qquad (4)$$

Zero failures in 24 trials still allow a true rate of 11.7%, in 60 trials 4.9%, and in 299 trials 1.0%. **[Proved]** To claim with 95% confidence that a new value exceeds the largest of $n$ calibration values at most 10% of the time, at least 29 values are needed; for 5%, 59 are needed. The method is standard in distribution-free statistics [5].

### 4.4 Sending text as images

Some providers price an image by its area. Claude, for example, charges one token per 28 × 28 pixel patch [6]. Dense Thai text can then be cheaper as a picture. The project's theory of risk-bounded context rendering (RBCR) asks when to leave text out, send it as text, or send it as an image.

Let $T$ be the text tokens of a part, $V$ its image tokens, $A$ the text attached beside the image, $D$ the length of the answer from text, $r$ the factor by which the answer grows when read from an image, and $w$ the price of an output token relative to an input token. The image is cheaper exactly when

$$T - V - A > w(r-1)D \qquad (5)$$

**[Proved]** With $A=0$ this agrees with the cost condition of Ge [7], who measured $r$ between 1.5 and 3.5 in four general-purpose models on English. Four consequences follow.

1. **Selection comes first.** If a share $\sigma$ of the text is enough, sending it as text beats the image whenever $\sigma T < V + A + w(r-1)D$.
2. **Caching weakens images.** A cache discounts input but not the longer answer.
3. **Cost and error need separate budgets.** A document with $K$ critical facts, of which a share $m_c$ is wrongly labeled as low risk, an image reading error $e_V$, and a final check that catches a share $q$, gains at most $K m_c e_V (1-q)$ in the chance of an undetected error. Savings must not be traded against this number.
4. **Falling back is insurance, not a saving.** Let $P_V$ be the input cost with the image and $B_T$ the full cost with text. Stopping an image answer at $c = (B_T - P_V)/w$ tokens and asking again with text never costs more than twice the cheapest choice. It lowers the *average* bill only if the expected remaining answer costs more than a whole new text request.

### 4.5 What evidence codes can save

Codes shorten the output but add instructions and labels to the input. For input price $p_i$ and output price $p_o$ per token, they pay only when

$$p_o \, \Delta_{\text{out}} > p_i \, \Delta_{\text{in}} \qquad (6)$$

An honest test therefore needs four arms on the same questions: the whole file, the selection, the selection with "answer briefly", and the selection with codes. Without the third arm, the effect of the codes cannot be told apart from the effect of a shorter answer.

## 5. Methods

**Invented documents.** Exams consist of invented Thai rules, contracts, manuals, price lists and minutes, with questions of five kinds: the same words as the document, other words, text with unusual spacing, several rules needed together, and two questions in one. A separate group of questions has no answer in the document.

**Sealed exams.** For the newest exam, files were hashed before the code was changed, and the pass marks were set first. The exam was opened once. The earlier exam (Section 6.1) was treated the same way and is now open.

**Scoring completeness.** A script checks whether each needed passage, or each cell of a needed table row, is in the output. We scored the saved outputs again for this paper.

**Live rounds.** Answers were read one by one against a key written before the round, by the AI assistants that work on the project, and not by an independent human grader. Where that reading changed the automatic verdict, Section 6.4 says so.

**Role of AI.** AI assistants wrote most of the code, the invented documents, the questions and the first draft of this paper, under the direction of the project owner. The same project wrote the tool and its exams, which is a source of bias.

## 6. Results

### 6.1 Selecting passages from documents [Code]

**Table 2. Sealed exam of December 28, 2026: 240 answerable questions, 60 without an answer, 11 documents**

| Version and hints | Complete | 95% interval | Silent misses | Misses with a warning | False warnings | Tokens per question |
|---|---:|---:|---:|---:|---:|---:|
| Before (36c47f8), no hints | 219 | 87.0 to 94.2% | 10 | 11 | 40 | 1,809 |
| Now (1b8791f), no hints | 236 | 95.8 to 99.4% | 3 | 1 | 31 | 3,285 |
| Before, with hints | 228 | 91.5 to 97.1% | 5 | 7 | 46 | 1,812 |
| **Now, with hints** | **239** | **97.7 to 99.9%** | **1** | **0** | **10** | **3,276** |
| Whole file | 240 | | | | | 8,439 |

The pass mark, set in advance, was 234 complete with hints. With hints, the new version gained 11 questions and lost none.

The gain was bought with tokens. The average saving against the whole file fell from 79% to 61%. The average also hides a strong effect of size, shown in Figure 2.

![Figure 2. Tokens sent per question by document size, sealed exam with hints. Only the longest document is cheaper than its whole file.](figures/fig2-tokens-by-size.png)

**Figure 2.** Tokens sent per question by document size, sealed exam with hints. With the new version, only the longest document costs less than sending its whole file.

The new version sends short documents whole and adds headings and instructions, so it costs more than the bare file for all 180 questions on the ten shorter documents. A user with only short documents saves nothing on tokens from this step.

The hints were written by the author of the exam. In a small live trial, Claude wrote hints of its own in all 61 calls, but their quality has not been measured on this exam.

**Longer documents, second author.** A second set was written separately, by the reviewer of the code and not by its author. It asked the same questions of documents of growing length.

**Table 3. Second set, version 1b8791f**

| Document size | Complete, with hints | Complete, no hints | Tokens sent (no hints) |
|---|---:|---:|---:|
| about 4,200 | 27 of 27 | 28 of 30 | 3,314 |
| about 10,800 | 27 of 27 | 19 of 30 | 3,264 |
| about 20,300 | 27 of 27 | 21 of 30 | 3,285 |

Without hints, about a third of the questions on documents over 10,000 tokens stayed incomplete. All but one of these misses carried a warning. The hints here were written by someone who knew the documents, so the left column is too favorable.

**An earlier attempt failed its pass mark.** On December 27 an exam of the same size, over other documents, asked for 234. The version of the day before reached 226 with hints. A set of changes reached 227. One change, following links between passages, added tokens and not one complete answer, and was removed. A new warning rule cut false warnings from 64 to 16 but, on another unseen set without hints, raised silent misses from 1 to 14. It was reworked before the version in Table 2.

### 6.2 Public question sets [Code]

XQuAD [1] and the Thai Wikipedia set of iApp Technology [8] were joined into longer documents and run on version 36c47f8 without hints. The targets were set before the run. BM25, a standard word-matching method, was given the same number of tokens for each question.

**Table 4. Share of questions whose answer passage was in the text sent**

| Set | Questions | thai saver | BM25, same tokens | Tokens sent | Whole document |
|---|---:|---:|---:|---:|---:|
| XQuAD Thai | 1,190 | 99.3% | 99.6% | 1,497 | 12,494 |
| XQuAD English | 1,190 | 99.7% | 99.6% | 2,186 | 6,431 |
| iApp Thai Wikipedia | 739 | 100% | 98.5% | 1,663 | 8,966 |

**thai saver is not better than BM25 here.** The questions reuse the words of the articles, so simple matching is enough. These sets are useful for catching a step backwards. They are not evidence about questions in everyday words. None of the 11 misses carried a warning. The scores cannot be compared with published leaderboards, because the articles were joined and no answer was produced.

### 6.3 Questions about tables [Code]

**Table 5. The same 43 new questions put to four versions**

| Version | Right | No figure given | Silent wrong | Tokens per question |
|---|---:|---:|---:|---:|
| 1.3 | 5 | 22 | 16 | 1,076 |
| 1.4 | 23 | 16 | 4 | 1,268 |
| 1.6 | 42 | 1 | 0 | 642 |
| 1.7 | 41 | 2 | 0 | 646 |
| Whole file | | | | 4,659 |

"Right" means that the figure sent was right. The questions were kept out of development. Versions 1.5 and 1.6 also answer 234 of 234 questions of another exam, but they were corrected on that exam, so that score is not evidence of quality.

The gain did not carry over to every new wording. On a later set of 23 freshly worded questions, an interim version was right on 11 and silently wrong on 4. After general safeguards it was right on 13 and silently wrong on none; the others were refused. This is why version 2.0-dev lets the calling AI state its reading in slots instead of adding a rule for every wording.

### 6.4 Documents with live models [Live]

Six rounds put new questions to hosted models through thai saver. The services are called A, B and C here, because the terms of one of them restrict competitive benchmarking without written consent.

**Table 6. The last two rounds, 36 questions each**

| Round and commit | Model | Right | of these, wrongly doubted | Wrong with a warning | Silent wrong | No answer | Tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| 5, 35c3192 | A | 32 | 6 | 1 | 3 | 0 | 82,945 |
| | B | 35 | 7 | 0 | 1 | 0 | 57,924 |
| | C | 31 | 2 | 0 | 5 | 0 | 65,241 |
| 6, 4792720 | A | 31 | 9 | 2 | 1 | 2 | 86,245 |
| | B | **36** | 3 | 0 | 0 | 0 | 68,373 |
| | C | 34 | 4 | 2 | 0 | 0 | 85,201 |

Sending the whole file each time would have taken about 212,000 tokens in round 5 and 206,000 in round 6. Those two numbers are estimates of our own counter, while the numbers in the table were reported by the services, so percentages between them are approximate. In round 6 they come to 58 to 67% less.

- **The pass mark was 35 of 36 with no silent wrong answer.** Only model B met it, in round 6. Round 5 failed.
- **Round 6 was not fully unseen.** Its documents had been used to check earlier commits without AI, and general causes of failure had been passed to the coder. Eight of the 36 questions were replaced with fresh ones before the round.
- **The answer checker doubts too much.** In round 6 it doubted 16 of 101 right answers.
- **Short documents saved little or nothing.** For one short PDF, models A and C used more tokens than the whole file.
- **Reading changed some verdicts.** In round 6 four answers scored as right by the script were counted as wrong with a warning, because they contradicted themselves or denied having found what they quoted. In round 5 one was changed in each direction.

Rounds 1 to 4 had 30 questions per set and all missed their goal. The number right ranged from 19 to 29 of 30, and every model in every set gave between 1 and 6 silent wrong answers. In round 4, 8 of the 14 wrong answers had never been sent the deciding line. That finding led to the work on completeness.

For tables, model A answered 26 of 26 questions correctly from the figures thai saver sent, at 389 tokens each. Given the whole file, it answered 4 of 13 correctly, at 4,554 tokens each. The files were invented and each question was asked once.

### 6.5 Inside Claude Code [Live]

Claude Code sends the whole conversation again at each step, so totals include a large fixed part.

- **Eight tasks, December 25** (commit ceed8e7): 25% fewer tokens with Claude Sonnet and 47% with Claude Haiku than without the skill. The runs without the skill were made about five hours earlier.
- **54 questions, December 26** (commit e96fec3, version 1.8, not released), one run each: Sonnet was right on 50, incomplete on 1 and silently wrong on 3. Haiku was right on 25 of the 25 it was given; it was not given the three that Sonnet got wrong.
- **The same ten questions with and without the skill** (Sonnet, one run each; both ways 10 of 10 right):

| Kind of file | With the skill | Without | Difference |
|---|---:|---:|---:|
| 3 on long documents | 181,005 | 406,482 | 55% less |
| 1 on a short document | 47,684 | 45,697 | 4% more |
| 6 on tables and chat logs | 359,727 | 357,439 | 1% more |
| **All 10** | **588,416** | **809,618** | **27% less** |

The cost of these ten fell by 12%, less than the tokens, since most of the extra input is cached and cheap. One of the ten runs left out about 11,000 tokens used by a helper model; with them the total saving is 26%.

The first result shows a clear saving on tables and the last one none. The files, tasks and versions differed. **We do not know the typical saving on tables in Claude Code.**

A trial of the December 27 selector change with live Claude compared 24 questions before and after. Both versions answered all 17 answerable questions correctly and said "not found" for the other 7. A set this small could not have shown a difference.

### 6.6 Evidence codes: the ThaiSaver Protocol [Live and Code]

The earlier papers reported savings of 63.5 to 73.9%, later 71.5% over 12 cases on Gemini 3.5 Flash-Lite. The arithmetic is right. Its meaning is narrower than the headline.

**Table 7. The 12-case live test, total cost in US dollars**

| Arm | Average input | Average output | Total cost | Against the whole text |
|---|---:|---:|---:|---:|
| Whole text | 1,423.5 | 123.8 | 0.008839 | |
| Evidence picked by hand | 87.0 | 137.2 | 0.004429 | 49.9% less |
| Same, with codes | 119.8 | 69.6 | 0.002519 | 71.5% less |

- **About 70% of the saving came from evidence picked by hand.** No selector ran in this test, so it does not show what an automatic system saves.
- **The rest cannot be credited to the codes.** That arm was also told to answer briefly. The codes raised input by 38% while output fell by 49%.
- **One run per case,** 12 cases, invented texts made of one repeated sentence, and thinking tokens not counted.
- **The verifier passed 10 of 12.** Both failures look like false alarms over a minus sign.
- **98.48% is a count of characters** on 100 invented product records looked up by code. At its normal setting the protocol did not switch on for any of the 100.

On our 240-question exam of December 27, the core that the earlier papers built on (ThaiSaver 3.0) sent complete evidence for 134 questions without hints, against 205 for thai saver at 36c47f8, and gave no warning in its text. It used fewer tokens (1,399 against 2,025) and was better at looking up product codes in a table: 57 tokens against 98. thai saver's own exam was used, which favors thai saver.

**Neither checker is strong.** On eight kinds of deliberately wrong answers, the Protocol checker (v0.5.3) caught 3 and thai saver's checker caught 3. Both missed price and stock swapped, a wrong product name, values swapped between products in one clause, a ban turned into permission, and "per day" turned into "per month".

### 6.7 Text as images: RBCR [Code, Live and Formula]

![Figure 3. Text tokens divided by image tokens, by font size.](figures/fig3-text-vs-image.png)

**Figure 3.** Text tokens divided by image tokens, by font size: mean and range over 18 combinations of six texts and three fonts. Above 1, the image costs less.

**Images favor Thai at equal font size.** At 16 px, Thai text costs 1.83 times its image, and English 0.95. Whether this holds at equal *accuracy* is open, since Thai may need larger letters. The Pixel Tax study [9] reports that costs across languages become more unequal, not less, when each language is given a legible size.

**Small Thai print fails in dangerous ways.** In a blind reading by a Claude model of 20 items per size, amounts were read correctly in 160 of 160 cases across all sizes and both languages. Similar Thai words that differ in a vowel or tone mark were right in 9 of 20 at 8 px and 19 of 20 at 12 and 16 px. Four times, at 8 and 10 px, "can be returned" was read as "cannot be returned". A check of numbers alone would not catch that.

**The saving vanished on harder documents.**

| Trial | Documents | Right, text and image | Bill by formula, image against text |
|---|---:|---:|---:|
| Easy, 6% critical text | 3 | 60 of 60 in both | 70 to 73% |
| Harder | 6 | 104 of 104 in both | 98.6% (from 92 to 110%) |

In the harder trial, simple rules marked 49 to 71% of the text as critical, although only 3 to 23% of what they pulled out held critical facts. Little was left to draw. The answer did not grow much ($r$ from 0.95 to 1.16), but hidden reasoning tokens could not be counted.

**Selection beats images for questions.** Over the same six documents, sending only selected text came to 40% of the text bill by formula, against 68% for whole pages as tight images. The remaining use for images is a task that needs the whole document, such as a summary. That use is untested on hard documents. RBCR is not part of thai saver.

## 7. What did not work

| Idea | What happened |
|---|---|
| A rule for every wording of a question | Did not carry over to new wordings (Section 6.3) |
| Following links between passages | No extra complete answer, 47 more tokens per question; removed |
| Warning whenever the user's words are not in the document | False warnings on 64 of 226 complete cases; almost no information |
| Warning by the type of answer asked for | Never fired on the tuning set, because amounts and times of other topics are always present |
| A narrow selector built for RBCR | 104 of 104 on the documents it was tuned on, 21 of 36 on new ones; thai saver found 33 of the same 36 |
| Cutting sentences at spaces | Lost needed words; spaces do not end Thai sentences |
| Rules that mark critical text for RBCR | Marked half to 71% of the text and removed the saving |
| Starting with an image and falling back to text once the image becomes dearer | Raised the average bill in all four simulated cases |
| Slots in their first form | Replaced the question's own filters and could add up the whole file; now both must agree |
| Checking translations by code | Catches 30 of 45 planted faults; the goal is 40 |

## 8. Limitations

1. **Completeness is not accuracy.** The strongest new result (239 of 240) involved no AI.
2. **The current code has not been tested with live models** beyond the 24-question trial of a precursor.
3. **Invented documents.** Real contracts, forms and scanned pages will differ. Scans cannot be read.
4. **Self-made exams.** The same project wrote the tool, most questions and the keys. AI wrote the questions; they are not questions of real users. Independent grading is missing.
5. **Hints matter.** The best results use hints from people or programs that knew the exam or the documents.
6. **Few long documents.** The 61% saving rests on one document of 18,157 tokens. In that document, only 7 of 24 questions without an answer drew a warning.
7. **Token counts are proxies.** o200k is not Claude's tokenizer, and a token count is not a bill. Cached input, output and hidden reasoning have other prices.
8. **Single runs.** Most live results are one run per question on one day. Hosted models change.
9. **Raw results are not all public.** The exams, code and some results are in this repository. Other raw files are held by the project; the provenance table says which.

## 9. Related work

**Prompt compression.** LLMLingua [10] and Selective Context [11] remove low-information tokens with a language model, and report compression of up to 20 times and a 50% cut in context cost. thai saver instead keeps whole passages and uses no model to select. We chose this because short Thai words such as "not" and "except" can carry the rule. We have not compared the methods.

**Retrieval.** Query2doc [12] adds text written by a model to a query and improves BM25 by 3 to 15%. Weller et al. [13] find that such expansion helps weak retrievers and tends to hurt strong ones. Our hints are a small form of the same idea. IRCoT [14] alternates retrieval and reasoning for questions that need several facts, which our one-pass selector does not.

**Knowing when context is not enough.** Joren et al. [4] use a sufficiency judgment to decide when to abstain and raise the share of correct answers among those given by 2 to 10%. Our warnings pursue the same goal with rules.

**Checking answers.** ALCE [15] measures citation quality and FActScore [16] splits text into single facts. Our checkers are much simpler and look only for copied words and numbers.

**Text as images.** Li et al. [17] report savings of nearly half on English. Glyph [18] trains a model for it and reports 3 to 4 times. Ge [7] shows that longer answers can cancel the gain. Zhuang et al. [19] describe stable, unstable and collapsed regimes of reading. ThaiOCRBench [20] offers 2,808 Thai samples for testing vision models.

## 10. How to reproduce

**The software and its tests** need Python 3.8 or later; the tests also need `openpyxl`. They call no AI service.

```
git clone https://github.com/bunnawich4725-hub/thai-saver
cd thai-saver
git checkout 1b8791f
python tests/all.py
```

**What a question sends,** without sending it:

```
python thai-saver/scripts/wrap.py --show FILE "QUESTION // hint words"
```

**Table 1** can be reproduced from the public XQuAD files `xquad.th.json` and `xquad.en.json`: count the paragraphs of each article with o200k and cl100k and divide the sums.

**The 54-question round** with Claude is on the branch `claude/real-round-1.8`, in `tests/real-round`: files, key, runner and raw results.

**The sealed exam of Table 2** is not in the repository. Its files were hashed before the test, and its raw outputs are held by the project.

The repository has no license at the time of writing. The code can be read, but permission to reuse it has not been granted.

## 11. Changes from versions 1.0 to 1.2

| Earlier statement | In this version |
|---|---|
| "Net cost reductions of 63.5% to 73.9%" (v1.2) | Evidence was picked by hand. This is the effect of an ideal selection plus shorter answers, not of the system |
| "100% clause-level verification pass rates" (v1.2) | True for 7 cases; 10 of 12 in the full test |
| "98.48% mean character reduction" (v1.0 to v1.2) | Characters, not tokens; 100 invented product records looked up by code |
| Protocol active on compressed output | At the default threshold it did not switch on in any of those 100 cases |
| ThaiSaver 3.0 as the core | thai saver is now the core. The Protocol is planned as the answer check |
| Limitations section dropped in v1.2 | Restored and widened |

## 12. What comes next

Version 2.0 of the software is to be released only after these gates. They are plans, not results.

1. Translation checks: catch 40 of 45 planted faults with at most 3 false alarms in 30.
2. Answer checks: tie each number to its product, column and unit; catch all 50 wrong figures with at most 5% false alarms.
3. Questions over several files.
4. A live test with the four arms of Section 4.5, three runs each, at least 29 of 30 right per set and no silent wrong answer.
5. Twenty to thirty real documents, public ones first.

## References

Abstract pages were opened on December 28, 2026, some of them as stored copies. "Abstract only" means that the paper itself was not read for this version. Repository pages were read directly.

1. M. Artetxe, S. Ruder, D. Yogatama. *On the Cross-lingual Transferability of Monolingual Representations.* 2019. arXiv:1910.11856. Abstract only. Data: github.com/google-deepmind/xquad (CC BY-SA 4.0), downloaded.
2. A. Petrov, E. La Malfa, P. H. S. Torr, A. Bibi. *Language Model Tokenizers Introduce Unfairness Between Languages.* NeurIPS 2023. arXiv:2305.15425. Abstract only.
3. N. F. Liu, K. Lin, J. Hewitt, A. Paranjape, M. Bevilacqua, F. Petroni, P. Liang. *Lost in the Middle: How Language Models Use Long Contexts.* TACL. arXiv:2307.03172. Abstract only.
4. H. Joren, J. Zhang, C.-S. Ferng, D.-C. Juan, A. Taly, C. Rashtchian. *Sufficient Context: A New Lens on Retrieval Augmented Generation Systems.* 2024. arXiv:2411.06037. Abstract only.
5. A. N. Angelopoulos, S. Bates. *A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification.* 2021. arXiv:2107.07511. Abstract only.
6. Anthropic. *Vision.* Claude developer documentation, section "Resolution and token cost". platform.claude.com/docs/en/build-with-claude/vision.
7. Z. Ge. *When Does Optical Context Compression Pay Off? A Decode-Aware Cost Analysis of Reasoning VLMs.* 2026. arXiv:2611.30130. Abstract only.
8. iApp Technology. *iapp-wiki-qa-dataset: Open Thai Wikipedia QA Dataset.* github.com/iapp-technology/iapp-wiki-qa-dataset. README and license (MIT) read.
9. X. Che, R. Chakraborty, R. Chakraborty, S. Yuan, D. Xu. *The Pixel Tax for Vision-Language Models.* 2026. arXiv:2612.35654. Abstract only; it does not say whether Thai was tested.
10. H. Jiang, Q. Wu, C.-Y. Lin, Y. Yang, L. Qiu. *LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models.* 2023. arXiv:2310.05736. Abstract only.
11. Y. Li, B. Dong, C. Lin, F. Guerin. *Compressing Context to Enhance Inference Efficiency of Large Language Models.* 2023. arXiv:2310.06201. Abstract only.
12. L. Wang, N. Yang, F. Wei. *Query2doc: Query Expansion with Large Language Models.* 2023. arXiv:2303.07678. Abstract only.
13. O. Weller, K. Lo, D. Wadden, D. Lawrie, B. Van Durme, A. Cohan, L. Soldaini. *When do Generative Query and Document Expansions Fail? A Comprehensive Study Across Methods, Retrievers, and Datasets.* 2023. arXiv:2309.08541. Abstract only.
14. H. Trivedi, N. Balasubramanian, T. Khot, A. Sabharwal. *Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions.* 2022. arXiv:2212.10509. Abstract only.
15. T. Gao, H. Yen, J. Yu, D. Chen. *Enabling Large Language Models to Generate Text with Citations.* EMNLP 2023. arXiv:2305.14627. Abstract only.
16. S. Min, K. Krishna, X. Lyu, M. Lewis, W. Yih, P. W. Koh, M. Iyyer, L. Zettlemoyer, H. Hajishirzi. *FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation.* EMNLP 2023. arXiv:2305.14251. Abstract only.
17. Y. Li, Z. Lan, J. Zhou. *Text or Pixels? It Takes Half: On the Token Efficiency of Visual Text Inputs in Multimodal LLMs.* 2025. arXiv:2510.18279. Abstract only.
18. J. Cheng et al. *Glyph: Scaling Context Windows via Visual-Text Compression.* 2025. arXiv:2510.17800. Abstract only.
19. S. Zhuang, Z. Liang, R. Yu, H. Li, R. Feng, S. Tang, Y. Zhang. *How Much Information Can a Vision Token Hold? A Scaling Law for Recognition Limits in VLMs.* 2026. arXiv:2602.02539. Abstract only.
20. S. Nonesung et al. *ThaiOCRBench: A Task-Diverse Benchmark for Vision-Language Understanding in Thai.* 2025. arXiv:2511.04479. Abstract only.
21. Project documents: ThaiSaver Protocol white papers 1.0 to 1.2, its Benchmark Round 1 report and work plan; RBCR and "RBCR under Uncertainty"; internal test reports of December 25 to 28, 2026.
