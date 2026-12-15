"""python -m unittest spike.test_phone  (offline; pairing a phone with `serve --phone`: the one-time code, the device
token it buys, what a request needs when it isn't from this Mac, and revoking. Also the QR encoder's shape.)"""
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from spike import phone, qr
from spike.server import Handler
from spike.store import Store

URL = "http://100.101.102.103:8765"


class Remote(Handler):
    """A request from another machine (the phone over Tailscale), though the test runs on loopback."""
    def _peer_is_loopback(self):
        return False


class PhoneTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "s.db"
        Store(self.db).close()
        self.servers = []

    def tearDown(self):
        for h in self.servers:
            h.shutdown()
            h.server_close()
        self.tmp.cleanup()

    def start(self, handler=Handler, remote=True):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: None)
        port = httpd.server_address[1]
        httpd.RequestHandlerClass = partial(handler, db=str(self.db), port=port,
                                            remote={"url": URL, "how": "tailscale"} if remote else None)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.servers.append(httpd)
        return port

    def call(self, port, path, body=None, token=None, host=None):
        headers = {"Content-Type": "application/json", "Host": host or f"127.0.0.1:{port}"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers,
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                ctype = r.headers.get("Content-Type", "")
                raw = r.read()
                return r.status, json.loads(raw) if "json" in ctype else raw
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def test_pair_then_use(self):
        mac = self.start()
        away = self.start(Remote)
        far = "100.101.102.103:8765"
        # Off the Mac, nothing without a token: not the data, not the app's pages.
        self.assertEqual(self.call(away, "/api/today", host=far)[0], 401)
        self.assertEqual(self.call(away, "/api/people", host=f"127.0.0.1:{away}")[0], 401)  # a loopback Host isn't enough
        self.assertEqual(self.call(away, "/", host=far)[0], 404)
        # The Mac shows a code (and a QR of the deep link carrying it).
        status, out = self.call(mac, "/api/phone/code", {})
        self.assertEqual(status, 200)
        self.assertEqual(out["url"], URL)
        q = parse_qs(urlsplit(out["link"]).query)
        self.assertEqual((q["url"][0], q["code"][0]), (URL, phone.normalize(out["code"])))
        self.assertTrue(out["link"].startswith("soloyolo://pair?"))
        self.assertEqual(len(out["qr"]), len(out["qr"][0]))
        # The phone trades it for a token, once.
        status, dev = self.call(away, "/api/phone/pair", {"code": out["code"].lower(), "name": "Pixel"}, host=far)
        self.assertEqual(status, 200)
        self.assertEqual(self.call(away, "/api/phone/pair", {"code": out["code"]}, host=far)[0], 403)
        # The token works from anywhere the phone reaches the server, whatever the Host.
        status, today = self.call(away, "/api/today", token=dev["token"], host=far)
        self.assertEqual(status, 200)
        self.assertIn("today", today)
        self.assertEqual(self.call(away, "/api/today", token=dev["token"], host="mac.tail1234.ts.net")[0], 200)
        self.assertEqual(self.call(away, "/api/today", token="nope", host=far)[0], 401)
        # but a phone can't pair more phones or read the extension's token
        self.assertEqual(self.call(away, "/api/phone/code", {}, token=dev["token"], host=far)[0], 403)
        self.assertEqual(self.call(away, "/api/live/token", {}, token=dev["token"], host=far)[0], 403)
        # Only a hash is kept, readable only by you.
        saved = phone.path(self.db)
        self.assertNotIn(dev["token"], saved.read_text())
        self.assertEqual(oct(saved.stat().st_mode & 0o777), "0o600")
        # The Mac lists it, and revoking it locks the phone out.
        devices = self.call(mac, "/api/phone")[1]["devices"]
        self.assertEqual([(d["id"], d["name"]) for d in devices], [(dev["id"], "Pixel")])
        self.assertEqual(self.call(mac, "/api/phone/revoke", {"id": dev["id"]}), (200, {"ok": True}))
        self.assertEqual(self.call(away, "/api/today", token=dev["token"], host=far)[0], 401)
        self.assertEqual(self.call(mac, "/api/phone/revoke", {"id": dev["id"]})[0], 404)

    def test_local_use_is_unchanged(self):
        mac = self.start(remote=False)
        self.assertEqual(self.call(mac, "/api/today")[0], 200)  # no token on this Mac
        self.assertEqual(self.call(mac, "/api/today", host="evil.example:8765")[0], 403)  # DNS rebinding
        self.assertEqual(self.call(mac, "/api/phone")[1]["on"], False)
        self.assertEqual(self.call(mac, "/api/phone/code", {})[0], 409)  # say how to turn it on
        # A proxy in front (tailscale serve) means the request isn't from this Mac, even over loopback.
        on = self.start()
        req = urllib.request.Request(f"http://127.0.0.1:{on}/api/today", headers={"X-Forwarded-For": "100.64.0.9"})
        with self.assertRaises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(req)
        self.assertEqual(err.exception.code, 401)
        # Without --phone, nothing off the Mac gets in, token or not.
        away = self.start(Remote, remote=False)
        self.assertEqual(self.call(away, "/api/phone/pair", {"code": "x"}, host="10.0.0.5:8765")[0], 403)

    def test_listener_batch(self):
        """The Android listener pairs with the same code, then posts its queue to /v1/notifications."""
        mac = self.start()
        away = self.start(Remote)
        far = "mac.tail1234.ts.net:8765"
        batch = {"schema": 1, "device": "Test phone", "messages": [
            {"package": "com.whatsapp", "sender": "Asha Rao", "conversation": "Asha Rao", "ts": 1797000000000,
             "text": "Can you send the deck by Friday?"},
            {"package": "com.whatsapp", "sender": "Bank", "ts": 1797000001000, "text": "Your OTP is 482913"},
            {"package": "com.example.bank", "sender": "x", "ts": 1797000002000, "text": "hello"}]}
        self.assertEqual(self.call(away, "/v1/notifications", batch, host=far)[0], 401)
        self.assertEqual(self.call(away, "/v1/notifications", batch, token="nope", host=far)[0], 401)
        code = self.call(mac, "/api/phone/code", {})[1]["code"]
        dev = self.call(away, "/api/phone/pair", {"code": code, "name": "Android listener"}, host=far)[1]
        status, out = self.call(away, "/v1/notifications", batch, token=dev["token"], host=far)
        self.assertEqual(status, 200)
        self.assertEqual(out["messages"], 1)
        self.assertEqual(out["skipped"], {"one-time code": 1, "app not on the allowlist": 1})
        # The same batch again (the phone retried after a lost answer) adds nothing.
        self.assertEqual(self.call(away, "/v1/notifications", batch, token=dev["token"], host=far)[1]["messages"], 0)
        self.assertEqual(self.call(away, "/v1/notifications", ["not", "a", "batch"], token=dev["token"], host=far)[0], 400)
        # The message is in the store, from a notif: person.
        store = Store(self.db)
        try:
            row = store.conn.execute("SELECT network, text FROM message").fetchall()
        finally:
            store.close()
        self.assertEqual([tuple(r) for r in row], [("whatsapp", "Can you send the deck by Friday?")])
        # Without --phone, the route is closed off the Mac like every other one.
        closed = self.start(Remote, remote=False)
        self.assertEqual(self.call(closed, "/v1/notifications", batch, token=dev["token"], host=far)[0], 403)

    def test_code_expires_and_dies_after_wrong_tries(self):
        code = phone.new_code(self.db, now=1000)
        with self.assertRaisesRegex(ValueError, "expired"):
            phone.pair(self.db, code, now=1000 + phone.CODE_TTL + 1)
        with self.assertRaisesRegex(ValueError, "expired"):  # and it stays dead
            phone.pair(self.db, code, now=1001)
        code = phone.new_code(self.db, now=1000)
        for _ in range(phone.MAX_TRIES):
            with self.assertRaisesRegex(ValueError, "match"):
                phone.pair(self.db, "AAAA-AAAA", now=1001)
        with self.assertRaises(ValueError):  # five wrong guesses burned the right one too
            phone.pair(self.db, code, now=1001)
        old = phone.new_code(self.db, now=1000)
        new = phone.new_code(self.db, now=1000)
        if phone.normalize(old) != phone.normalize(new):
            with self.assertRaises(ValueError):  # a new code replaces the old one
                phone.pair(self.db, old, now=1001)
        self.assertTrue(phone.check(self.db, "Bearer " + phone.pair(self.db, new, now=1001)["token"]))

    def test_revoke_all(self):
        tokens = [phone.pair(self.db, phone.new_code(self.db))["token"] for _ in range(2)]
        self.assertTrue(all(phone.check(self.db, t) for t in tokens))
        self.assertTrue(phone.revoke(self.db, "all"))
        self.assertFalse(any(phone.check(self.db, t) for t in tokens))
        self.assertFalse(phone.revoke(self.db, "all"))

    def test_qr_shape(self):
        # Sizes follow the version that fits; the finder patterns sit in three corners.
        for text, size in (("hi", 21), ("x" * 100, 41), ("soloyolo://pair?" + "y" * 180, 57)):
            m = qr.matrix(text)
            self.assertEqual((len(m), len(m[0])), (size, size))
            for cx, cy in ((0, 0), (size - 7, 0), (0, size - 7)):
                self.assertTrue(all(m[cy][cx + i] and m[cy + 6][cx + i] for i in range(7)))
                self.assertFalse(m[cy + 1][cx + 1])
                self.assertTrue(m[cy + 3][cx + 3])
        with self.assertRaises(ValueError):
            qr.matrix("x" * 300)
        self.assertIn("▀", qr.terminal("hi"))


if __name__ == "__main__":
    unittest.main()
