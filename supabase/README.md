# The service on Supabase (round 1: the owner alone, made-up files)

The same paths, names and refusals as `server/README.md`, without Python: `functions/thai-saver/` (the function), `migrations/` (its tables). The function on the net is one line that imports `index.ts` of one fixed commit of this repository.

    SAVER_TEST_DB=postgres://... deno test -A tests/hosted.ts      # an empty Postgres that may be thrown away

Base address: `https://fuayroibmxgjgkpwofvb.supabase.co/functions/v1/thai-saver`, then `/v1/...`. No `apikey` is needed: the service checks its own tokens.

| | here | in `server/` |
|---|---|---|
| `GET /v1/health` | `{ok, trial, ways: {email, google}, ai}`, no token | none |
| who may use an AI | members, and only an invited address becomes one (`why: invite`) | guests too |
| requests to the AI | 50 a day in all, counted before they are sent (`why: full`) | 450 |
| summary | one request, at most two minutes; there is no `stopped`, so `/again` says `state` | pieces, by `job.py` |
| translation | off (`why: off`) | on |

- `GET /v1/settings`, no token: `{app: {latest, least, name, url, news}, message, look, open, levels: {guest, member}, plan: {guest, member}, ai: {on, name, note}}`. `latest` and `least` are versionCodes, 0 says nothing.
- The owner changes quotas, the model, the words and the newest app in the table `saver.settings` (table editor of Supabase, schema `saver`); it holds within half a minute. A value that makes no sense is passed over. When the model changes, `agree` does too, so the app asks the person again. What is said about the AI (`note`) changes only with the function.
- The AI key is the secret `GEMINI_API_KEY` of the function. Without it `/v1/health` says `ai: false`.
- Codes are sent by the mailer that comes with Supabase: in English, about two an hour for the whole project, only to people of the project. It makes the code itself (its reauthentication letter); the entry it needs is deleted at once, but the logs of Supabase name the address for as long as the plan keeps them. Its words and sender can't be changed on the free plan. Anyone else needs a mailer of our own.
- To invite: put `'m' || hmac('mail:' + address)` into `saver.invited` (the key is in `saver.secret`; for gmail.com without dots and without what follows a +).
- The tables stand in the schema `saver`, which the public API does not show, with no rights for its roles and row level security without a rule.
- `open` is no until the service is opened: then `levels` (what holds now) gives guests nothing from an AI and `files_kept` 0, which the app reads as "not yet told apart". `plan` is what they get when `open` becomes yes; it is the same as in `server/limits.json`. Translation is 0 in `levels` and stands only in `plan`.
- `select * from saver.report`: for each day the people who asked an AI, requests, tokens, and how often and how many were turned away because the day was full. A paid AI is never switched on by the service.
- Guests together: 5 summaries a day from one place and 15 in all, for a new installation is a new guest.
- What is over its time is deleted when the service is next used.

## The owner's dashboard

`dashboard/index.html`, a private page in Claude. It holds no key: it asks the viewer's own Supabase connector for two things only, `select saver.board()` (counts, settings, last changes) and `saver.change(name, value)` (one setting, within the bounds of `limits.ts`). So who gets in is decided by Supabase: only an account of this project. The roles of the public API have no right to either.

- No address, question, file name or text is told; a member is the last five signs of the mark.
- `saver.days` counts new guests, sign-ins and jobs done or failed by triggers; `saver.changes` keeps every change of a setting. Counting of totals worked out on the phone is not built: it needs the owner's yes and a word to the users.
- Tests: `tests/board.ts` (Deno, an empty Postgres), then `tests/dashboard.js` (the page, in a browser, against that Postgres).
