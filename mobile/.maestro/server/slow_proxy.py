"""A slow way in to a real soloyolo server, for the "Mac answers slowly" flow (19_slow_mac.yaml).

Listens on --port (default 8766) and passes every request on to soloyolo at --to (default 127.0.0.1:8765),
keeping the Host header, so soloyolo treats it as a phone's request and asks for its token. /api/today is held
for --delay seconds (default 5), longer than the 2.5 s the app waits at launch, so the app opens on the demo and
has to find the server again on its own.

POST /e2e/code (from this machine only) returns a fresh pairing code for --db, for the flow to open a pair link.
Test-only: made-up data, never point it at your real store.
"""
import argparse
import http.client
import http.server
import json
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8766)
ap.add_argument("--to", default="127.0.0.1:8765")
ap.add_argument("--delay", type=float, default=5.0)
ap.add_argument("--db", required=True)
ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[3]))
a = ap.parse_args()
sys.path.insert(0, a.repo)
from spike import phone  # noqa: E402

HOP = {"connection", "keep-alive", "transfer-encoding", "content-length"}


class Proxy(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _pass(self) -> None:
        if self.path == "/e2e/code":
            if not self.client_address[0].startswith("127."):
                return self._answer(403, b"only from this machine", "text/plain")
            return self._answer(200, json.dumps({"code": phone.new_code(a.db)}).encode(), "application/json")
        if self.path.split("?")[0] == "/api/today":
            time.sleep(a.delay)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        up = http.client.HTTPConnection(a.to, timeout=30)
        try:
            # Say it's relayed, whatever the caller sent: soloyolo then treats it as from a phone (token needed),
            # never as the browser on this machine, even with a loopback Host.
            fwd = {k: v for k, v in self.headers.items() if k.lower() not in HOP and k.lower() != "x-forwarded-for"}
            fwd["X-Forwarded-For"] = self.client_address[0]
            up.request(self.command, self.path, body, fwd)
            r = up.getresponse()
            data = r.read()
        except OSError as e:
            return self._answer(502, str(e).encode(), "text/plain")
        finally:
            up.close()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in HOP:
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _answer(self, status: int, data: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _pass

    def log_message(self, fmt, *args):  # one line per request, to the job log
        sys.stderr.write("slow_proxy: " + fmt % args + "\n")


http.server.ThreadingHTTPServer(("0.0.0.0", a.port), Proxy).serve_forever()
