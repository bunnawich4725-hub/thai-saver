# The web page of 3.0 (prototype)

A person puts a file in and types what they want. `wish.py` reads the words into a question and asks back when one is not accounted for, or when a name fits several values; `bridge.py` works the question out with the code of the skill and puts every warning in Thai; `index.html` shows it, with Python in the browser (Pyodide 0.29.5). For a Word or PDF file `papers.py` gives the three passages closest to the question, each with its page and clause, and says that they are no answer. No AI is asked and the file stays on the device.

Reading and working out are apart on purpose: `understand()` in `index.html` is the one place to put another reader, such as an AI the person picks. It gives back the same question, and `bridge.ask` still checks every column and value and does the figures.

The look (colours, size of letters, words, what is shown) stands in one place, `#look` in `index.html`. The owner tries others with ปรับหน้าตา on the first page, or `#tune` behind the address, and copies them out; warnings, เข้าใจว่า and the line on where the file stays can't be changed there. Set `"tune": false` before the page is opened to others. `take.py` writes the workbook to take along.

    python3 web/pack.py thai-saver PYODIDE_FOLDER OUT    # the page, ready to serve
    python3 tests/all.py "web page"
