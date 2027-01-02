#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Android app, with the whole web page inside. build.py SKILL PYODIDE FONTS OUT.apk [--debuggable]

FONTS: the folder files/ of npm @fontsource/noto-sans-thai-looped. Tools, all of Ubuntu: aapt dalvik-exchange zipalign apksigner libandroid-23-java, and a JDK.
service.json names the service behind the members' page: {"url": "https://…", "public": "the key that anyone may see"}. Without an address the app has no right to use the internet; with one it may reach that address and nothing else.
The key that signs it is never in the repository: THAI_SAVER_KEY is the path of a keystore and THAI_SAVER_KEY_PASS its password, both in the environment."""
import glob, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
JAR = "/usr/lib/android-sdk/platforms/android-23/android.jar"
FONT = "".join(f'@font-face{{font-family:"Noto Sans Thai Looped";font-weight:{w};font-display:swap;src:url(fonts/{s}-{w}.woff2)format("woff2");unicode-range:{r}}}' for w in (400, 600, 700) for s, r in (("latin", "U+0-2FF,U+2000-206F,U+20AC,U+2122,U+2190-21FF,U+2212"), ("thai", "U+0E00-0E7F,U+200C-200D,U+25CC")))


def run(*a):
    done = subprocess.run(a, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"{a[0]} failed:\n{done.stdout[-3000:]}{done.stderr[-3000:]}")


if __name__ == "__main__":
    skill, pyodide, fonts, out = map(os.path.abspath, sys.argv[1:5])
    with tempfile.TemporaryDirectory() as tmp:
        web, gen, dex, stub = (os.path.join(tmp, *x) for x in (("assets", "web"), ("gen",), ("classes",), ("stub",)))
        for d in (web, gen, dex, stub, os.path.join(web, "fonts"), os.path.join(tmp, "apk")):
            os.makedirs(d)
        run(sys.executable, os.path.join(HERE, "..", "web", "pack.py"), skill, pyodide, web)
        for w in (400, 600, 700):
            for s in ("latin", "thai"):
                shutil.copy(os.path.join(fonts, f"noto-sans-thai-looped-{s}-{w}-normal.woff2"), os.path.join(web, "fonts", f"{s}-{w}.woff2"))
        page = os.path.join(web, "index.html")
        with open(page, encoding="utf-8") as f:
            lines = f.read().split("\n")
        kept = [x for x in lines if "fonts.googleapis.com" not in x]
        if len(lines) - len(kept) != 2:
            sys.exit("the two lines of the font were not found in index.html")
        with open(os.path.join(HERE, "service.json"), encoding="utf-8") as f:
            service = json.load(f)
        url, rights, head = service["url"].rstrip("/"), os.path.join(tmp, "AndroidManifest.xml"), ""
        with open(os.path.join(HERE, "AndroidManifest.xml"), encoding="utf-8") as f:
            manifest = f.read()
        if url:
            if not re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9_-]+)*", url) or "service_role" in service["public"] or service["public"].startswith("sb_secret"):
                sys.exit("service.json: an https address, and a key that anyone may see")
            manifest = manifest.replace("    <application ", '    <uses-permission android:name="android.permission.INTERNET" />\n    <application android:usesCleartextTraffic="false" ', 1)
            head = f"<meta http-equiv=\"Content-Security-Policy\" content=\"connect-src 'self' blob: data: {url}/\"><script>self.thaiSaverService={json.dumps(url)};self.thaiSaverPublic={json.dumps(service['public'])};self.thaiSaverVersion={re.search(chr(34).join(("versionCode=", "([0-9]+)", "")), manifest)[1]}</script>"
        with open(rights, "w", encoding="utf-8") as f:
            f.write(manifest)
        with open(os.path.join(web, "service.txt"), "w", encoding="utf-8") as f:
            f.write(url)
        with open(page, "w", encoding="utf-8") as f:
            f.write("\n".join(kept).replace("<style>", head + "<style>" + FONT, 1))
        for src, to in ((os.path.join(HERE, "licenses.txt"), "licenses.txt"), (os.path.join(HERE, "..", "LICENSE.md"), "LICENSE.md"), (os.path.join(HERE, "..", "NOTICE.md"), "NOTICE.md")):
            shutil.copy(src, os.path.join(web, to))
        raw, flat = os.path.join(tmp, "raw.apk"), os.path.join(tmp, "flat.apk")
        run("aapt", "package", "-f", "-m", "-J", gen, "-M", rights, "-S", os.path.join(HERE, "res"), "-A", os.path.join(tmp, "assets"), "-I", JAR, "-F", raw, *["--debug-mode"] * ("--debuggable" in sys.argv))
        java = lambda d: glob.glob(os.path.join(d, "**", "*.java"), recursive=True)
        run("javac", "-nowarn", "-source", "8", "-target", "8", "-encoding", "utf-8", "-classpath", JAR, "-d", stub, *java(os.path.join(HERE, "stub")))
        run("javac", "-nowarn", "-source", "8", "-target", "8", "-encoding", "utf-8", "-classpath", JAR + ":" + stub, "-d", dex, *java(os.path.join(HERE, "src")), *java(gen))
        run("dalvik-exchange", "--dex", "--min-sdk-version=26", f"--output={os.path.join(tmp, 'apk', 'classes.dex')}", dex)
        with open(os.path.join(tmp, "apk", "classes.dex"), "rb") as f:
            if b"LambdaMetafactory" in f.read():
                sys.exit("a lambda is left in the Java code: Android would stop at it")
        subprocess.run(["aapt", "add", raw, "classes.dex"], cwd=os.path.join(tmp, "apk"), check=True, capture_output=True)
        run("zipalign", "-f", "4", raw, flat)
        if not os.environ.get("THAI_SAVER_KEY"):
            sys.exit("THAI_SAVER_KEY and THAI_SAVER_KEY_PASS are not set")
        run("apksigner", "sign", "--ks", os.environ["THAI_SAVER_KEY"], "--ks-pass", "env:THAI_SAVER_KEY_PASS", "--min-sdk-version", "26", "--out", out, flat)
    run("apksigner", "verify", "--min-sdk-version", "26", out)
    print(f"{out}: {os.path.getsize(out) / 1048576:.1f} MB")
