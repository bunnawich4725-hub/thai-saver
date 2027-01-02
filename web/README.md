# The web page of 3.0 (prototype)

A person puts a file in and types what they want. `wish.py` reads the words into a question and asks back when one is not accounted for, or when a name fits several values; `bridge.py` works the question out with the code of the skill and puts every warning in Thai; `index.html` shows it, with Python in the browser (Pyodide 0.29.5). For a Word or PDF file `papers.py` gives the three passages closest to the question, each with its page and clause, and says that they are no answer. No AI is asked and the file stays on the device.

Reading and working out are apart on purpose: `understand()` in `index.html` is the one place to put another reader, such as an AI the person picks. It gives back the same question, and `bridge.ask` still checks every column and value and does the figures.

The look (colours, size of letters, words, what is shown) stands in one place, `#look` in `index.html`. The owner tries others with ปรับหน้าตา on the first page, or `#tune` behind the address, and copies them out; warnings, เข้าใจว่า and the line on where the file stays can't be changed there. Set `"tune": false` before the page is opened to others. `take.py` writes the workbook to take along.

A figure may be of two columns (`plus`), stand with others (`more`), be split by two groupings (`by2`) or come from two linked tables; a question whose figures have conditions of their own is answered as several. Under each answer stands what it cost in tokens (none) and about what the whole file would be for an AI to read, kept low on purpose (`weigh()` in `papers.py`). In the app the last three files are kept as copies on the phone and always said to be copies; on the web nothing is kept.

`app/` is the same page as an Android app. `app/service.json` names the one address outside that it may reach (quotas, words and news from the owner, members, an AI after a yes each time); figures are always worked out on the phone. Every function is tried by `tests/page_all.js`, and what the service does by `tests/page_service.js` with a service played there. Logo: `app/logo/draw.py`. To build: `python3 app/build.py thai-saver PYODIDE_FOLDER FONTS_FOLDER OUT.apk`, signed with the key named in THAI_SAVER_KEY (never in the repository). A push to the branch `app-trial` tries it on an emulator (`tests/app_phone.js`) and puts the result on `app-trial-result`.

    python3 web/pack.py thai-saver PYODIDE_FOLDER OUT    # the page, ready to serve
    python3 web/pack.py thai-saver PYODIDE_FOLDER OUT --net    # joined to the service of the app, for a host of our own; tried by tests/page_web.js
    python3 tests/all.py "web page"
