# The web page of 3.0 (prototype)

A person puts a file in and types what they want. `wish.py` reads the words into a question and asks back when one is not accounted for, or when a name fits several values; `bridge.py` works the question out with the code of the skill and puts every warning in Thai; `index.html` shows it, with Python in the browser (Pyodide 0.29.5). No AI is asked and the file stays on the device.

Reading and working out are apart on purpose: `understand()` in `index.html` is the one place to put another reader, such as an AI the person picks. It gives back the same question, and `bridge.ask` still checks every column and value and does the figures.

    python3 web/pack.py thai-saver PYODIDE_FOLDER OUT    # the page, ready to serve
    python3 tests/all.py "web page"
