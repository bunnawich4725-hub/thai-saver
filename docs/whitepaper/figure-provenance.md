# Where each figure comes from

Companion to [thai saver White Paper 2.0](thai-saver-white-paper-2.0.md). "Match" means that the figure was computed again on December 28, 2026 from the saved results and came out the same. "Report only" means that the single results were not saved or not available, so the figure rests on a written report or log.

"Live AI" says whether an AI model answered in that test. Services are called A, B and C, as in the paper.

| Section | Figure | In the paper | Check | Live AI | Commit | Source |
|---|---|---|---|---|---|---|
| 1 | Tokens of 48 parallel articles, o200k (Thai / English / ratio) | 75,352 / 38,742 / 1.94 | Recounted from the public files | No | - | xquad.th.json, xquad.en.json (public) |
| 1 | Tokens of 48 parallel articles, cl100k (Thai / English / ratio) | 166,568 / 39,086 / 4.26 | Recounted from the public files | No | - | xquad.th.json, xquad.en.json (public) |
| 6.1 | Table 2, before, no hints: complete / silent / warned miss / false warning / tokens | 219 / 10 / 11 / 40 / 1,809 | Match | No | 36c47f8 | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, before, no hints: 95% interval | 87.0 to 94.2 | Match | No | 36c47f8 | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, now, no hints: complete / silent / warned miss / false warning / tokens | 236 / 3 / 1 / 31 / 3,285 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, now, no hints: 95% interval | 95.8 to 99.4 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, before, with hints: complete / silent / warned miss / false warning / tokens | 228 / 5 / 7 / 46 / 1,812 | Match | No | 36c47f8 | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, before, with hints: 95% interval | 91.5 to 97.1 | Match | No | 36c47f8 | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, now, with hints: complete / silent / warned miss / false warning / tokens | 239 / 1 / 0 / 10 / 3,276 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 2, now, with hints: 95% interval | 97.7 to 99.9 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Whole file, average | 8,439 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Average saving, before / now | 79% / 61% | Match | No | 36c47f8, 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Questions gained / lost with hints | gained 11 questions and lost none | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| Abstract | Extra tokens on the ten shorter documents | 21 to 33% | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Questions on them that cost more than the file | all 180 questions | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1, 8 | Longest document, whole file | 18,157 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 4.2, 6.1 | Longest document, tokens sent | 4,495 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 8 | No-answer questions warned, longest document | 7 of 24 | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 4.2 | Warning rate, longest document (upper end) | 0 to 4% | Match | No | 1b8791f | Raw outputs of the sealed exam, held by the project |
| 6.1 | Table 3, about 4,200 tokens | 27 of 27 / 28 of 30 / 3,314 | Match | No | 1b8791f | Run log, held by the project |
| 6.1 | Table 3, about 10,800 tokens | 27 of 27 / 19 of 30 / 3,264 | Match | No | 1b8791f | Run log, held by the project |
| 6.1 | Table 3, about 20,300 tokens | 27 of 27 / 21 of 30 / 3,285 | Match | No | 1b8791f | Run log, held by the project |
| 4.2 | Smallest selection on long documents | 3,227 | Match | No | 1b8791f | Run log, held by the project |
| 6.1 | Dec 27 exam with hints, before / after | 226 / 227 | Match | No | 36c47f8 and a trial copy | Raw outputs of the December 27 exam, held by the project |
| 6.1, 7 | False warnings before / after | 64 to 16 | Match | No | 36c47f8 and a trial copy | Raw outputs of the December 27 exam, held by the project |
| 7 | Following links: extra tokens | 47 more tokens | Match | No | trial copy | Raw outputs of the December 27 exam, held by the project |
| 6.1 | Silent misses on set eight without hints | from 1 to 14 | **Report only** | No | 36c47f8 and a trial copy | Run log, held by the project |
| 6.6 | thai saver on the same exam, no hints: complete / tokens | 205 / 2,025 | Match | No | 36c47f8 | Raw outputs of the December 27 exam, held by the project |
| 6.6 | ThaiSaver 3.0 on that exam: complete / tokens; code look-up tokens | 134 / 1,399 / 57 / 98 | **Report only** | No | ThaiSaver 3.0 file; 36c47f8 | Review report; per-question output not saved |
| 6.2 | Table 4, XQuAD Thai: questions / thai saver / BM25 / tokens / whole | 1,190 / 99.3% / 99.6% / 1,497 / 12,494 | Match | No | 36c47f8 | Raw outputs held by the project (half sealed); question sets are public |
| 6.2 | Table 4, XQuAD English: questions / thai saver / BM25 / tokens / whole | 1,190 / 99.7% / 99.6% / 2,186 / 6,431 | Match | No | 36c47f8 | Raw outputs held by the project (half sealed); question sets are public |
| 6.2 | Table 4, iApp: questions / thai saver / BM25 / tokens / whole | 739 / 100% / 98.5% / 1,663 / 8,966 | Match | No | 36c47f8 | Raw outputs held by the project (half sealed); question sets are public |
| 6.2 | Misses without a warning | None of the 11 misses | Match | No | 36c47f8 | Raw outputs held by the project |
| 6.3 | Table 5, version 1.3: right / no figure / silent wrong / tokens | 5 / 22 / 16 / 1,076 | Match | No | release 1.3 | Per-question results held by the project |
| 6.3 | Table 5, version 1.4: right / no figure / silent wrong / tokens | 23 / 16 / 4 / 1,268 | Match | No | release 1.4 | Per-question results held by the project |
| 6.3 | Table 5, version 1.6: right / no figure / silent wrong / tokens | 42 / 1 / 0 / 642 | Match | No | 44db0ca | Per-question results held by the project |
| 6.3 | Table 5, version 1.7: right / no figure / silent wrong / tokens | 41 / 2 / 0 / 646 | Match | No | release 1.7 | Per-question results held by the project |
| 6.3 | Whole file; exam of 234 for 1.5 and 1.6 | 4,659 / 234 of 234 | Match | No | 0c3bc26, 44db0ca | Per-question results held by the project |
| 6.3 | 23 fresh wordings: right / silent wrong, then after | right on 11 / wrong on 4 / right on 13 | **Report only** | No | 1afef75, then ee2d438 | Project log only |
| 6.4 | Table 6, round 5, model A: right / doubted / warned / silent / none / tokens | 32 / 6 / 1 / 3 / 0 / 82,945 | Match | Yes | 35c3192 | Raw answers of round 5, model A, held by the project; automatic verdicts changed by reading: 1 |
| 6.4 | Table 6, round 5, model B: right / doubted / warned / silent / none / tokens | 35 / 7 / 0 / 1 / 0 / 57,924 | Match | Yes | 35c3192 | Raw answers of round 5, model B, held by the project; automatic verdicts changed by reading: 0 |
| 6.4 | Table 6, round 5, model C: right / doubted / warned / silent / none / tokens | 31 / 2 / 0 / 5 / 0 / 65,241 | Match | Yes | 35c3192 | Raw answers of round 5, model C, held by the project; automatic verdicts changed by reading: 1 |
| 6.4 | Table 6, round 6, model A: right / doubted / warned / silent / none / tokens | 31 / 9 / 2 / 1 / 2 / 86,245 | Match | Yes | 4792720 | Raw answers of round 6, model A, held by the project; automatic verdicts changed by reading: 2 |
| 6.4 | Table 6, round 6, model B: right / doubted / warned / silent / none / tokens | 36 / 3 / 0 / 0 / 0 / 68,373 | Match | Yes | 4792720 | Raw answers of round 6, model B, held by the project; automatic verdicts changed by reading: 0 |
| 6.4 | Table 6, round 6, model C: right / doubted / warned / silent / none / tokens | 34 / 4 / 2 / 0 / 0 / 85,201 | Match | Yes | 4792720 | Raw answers of round 6, model C, held by the project; automatic verdicts changed by reading: 2 |
| 6.4 | Whole files, round 5 / 6 (rounded) | 212,000 / 206,000 | Match | No (estimate) | 35c3192, 4792720 | Same files; estimate by the code |
| 6.4 | Round 6 saving | 58 to 67% | Match | Yes | 4792720 | Same files |
| 6.4 | Right answers doubted in round 6 | 16 of 101 | Match | Yes | 4792720 | Table 6 |
| 6.4 | Rounds 1 to 4: right, range / silent wrong, range | from 19 to 29 / between 1 and 6 | Match | Yes | 96e476d, 05b6e1f, b2e22f4, e1fc0ce | Raw answers held by the project |
| 6.4 | Round 4: wrong answers without the deciding line | 8 of the 14 | **Report only** | Yes | e1fc0ce | Project log only |
| 6.4 | Tables, model A: right / tokens; whole file right / tokens | 26 of 26 / 389 / 4 of 13 / 4,554 | Match | Yes | 1e0b2d3 (whole file: ab298b9) | Raw answers held by the project |
| 6.5 | Eight tasks, saving Sonnet / Haiku | 25% / 47% | Match | Yes | ceed8e7 | Medians per task, held by the project |
| 6.5 | 54 questions, Sonnet: right / incomplete / silent wrong; Haiku | right on 50 / incomplete on 1 / wrong on 3 / right on 25 | Match | Yes | e96fec3 | Branch claude/real-round-1.8, tests/real-round/results.jsonl; verdicts held by the project |
| 6.5 | Ten paired questions, 3 long documents | 181,005 / 406,482 | Match | Yes | e96fec3 | Branch claude/real-round-1.8, tests/real-round/results.jsonl |
| 6.5 | Ten paired questions, 1 short document | 47,684 / 45,697 | Match | Yes | e96fec3 | Branch claude/real-round-1.8, tests/real-round/results.jsonl |
| 6.5 | Ten paired questions, 6 tables and chat logs | 359,727 / 357,439 | Match | Yes | e96fec3 | Branch claude/real-round-1.8, tests/real-round/results.jsonl |
| 6.5 | Ten paired questions, all 10 | 588,416 / 809,618 | Match | Yes | e96fec3 | Branch claude/real-round-1.8, tests/real-round/results.jsonl |
| 6.5 | Ten paired questions: tokens / cost saved | 27% / 12% | Match | Yes | e96fec3 | Same file |
| 6.1 | Calls in which Claude wrote hints | all 61 calls | Match | Yes | 36c47f8 and a trial copy | Saved calls, held by the project |
| 6.5 | 24-question trial: answerable / not found | all 17 / other 7 | **Report only** | Yes | 36c47f8 and a trial copy | Saved answers, held by the project |
| 6.6 | Table 7: cost of the three arms | 0.008839 / 0.004429 / 0.002519 | Match | Yes | Protocol v0.5.4 | Protocol work plan, averages; raw calls not available |
| 6.6 | Table 7: saving of hand-picked text / of all | 49.9% / 71.5% | Match | Yes | Protocol v0.5.4 | Same |
| 6.6 | Share of the saving from hand-picked evidence | 70% | Match | Yes | Protocol v0.5.4 | Same |
| 6.6 | Codes: input up / output down | 38% / 49% | Match | Yes | Protocol v0.5.4 | Same |
| 6.6 | Characters on 100 records; verifier | 98.48% / 10 of 12 | **Report only** | No; Yes | Protocol v0.5.3, v0.5.4 | Protocol reports; raw files not available |
| 6.6 | Eight wrong answers caught by each checker | caught 3 | **Report only** | No | 36c47f8; Protocol v0.5.3 | Review report and scripts, held by the project |
| 6.7, Figure 3 | Text over image at 16 px, Thai / English | 1.83 / 0.95 | Match | No | no thai saver code | Measurement file held by the project |
| 6.7 | Blind reading: amounts right | 160 of 160 | Match | Yes | no thai saver code | Score files held by the project |
| 6.7 | Similar Thai words at 8 px / 12 and 16 px | 9 of 20 / 19 of 20 | Match | Yes | no thai saver code | Same |
| 6.7 | Easy trial, bill | 70 to 73% | Match | Yes (bill by formula) | no thai saver code | Raw answers and scores held by the project |
| 6.7 | Harder trial: total bill / range | 98.6% / from 92 to 110% | Match | Yes (bill by formula) | no thai saver code | Raw answers and scores held by the project |
| 6.7 | Share marked critical / truly critical | 49 to 71% / 3 to 23% | Match | No | no thai saver code | Same trial |
| 6.7 | Growth of the answer r | 0.95 to 1.16 | Match | Yes | no thai saver code | Same trial |
| 7 | Narrow selector on new documents / thai saver | 21 of 36 / found 33 | Match | No | 36c47f8 (thai saver) | Result file held by the project |
| 6.7 | Six documents: selected text / tight images | 40% / 68% | Match | No (formula) | no thai saver code | Result file held by the project |
| 7 | Falling back raised the average bill | all four simulated cases | Match | No (simulation) | no thai saver code | Simulation output held by the project |
| 7 | Translation checks | 30 of 45 | **Report only** | No | d378702 | Project log only |
| 4.3 | Upper bounds for 24 / 60 / 299 trials | 11.7% / 4.9% / 1.0% | Match | No | - | Formula (4) |
| 4.3 | Values needed for 10% / 5% | 29 / 59 | Match | No | - | Formula |
