"""Puts the trial page together: python3 web/build.py --pyodide FOLDER --fonts FOLDER [--out web/dist]

The 2.0 code is taken as it stands in commit a85af8f, not from the working folder, so that a later change of main can't slip in.
--pyodide and --fonts are the npm packages pyodide@0.29.5 and @fontsource/mitr, unpacked."""
import argparse, hashlib, io, json, os, re, shutil, subprocess, tarfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
COMMIT = "a85af8f"
# parts of Python that the page never uses; without them a phone has less to fetch
LEAVE = re.compile(r"(?:multiprocessing|unittest|_pyrepl|__phello__|xmlrpc|wsgiref|idlelib|turtledemo|ensurepip|venv|pydoc_data|ctypes/macholib)/"
                   r"|(?:pydoc|doctest|pdb|bdb|mailbox|imaplib|smtplib|ftplib|poplib|trace|pickletools|optparse|configparser|cProfile|profile|pstats|webbrowser|timeit|cgi|plistlib|turtle|_ios_support|_android_support|_apple_support|_osx_support|this|antigravity)\.py$")
ENCODINGS = {"__init__", "aliases", "ascii", "charmap", "cp1252", "cp437", "cp874", "idna", "iso8859_1", "iso8859_11", "latin_1", "punycode", "raw_unicode_escape", "tis_620", "unicode_escape", "utf_16", "utf_16_be", "utf_16_le", "utf_32", "utf_32_be", "utf_32_le", "utf_8", "utf_8_sig", "undefined", "mac_roman"}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--pyodide", required=True); a.add_argument("--fonts", required=True); a.add_argument("--out", default=HERE + "/dist")
    a = a.parse_args()
    shutil.rmtree(a.out, ignore_errors=True)
    os.makedirs(a.out + "/python"); os.makedirs(a.out + "/fonts")
    git = lambda *x: subprocess.run(["git", "-C", ROOT, *x], check=True, capture_output=True).stdout
    code = {}
    with tarfile.open(fileobj=io.BytesIO(git("archive", COMMIT, "thai-saver/scripts"))) as t:
        for m in t.getmembers():
            n = m.name.removeprefix("thai-saver/scripts/")
            if m.isfile() and n.endswith((".py", ".txt")):
                code[n] = t.extractfile(m).read().decode("utf-8")
    for n in ("LICENSE", "NOTICE"):  # the terms travel with every copy
        try: code[n + ".txt"] = git("show", f"{COMMIT}:{n}.md").decode("utf-8")
        except subprocess.CalledProcessError: pass
    for n in sorted(os.listdir(HERE + "/core")):
        if n.endswith(".py"):
            assert n not in code, f"{n} is also a name in 2.0"
            code[n] = open(f"{HERE}/core/{n}", encoding="utf-8").read()
    write = lambda n, x: open(f"{a.out}/{n}", "w", encoding="utf-8").write(json.dumps(x, ensure_ascii=False, indent=0))
    write("saver.json", [[n, t] for n, t in sorted(code.items())])
    std = []
    with zipfile.ZipFile(a.pyodide + "/python_stdlib.zip") as z:
        for i in z.infolist():
            n = i.filename
            if n.endswith("/") or LEAVE.match(n) or n.startswith("encodings/") and n[10:-3] not in ENCODINGS:
                continue
            std.append([n, z.read(i).decode("utf-8")])
    write("python/stdlib.json", std)
    for n in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm"):
        shutil.copyfile(f"{a.pyodide}/{n}", f"{a.out}/python/{n}")
    lock = json.load(open(a.pyodide + "/pyodide-lock.json", encoding="utf-8"))
    json.dump({**lock, "packages": {}}, open(a.out + "/python/pyodide-lock.json", "w", encoding="utf-8"))  # no packages are used
    for f in ("thai", "latin"):
        for w in (400, 500, 600):
            shutil.copyfile(f"{a.fonts}/files/mitr-{f}-{w}-normal.woff2", f"{a.out}/fonts/mitr-{f}-{w}.woff2")
    sizes = {n: os.path.getsize(f"{a.out}/{n}") for n in ("saver.json", "python/stdlib.json", "python/pyodide.js", "python/pyodide.asm.js", "python/pyodide.asm.wasm", "python/pyodide-lock.json")}
    for n in sorted(os.listdir(HERE + "/page")):
        text = open(f"{HERE}/page/{n}", encoding="utf-8").read()
        open(f"{a.out}/{n}", "w", encoding="utf-8").write(text.replace("/*SIZES*/{}", json.dumps(sizes)))
    say = [f"Thai saver 2.0 ({COMMIT})", code.get("LICENSE.txt", ""), code.get("NOTICE.txt", ""), code.get("LICENSE-OpenNative.txt", ""), "Mitr (font): SIL Open Font License 1.1", open(a.fonts + "/LICENSE", encoding="utf-8").read(),
           "Pyodide 0.29.5: Mozilla Public License 2.0, source at https://github.com/pyodide/pyodide", "Python standard library: PSF License, https://docs.python.org/3/license.html"]
    open(a.out + "/licenses.txt", "w", encoding="utf-8").write("\n\n".join(say))
    for d, _, fs in os.walk(a.out):
        for f in fs:
            p = os.path.join(d, f); print(f"{os.path.getsize(p):>9,}  {os.path.relpath(p, a.out)}  {hashlib.sha256(open(p, 'rb').read()).hexdigest()[:10]}")


if __name__ == "__main__":
    main()
