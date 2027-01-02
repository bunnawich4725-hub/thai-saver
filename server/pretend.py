# -*- coding: utf-8 -*-
# Required Notice: Copyright 2026 Bunnawich (https://github.com/bunnawich4725-hub/thai-saver). Noncommercial use only, see LICENSE.md
"""A stand-in for an AI service on this computer, asked over HTTP like a real one, so that all of the server can be tried with no key, no cost and nothing sent out.

It understands nothing: a translation is a fixed Thai line with the numbers of the source, a question always becomes the same one. It can be told to be down, slow or to hang."""
import http.server, json, re, threading, time


class Service:
    def __init__(self):
        self.asked, self.down, self.after, self.stall, self.slow, self.next = [], False, None, False, 0, {"read": [], "summary": []}
        self.keys = []  # what stood in Authorization
        self.hold, self.ended = threading.Event(), False
        self.hold.set()
        outer = self

        class Door(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.keys.append(self.headers.get("Authorization"))
                try:
                    status, x = outer.answer(body)
                    data = json.dumps(x, ensure_ascii=False).encode()
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except OSError:  # whoever asked is gone
                    pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Door)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, args=(0.05,), daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}/v1"

    def stop(self):
        self.ended = True
        self.hold.set()
        self.http.shutdown()
        self.http.server_close()

    def say(self, text, kind="read"):
        """What it answers the next time it is asked for this kind of work."""
        self.next[kind].append(text)

    def answer(self, body):
        self.asked.append(body)
        over = self.after is not None and len(self.asked) > self.after
        self.hold.wait()
        while over and self.stall and not self.ended:
            time.sleep(0.02)
        time.sleep(self.slow)
        if self.down or over:
            return 503, {"error": {"message": "pretending to be down"}}
        system, prompt = (m["content"] for m in body["messages"])
        text = self.words(system, prompt)
        return 200, {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"prompt_tokens": len(system + prompt) // 3, "completion_tokens": len(text) // 2 + 1}}

    def words(self, system, prompt):
        if "TYPED:" in prompt:
            return self.next["read"].pop(0) if self.next["read"] else "รวมยอดขาย"
        if "capital letter" in system:  # the names of a text: it knows none
            return "0"
        if "|text" in system:
            english = "อังกฤษ" in system
            return "\n".join(f"{n}|" + self.line(l, english) for n, l in re.findall(r"(?m)^(\d+)\|(.*)$", prompt))
        return self.next["summary"].pop(0) if self.next["summary"] else "สรุปทดลองจาก AI จำลอง"

    @staticmethod
    def line(l, english):
        numbers = re.findall(r"\d[\d,]*(?:\.\d+)?", l) + re.findall(r"https?://\S+", l)
        if english:
            return "This is a line for trying out, with " + " and ".join(numbers or ["no number"]) + "."
        return "ข้อความทดลองของบรรทัดนี้ มีไว้ลองระบบเท่านั้น ไม่ใช่คำแปลจริง " + (" และ ".join(numbers) if numbers else "ไม่มีตัวเลข") + "."
