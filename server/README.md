# The service behind the app (trial, runs on one computer)

Guests, free members, what each may use, and the one door to an AI. Totals of a table never come here: the phone works them out. Pro, payment and paid AIs are not built.

    python3 server/service.py --local            # http://127.0.0.1:8765, stand-in AI, sign-in codes are printed here
    python3 tests/service.py thai-saver

Python 3.9 or newer, nothing to install. `limits.json` is the one place for every figure: turns, letters, files kept, AIs, guards.

| file | does |
|---|---|
| `service.py` | the door, who somebody is, turns, the queue of long jobs |
| `ais.py` | the AIs, the words sent for a question, what code checks in the answer |
| `worker.py` | one long job in a process of its own, by `job.py` of the skill |
| `pretend.py` | the stand-in AI, asked over HTTP like a real one |

## What the app sends and gets

JSON both ways. Every path but `/v1/start` needs `Authorization: Bearer TOKEN`. A refusal is `{"no": words for the person, "why": word for the app}`.

| path | send | get |
|---|---|---|
| POST /v1/start | `{}` | `token` of a guest; keep it on the phone |
| GET /v1/me | | `level`, `files_kept`, `file_mb` (the app looks at it before a summary or translation), `left: {read, summary, translate: {left, of, each, full_at}}` (`each`: day, month or once), `ais: [{id, name, note, agree}]` |
| POST /v1/code | `email` | a code of 6 digits goes to the address |
| POST /v1/enter | `email, code, agreed: true` | the `token` of a member; the old one ends |
| POST /v1/leave, /v1/forget | `{}` | signs out; deletes the account |
| POST /v1/read | `question, columns: [{name, kind}], agreed, ai?` | `as, told, tokens: {sent, got}, left` |
| POST /v1/quote | `kind: summary or translate, letters` | `whole, most, part (%), left, minutes` |
| POST /v1/jobs | `kind, text, key, agreed, to?: th or en, part?: true, ai?` | 202, `id, left` |
| GET /v1/jobs/ID | | `state, percent, before, result, told, note, part, tokens, kept_until` |
| POST /v1/jobs/ID/again | `{}` | goes on with a `stopped` job, not counted |
| DELETE /v1/jobs/ID | | deletes it; free only while it is `waiting` |

- `agreed` is the `agree` of that AI from `/v1/me`, sent only after the person has read its `note` and said yes. It changes when the note, the service or the model does.
- `/v1/read`: only after the phone's own reader asked back. `as` is the question in plainer words; the phone gives it to `wish.read` and still works the figure out. **Show `as` and wait for a tap on "yes" before any figure: an AI can turn "the worst" into "the most" or an average into a sum, and no code sees that.** Beside it stand the lines of `told`, and those of `web/plainer.py` (`lost(tables, typed, as)`), which sees a name of the file that the AI dropped; the service has no file, so only the phone can.
- `key`: made once for each tap on start, the same when the request is sent again. `state`: waiting, working, done, stopped (a part is missing and `told` says so), failed (given back).
- `why`: who, limit, often, member, agree, long, busy, full, ai, unread, email, code, mail, and the name of a field that is wrong.

## Kept, and not

Kept: an HMAC of the address (not the address), SHA-256 of tokens, counts, and the text of a job until it is done (24 hours when it stopped half-way). A result goes after 24 hours or when the person deletes it. Deleting an account leaves this month's counts under the HMAC, so that it does not fill them again. Not kept: questions, headings, addresses of computers, tokens.

Summaries and translations do leave the phone. The app must say so; "the file stays on the device" holds for totals only.

## A real AI

Off. It needs `"service"` in `limits.json` (a name of `api.KNOWN`, or `environment` with THAI_SAVER_AI_URL, _MODEL, _KEY) and `THAI_SAVER_REAL_AI=yes`.

## Before it is opened to anyone

HTTPS and a host; something that sends the codes; an AI whose terms allow other people's files; the age and privacy text. Many phones share one address in Thailand, so the roof for guests (`reads_of_guests_from_one_place_a_day`) has to be watched. Made-up addresses can still make many members.
