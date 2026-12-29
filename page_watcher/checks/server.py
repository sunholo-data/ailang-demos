"""Two small web servers for the tests. They listen on 127.0.0.1 only.

    python3 -I server.py STATE_FOLDER

"Shop" serves the fixture pages. "Other" stands for somebody else's host: the
watcher must never contact it unless a page allows it. Ports are picked by the
system and written to STATE_FOLDER/ports.json. Every request is logged to
STATE_FOLDER/hits.log, so a test can show what was and was not contacted.
POST /set?name=value on Shop changes a page. The process ends when its standard
input closes, so it cannot outlive the test that started it.
"""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

folder = sys.argv[1]
state = {"price": "10.00", "notice": "Open today"}
seen = {}
lock = threading.Lock()
ports = {}

HOSTILE = (
    "x'); DROP TABLE checks; -- \"q\" ? ?1 :a $b \\' %s ${x} "
    "\x1b[31mred\x1b[0m \x07 \u202egnp.exe &amp; &lt;b&gt; \U0001f600 '' \n.shell id\n.quit"
)


def page(body):
    return ("<!doctype html><html><head><title>Fixture</title></head><body>%s</body></html>" % body).encode()


class Handler(BaseHTTPRequestHandler):
    server_version = "fixture"
    sys_version = ""

    def log_message(self, *args):
        pass

    def reply(self, status, body=b"", headers=(), kind="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass  # the watcher hung up, as it should on a page that is too large

    def note(self):
        with lock:
            with open(os.path.join(folder, "hits.log"), "a") as log:
                log.write("%s %s %s\n" % (self.server.label, self.command, self.path))
            key = (self.server.label, self.path)
            seen[key] = seen.get(key, 0) + 1
            return seen[key]

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.server.label == "shop" and self.path.startswith("/set?"):
            state.update(parse_qsl(urlsplit(self.path).query, keep_blank_values=True))
            return self.reply(204)
        self.note()
        self.reply(405)

    def do_GET(self):
        count = self.note()
        if self.server.label == "other":
            return self.reply(200, page('<p class="price">stolen</p>'))
        path = urlsplit(self.path).path
        other = "127.0.0.1:%d" % ports["other"]
        moves = {
            "/moved": "/shop/../price",
            "/moved-absolute": "http://127.0.0.1:%d/price" % ports["shop"],
            "/escape": "http://%s/price?escaped" % other,
            "/escape-short": "//%s/price?escaped" % other,
            "/escape-name": "http://localhost:%d/price?escaped" % ports["shop"],
            "/escape-user": "http://127.0.0.1:%d@%s/price?escaped" % (ports["shop"], other),
            "/escape-backslash": "http://%s\\@127.0.0.1:%d/price?escaped" % (other, ports["shop"]),
            "/escape-file": "file:///etc/hosts",
            "/escape-metadata": "http://169.254.169.254/latest/",
            "/loop": "/loop",
            "/two-steps": "/escape",
        }
        if path in moves:
            return self.reply(302, headers=[("Location", moves[path])])
        if path == "/price":
            return self.reply(200, page('<div id="p"><p class="price">\n  %s  EUR </p></div>' % state["price"]))
        if path == "/notice":
            return self.reply(200, page('<a class="n" title="%s" href="/x">n</a>' % state["notice"]))
        if path == "/flaky":
            if count % 3:
                return self.reply(503, headers=[("Retry-After", "0")])
            return self.reply(200, page('<p class="price">steady</p>'))
        if path == "/busy":
            return self.reply(429, headers=[("Retry-After", "86400")])
        if path == "/down":
            return self.reply(500, page("broken"))
        if path == "/slow":
            time.sleep(4)
            return self.reply(200, page('<p class="price">late</p>'))
        if path == "/hostile":
            return self.reply(200, page('<p class="price">%s</p><script>alert(1)</script>' % HOSTILE))
        if path == "/long":
            return self.reply(200, page('<p class="price">%s</p>' % ("y" * 200000)))
        if path == "/huge":
            return self.reply(200, page('<p class="price">big</p>' + "z" * 12_000_000))
        if path == "/deep":
            return self.reply(200, page("<div>" * 5000 + '<p class="price">deep</p>'))
        if path == "/bytes":
            return self.reply(200, b'<p class="price">\xff\xfe caf\xe9\x00!</p>')
        if path == "/binary":
            return self.reply(200, bytes(range(256)) * 20, kind="application/octet-stream")
        if path == "/empty":
            return self.reply(200, page('<p class="price">   </p>'))
        self.reply(404, page("not here"))


def serve(label):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.label = label
    ports[label] = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()


serve("shop")
serve("other")
with open(os.path.join(folder, "ports.tmp"), "w") as out:
    json.dump(ports, out)
os.replace(os.path.join(folder, "ports.tmp"), os.path.join(folder, "ports.json"))
sys.stdin.read()
