"""The local viewer. Binds to 127.0.0.1 only, unless you start it with --phone: this is your message history.
With --phone it also listens beyond this Mac, and anything not from this Mac needs a paired phone's token (phone.py).

It reads everything and writes these: your own marks on items (done, not needed, still on,
snooze), items you track by hand from a message, your private note on a person (never sent to a model),
which chats are muted (a bot or an assistant, not a person), and your yes or no when two
chats look like one person. It can also set soloyolo up (setup.py): link WhatsApp and read an export.

`/` is the app: the one in mobile/ once scripts/build-app.sh has built it, else app.html (always at `/classic`).
`/viewer` is the older desktop viewer.
"""
from __future__ import annotations

import json
import re
import time
from functools import partial
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import identity, live, nudge, phone, priority, qr, setup
from .store import Store

INDEX = Path(__file__).with_name("viewer.html")
APP = Path(__file__).with_name("app.html")
# The real app (mobile/, built for the web by scripts/build-app.sh), served from here so it talks to this server
# as the same origin. Until it's built, `/` is the older app.html, which stays at /classic either way.
APP_BUILD = Path(__file__).resolve().parents[1] / "mobile/dist-web/app.html"
# Why an item closed without the chat saying so (the app asks after "Not needed"). Run 6 found most
# promises close off the chat; these are its buckets, so the answers can be counted the same way.
REASONS = {"off_chat": "done off the chat", "not_needed": "no longer needed",
           "let_go": "let it go", "misread": "not a real promise"}
# What the Chrome extension posts (live.py). /api/linkedin/sync is where its first version posted.
LIVE_ROUTES = {"/api/live/sync": "sync", "/api/linkedin/sync": "linkedin", "/api/live/status": "status"}
# Set by a proxy in front of this server (`tailscale serve`, nginx): such a request came from elsewhere, even
# though it reaches us over loopback.
PROXY_HEADERS = ("X-Forwarded-For", "X-Forwarded-Host", "Forwarded", "X-Real-IP", "Tailscale-User-Login")
# A note is up to Store.NOTE_MAX characters; in Devanagari that's three bytes each, plus the JSON around it.
NOTE_BODY = 16384
# app.html is written as a page body (so the same file publishes as a demo); the server adds the document.
APP_HEAD = (b'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            b'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"></head><body>')


def _networks(store) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for pid, net in store.conn.execute("SELECT DISTINCT person_id, network FROM handle ORDER BY network"):
        out.setdefault(pid, []).append(net)
    return out


def _tag(items: list[dict], nets: dict[int, list[str]]) -> list[dict]:
    for c in items:
        c["networks"] = nets.get(c.get("person_id", c.get("id")), [])
    return items


def person(store, pid: int) -> dict | None:
    p = next((x for x in store.people() if x["id"] == pid), None)
    if not p:
        return None
    items = [c for c in nudge.assess(store) if c["person_id"] == pid]
    live = {(c["source_message_id"], c["owner"]): c for c in items}
    for c in p["commitments"]:  # open ones carry Today's view of them: live or quiet, and why
        c.update({k: live[(c["source_message_id"], c["owner"])][k] for k in ("live", "reasons")}
                 if (c["source_message_id"], c["owner"]) in live else {"live": False, "reasons": []})
    p["handles"] = [dict(r) for r in store.conn.execute(
        "SELECT network, address FROM handle WHERE person_id = ? ORDER BY network", (pid,))]
    p["attributes"] = [dict(r) for r in store.conn.execute(
        "SELECT key, value, source FROM attribute WHERE person_id = ? AND key NOT IN ('muted', 'mute_keywords') ORDER BY key", (pid,))]
    p["muted"] = pid in store.muted()
    p["mute_keywords"] = store.mute_keywords().get(pid, [])  # words a muted chat is still read for
    p["edges"] = edges(store, pid)
    p["networks"] = sorted({h["network"] for h in p["handles"]})
    return p


def edges(store, pid: int) -> list[dict]:
    """Who this person knows, from what was said: each edge with both names and the line that says so."""
    return [dict(r) for r in store.conn.execute(
        "SELECT e.id, e.src, e.dst, s.display_name AS src_name, d.display_name AS dst_name, e.kind, e.note,"
        " m.text AS quote, e.ts FROM edge e JOIN person s ON s.id = e.src JOIN person d ON d.id = e.dst"
        " LEFT JOIN message m ON m.id = e.evidence_message_id WHERE e.src = ? OR e.dst = ? ORDER BY e.ts DESC", (pid, pid))]


def merges(store, nets: dict[int, list[str]]) -> list[dict]:
    """The pairs that look like one person, surest first, each side with enough to tell them apart."""
    def who(pid: int) -> dict:
        name = store.conn.execute("SELECT display_name FROM person WHERE id = ?", (pid,)).fetchone()[0]
        detail = store.conn.execute(
            "SELECT value FROM attribute WHERE person_id = ? AND key IN ('company', 'position', 'city') ORDER BY key LIMIT 1",
            (pid,)).fetchone() or store.conn.execute(
            "SELECT address FROM handle WHERE person_id = ? ORDER BY network LIMIT 1", (pid,)).fetchone()
        count = store.conn.execute("SELECT COUNT(*) FROM message WHERE person_id = ?", (pid,)).fetchone()[0]
        return dict(id=pid, name=name, networks=nets.get(pid, []), messages=count, detail=detail[0] if detail else None)
    return [dict(a=who(a), b=who(b), score=score, reasons=[identity.plain_reason(r) for r in json.loads(reasons)]) for a, b, score, reasons in store.conn.execute(
        "SELECT a, b, score, reasons FROM merge_suggestion WHERE state = 'open' ORDER BY score DESC, at DESC").fetchall()]


def week(store, now: float | None = None, days: int = 7) -> dict:
    """The week's review: what you closed, what closed without you (the chat said so, or a signal did), and
    what's open but quiet. Items, not counts, so the app can show them."""
    now = now or time.time()
    since = now - days * 86400
    by = {(r[0], r[1], r[2]): r[3] for r in store.conn.execute(
        "SELECT person_id, source_message_id, owner, decided_by FROM resolution WHERE at >= ? AND state = 'done'", (since,))}
    on_chat = {tuple(r) for r in store.conn.execute(
        "SELECT c.person_id, c.source_message_id, c.owner FROM commitment c JOIN message d ON d.id = c.done_message_id"
        " WHERE d.ts >= ? AND c.status = 'done'", (since,))}
    muted, done, settled = store.muted(), [], []
    for p in store.people(now):
        if p["id"] in muted:
            continue
        for c in p["commitments"]:
            key = (p["id"], c["source_message_id"], c["owner"])
            if c["status"] != "done" or c["dismissed"] or not (key in by or key in on_chat):
                continue
            (done if by.get(key) == "you" else settled).append(dict(person_id=p["id"], name=p["name"], **c))
    return {"since": since, "done": done, "settled": settled, "quiet": [c for c in nudge.assess(store, now) if not c["live"]]}


def status(store, telegram_config: Path) -> dict:
    nets = [dict(network=n, messages=c, last=t) for n, c, t in store.conn.execute(
        "SELECT network, COUNT(*), MAX(ts) FROM message GROUP BY network ORDER BY MAX(ts) DESC")]
    groups = [dict(source=s, lines=c, last=t) for s, c, t in store.conn.execute(
        "SELECT substr(source, 1, instr(source, ':') - 1), COUNT(*), MAX(ts) FROM evidence"
        " WHERE source LIKE '%-group:%' GROUP BY 1")]
    try:
        tg = json.loads(telegram_config.read_text()) if telegram_config.exists() else {}
    except ValueError:
        tg = {}
    ran = store.conn.execute("SELECT MAX(ran_at) FROM extraction_run").fetchone()[0]
    muted = [dict(id=i, name=n) for i, n in store.conn.execute(
        "SELECT p.id, p.display_name FROM person p JOIN attribute a ON a.person_id = p.id AND a.key = 'muted'")]
    return dict(networks=nets, groups=groups, telegram=bool(tg.get("chat_id")), last_read=ran,
                disclosures=store.disclosures(), muted=muted)


def insight(store, now: float | None = None, days: int = 30) -> dict:
    """What closed in the last `days`, and why, for Today's weekly insight. Numbers only; the app writes the words."""
    since = (now or time.time()) - days * 86400
    rows = store.conn.execute(
        "SELECT state, decided_by, evidence FROM resolution WHERE at >= ? AND state IN ('done', 'dismissed')", (since,)).fetchall()
    why = {k: 0 for k in REASONS}
    labels = {f"you: {v}": k for k, v in REASONS.items()}
    closed = {"by_you": 0, "by_signal": 0}
    for state, by, evidence in rows:
        closed["by_you" if by == "you" else "by_signal"] += 1
        if evidence in labels:
            why[labels[evidence]] += 1
    return {"days": days, "closed": closed, "why": why}


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, db: str, port: int, remote: dict | None = None, **kwargs):
        self.db = db
        # Binding to 127.0.0.1 isn't enough: a web page can rebind its own domain to 127.0.0.1 and read
        # this server as same-origin. Without a token, only answer requests addressed to the loopback names.
        self.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.remote = remote  # {"url", "how"} when started with --phone, else None
        self.device: str | None = None  # the paired phone this request came from, if it came from one
        super().__init__(*args, **kwargs)

    def _peer_is_loopback(self) -> bool:
        return self.client_address[0].startswith("127.") or self.client_address[0] == "::1"

    def _local(self) -> bool:
        """From this Mac, addressed to this Mac, and not relayed by a proxy: the browser app, as it always was."""
        return (self._peer_is_loopback() and self.headers.get("Host", "") in self.allowed_hosts
                and not any(self.headers.get(h) for h in PROXY_HEADERS))

    def _gate(self) -> bool:
        """True when the request may go on; otherwise it's been answered. Anything not local needs --phone and
        a device token, whatever its Host: a rebinding page can't know the token, so the token is the Host check.
        The one exception is trading a pairing code for a token."""
        self.device = None
        if self._local():
            return True
        if self.remote is None:
            self._send(b"forbidden host", "text/plain", 403)
            return False
        route = urlsplit(self.path).path
        if self.command == "POST" and route == "/api/phone/pair":
            return True
        if not route.startswith("/api/"):
            self._send(b"not here: open the soloyolo app on your phone", "text/plain", 404)
            return False
        self.device = phone.check(self.db, self.headers.get("Authorization"))
        if not self.device:
            self._send(b"not paired: scan the code on your computer's Set up screen", "text/plain", 401)
            return False
        if route in ("/api/phone", "/api/phone/code", "/api/phone/revoke", "/api/live/token"):
            self._send(b"only from the computer soloyolo runs on", "text/plain", 403)  # a phone can't pair more phones or read the extension token
            return False
        return True

    def log_message(self, *_):  # keep message text out of the terminal log
        pass

    def _send(self, body: bytes, ctype: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if not self._gate():
            return
        path = urlsplit(self.path).path
        if not path.startswith("/api/") and path != "/viewer":
            # every other path is a screen of the app (/welcome, /person/3), so a reload lands back on it
            page = APP if path == "/classic" or not APP_BUILD.exists() else APP_BUILD
            if page is APP and path not in ("/", "/index.html", "/classic"):
                return self._send(b"not found", "text/plain", 404)
            return self._send(APP_HEAD + page.read_bytes() + b"</body></html>", "text/html; charset=utf-8")
        if path == "/viewer":
            return self._send(INDEX.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/setup":
            return self._json(setup.get(self.db).status())
        if path == "/api/live/status":  # how the extension's sync is going, per network
            return self._json(live.status(self.db))
        if path == "/api/phone":  # the setup screen's Phone card
            return self._json({"on": self.remote is not None, "url": (self.remote or {}).get("url"),
                               "how": (self.remote or {}).get("how"), "devices": phone.devices(self.db)})
        store = Store(self.db)
        try:
            nets = _networks(store)
            if path == "/api/people":
                return self._json(_tag(store.people(), nets))
            if path == "/api/today":
                s = nudge.summary(store)
                s["today"] = _tag(s["today"], nets)
                return self._json(s)
            if path == "/api/all":  # every open item: live ones first, each with whether it's live and why
                items = nudge.assess(store)
                return self._json(_tag(priority._spread([c for c in items if c["live"]])
                                       + priority._spread([c for c in items if not c["live"]]), nets))
            if path == "/api/insight":
                return self._json(insight(store))
            if path == "/api/week":
                w = week(store)
                for k in ("done", "settled", "quiet"):
                    _tag(w[k], nets)
                return self._json(w)
            if path == "/api/merges":
                return self._json(merges(store, nets))
            if path == "/api/status":
                from .telegram import config_path
                return self._json(status(store, config_path(self.db)))
            m = re.fullmatch(r"/api/person/(\d+)", path)
            if m:
                p = person(store, int(m.group(1)))
                return self._json(p) if p else self._send(b"no such person", "text/plain", 404)
            if path == "/api/top":
                return self._json(priority.rank(store))
            if path == "/api/disclosures":
                return self._json(store.disclosures())
            m = re.fullmatch(r"/api/thread/(\d+)", path)
            if m:
                return self._json([dict(r) for r in store.thread(int(m.group(1)))])
            m = re.fullmatch(r"/api/note/(\d+)", path)
            if m:  # your private note on a person: this app only, never a model
                return self._json(store.note(int(m.group(1))) or {"person_id": int(m.group(1)), "text": "",
                                                                   "updated_at": None, "expires_at": None})
            self._send(b"not found", "text/plain", 404)
        finally:
            store.close()

    def do_POST(self) -> None:
        # Same checks as GET, plus: a cross-site page can submit a form to localhost, but it can't send
        # application/json without a CORS preflight, which this server never answers. Origin, when the
        # browser sends one, must be this server.
        if not self._gate():
            return
        host = self.headers.get("Host", "")
        if urlsplit(self.path).path in LIVE_ROUTES:
            return self._live(LIVE_ROUTES[urlsplit(self.path).path])
        origin = self.headers.get("Origin")
        if origin is not None and origin not in (f"http://{host}", f"https://{host}"):
            return self._send(b"forbidden origin", "text/plain", 403)
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self._send(b"json only", "text/plain", 415)
        route = urlsplit(self.path).path
        if route == "/api/live/token":  # the app shows it, to paste into the extension; made on first ask
            return self._json({"token": live.token(self.db, create=True)})
        if route not in ("/api/mark", "/api/mute", "/api/merge", "/api/merge/undo", "/api/item", "/api/note",
                         "/api/setup/whatsapp", "/api/setup/sync", "/api/setup/import", "/api/setup/read", "/api/setup/telegram", "/api/setup/telegram-code", "/api/read/stop",
                         "/api/phone/pair", "/api/phone/code", "/api/phone/revoke"):
            return self._send(b"not found", "text/plain", 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if not 0 < length <= (NOTE_BODY if route == "/api/note" else 4096):
            return self._send(b"bad length", "text/plain", 400)
        if route == "/api/mute":
            return self._mute(length)
        if route == "/api/read/stop":  # the app's Stop: the pass ends after the chat it's reading
            self.rfile.read(length)
            return self._json(setup.get(self.db).stop_read())
        if route == "/api/item":
            return self._item(length)
        if route == "/api/note":
            return self._note(length)
        if route.startswith("/api/phone/"):
            return self._phone(route.rsplit("/", 1)[1], length)
        if route.startswith("/api/setup/"):
            return self._setup(route.rsplit("/", 1)[1], length)
        if route.startswith("/api/merge"):
            return self._merge(length, undo=route.endswith("/undo"))
        try:
            req = json.loads(self.rfile.read(length))
            pid, src, owner, state = (req["person_id"], req["source_message_id"], req["owner"], req["state"])
            if not (isinstance(pid, int) and isinstance(src, int) and owner in ("me", "them")
                    and state in ("done", "dismissed", "snoozed", "open", "clear")):
                raise ValueError
            days = req.get("days", 3)
            reason = req.get("reason")  # optional, after "Not needed": why it closed without the chat saying so
            if reason is not None and reason not in REASONS:
                raise ValueError
            if reason == "off_chat":
                state = "done"  # it was done, just not where soloyolo could see
            if state == "snoozed" and not (isinstance(days, int) and 1 <= days <= 60):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        store = Store(self.db)
        try:
            if not store.has_item(pid, src, owner):
                return self._send(b"no such item", "text/plain", 404)
            if state == "clear":
                store.unresolve(pid, src, owner)
            else:
                until = time.time() + days * 86400 if state == "snoozed" else None
                store.resolve(pid, src, owner, state, "you", until=until,
                              evidence=f"you: {REASONS[reason]}" if reason else None)
            return self._json({"ok": True})
        finally:
            store.close()

    def _item(self, length: int) -> None:
        """Track a message the reader missed: {person_id, source_message_id, owner, action, kind?}. Returns the item,
        shaped like the person page's items. A re-read keeps it (store.replace_extraction)."""
        try:
            req = json.loads(self.rfile.read(length))
            pid, src, owner, action = req["person_id"], req["source_message_id"], req["owner"], req["action"]
            kind = req.get("kind", "promise")
            if not (type(pid) is int and type(src) is int and owner in ("me", "them") and kind in ("promise", "ask")
                    and isinstance(action, str) and 0 < len(" ".join(action.split())) <= Store.ACTION_MAX):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        store = Store(self.db)
        try:
            try:
                store.add_item(pid, src, owner, action, kind)
            except LookupError:
                return self._send(b"no such message", "text/plain", 404)
            except ValueError:
                return self._send(b"already tracked", "text/plain", 409)
            p = person(store, pid)
            c = next(c for c in p["commitments"] if (c["source_message_id"], c["owner"]) == (src, owner))
            return self._json({**c, "person_id": pid, "name": p["name"], "networks": p["networks"]})
        finally:
            store.close()

    def _note(self, length: int) -> None:
        """Save your private note on a person: {person_id, text, expires_at?}. Empty text clears it."""
        try:
            req = json.loads(self.rfile.read(length))
            pid, text, expires = req["person_id"], req["text"], req.get("expires_at")
            now = time.time()
            if not (type(pid) is int and isinstance(text, str) and len(text.strip()) <= Store.NOTE_MAX):
                raise ValueError
            if expires is not None and not (type(expires) in (int, float) and now < expires <= now + 5 * 365 * 86400):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        store = Store(self.db)
        try:
            if not store.conn.execute("SELECT 1 FROM person WHERE id = ?", (pid,)).fetchone():
                return self._send(b"no such person", "text/plain", 404)
            saved = store.set_note(pid, text, expires)
            return self._json(saved or {"person_id": pid, "text": "", "updated_at": None, "expires_at": None})
        finally:
            store.close()

    def _mute(self, length: int) -> None:
        try:
            req = json.loads(self.rfile.read(length))
            pid, on = req["person_id"], req["mute"]
            words = req.get("keywords")  # muting: words to still catch in it ("₹", "rent", your name)
            if not (isinstance(pid, int) and isinstance(on, bool)):
                raise ValueError
            if words is not None and not (isinstance(words, list) and all(isinstance(w, str) for w in words)):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        store = Store(self.db)
        try:
            if not store.conn.execute("SELECT 1 FROM person WHERE id = ?", (pid,)).fetchone():
                return self._send(b"no such person", "text/plain", 404)
            store.mute(pid, "muted in the app") if on else store.unmute(pid)
            # muting without words means none: words from an earlier mute must not keep reading the chat
            kept = store.set_mute_keywords(pid, words or []) if on else []
            return self._json({"ok": True, "keywords": kept})
        finally:
            store.close()

    def _setup(self, what: str, length: int) -> None:
        """Link WhatsApp with a pairing code, start syncing, read an export from Downloads, or read the chats for promises."""
        try:
            req = json.loads(self.rfile.read(length))
            if not isinstance(req, dict):
                raise ValueError
            st = setup.get(self.db)
            if what == "whatsapp":
                if not isinstance(req.get("phone"), str):
                    raise ValueError
                return self._json(st.link(re.sub(r"[\s+()-]", "", req["phone"])))
            if what == "sync":
                return self._json(st.sync())
            if what == "telegram":
                if not isinstance(req.get("phone"), str):
                    raise ValueError
                return self._json(st.tg_link(re.sub(r"[\s+()-]", "", req["phone"])))
            if what == "telegram-code":
                if not isinstance(req.get("code"), str):
                    raise ValueError
                return self._json(st.tg_answer(req["code"]))
            if what == "read":
                if not isinstance(req.get("extractor"), str):
                    raise ValueError
                return self._json(st.read(req["extractor"]))
            if not isinstance(req.get("file"), str):
                raise ValueError
            return self._json(st.start_import(req["file"]))
        except LookupError:
            return self._send(b"no such export", "text/plain", 404)
        except (ValueError, KeyError, TypeError) as err:
            return self._send((str(err) or "bad request").encode(), "text/plain", 400)

    def _phone(self, what: str, length: int) -> None:
        """Show a pairing code (from the Mac), trade one for a device token (from the phone), or revoke a phone."""
        try:
            req = json.loads(self.rfile.read(length))
            if not isinstance(req, dict):
                raise ValueError
        except ValueError:
            return self._send(b"bad request", "text/plain", 400)
        if what == "pair":
            if not isinstance(req.get("code"), str) or not isinstance(req.get("name", ""), str):
                return self._send(b"bad request", "text/plain", 400)
            try:
                out = phone.pair(self.db, req["code"], req.get("name") or "Phone")
            except ValueError as err:
                return self._send(str(err).encode(), "text/plain", 403)
            return self._json(out)
        if what == "revoke":
            if not isinstance(req.get("id"), str):
                return self._send(b"bad request", "text/plain", 400)
            return self._json({"ok": True}) if phone.revoke(self.db, req["id"]) else self._send(b"no such phone", "text/plain", 404)
        if self.remote is None:
            return self._send(b"Your phone can't reach this computer yet. Stop soloyolo and start it with: python -m spike serve --phone",
                              "text/plain", 409)
        url = self.remote.get("url")
        if not url:
            return self._send(b"Couldn't tell this computer's address. Start soloyolo with --url http://<address>:8765",
                              "text/plain", 409)
        code = phone.new_code(self.db)
        deep = phone.link(url, code)
        return self._json({"code": code, "url": url, "link": deep, "expires_in": phone.CODE_TTL,
                           "qr": ["".join("1" if v else "0" for v in row) for row in qr.matrix(deep)]})

    def _merge(self, length: int, undo: bool) -> None:
        """Your answer to "same person?", or taking a yes back. A pair soloyolo asked about, or, with `picked`, two
        people you chose yourself ("Same person as..." on a person's page): both must still be people with a chat."""
        try:
            req = json.loads(self.rfile.read(length))
            if undo:
                log_id = req["log_id"]
                if not isinstance(log_id, int):
                    raise ValueError
            else:
                a, b, same, picked = req["a"], req["b"], req["same"], req.get("picked", False)
                if not (isinstance(a, int) and isinstance(b, int) and a != b and isinstance(same, bool)
                        and isinstance(picked, bool)):
                    raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        store = Store(self.db)
        try:
            if undo:
                try:
                    identity.undo(store.conn, log_id)
                except ValueError as err:
                    return self._send(str(err).encode(), "text/plain", 409)
                return self._json({"ok": True})
            if picked:  # merged away people keep their row but lose every handle
                if any(not store.conn.execute("SELECT 1 FROM handle WHERE person_id = ?", (x,)).fetchone() for x in (a, b)):
                    return self._send(b"no such person", "text/plain", 404)
            elif not store.conn.execute("SELECT 1 FROM merge_suggestion WHERE a = ? AND b = ? AND state = 'open'",
                                        (min(a, b), max(a, b))).fetchone():
                return self._send(b"no such suggestion", "text/plain", 404)
            if same:
                lid = identity.accept(store.conn, a, b)
                kept = store.conn.execute("SELECT kept FROM merge_log WHERE id = ?", (lid,)).fetchone()[0]
                return self._json({"ok": True, "log_id": lid, "kept": kept})
            identity.reject(store.conn, a, b)
            return self._json({"ok": True})
        finally:
            store.close()

    def _live(self, what: str) -> None:
        # From the Chrome extension, so the Origin is chrome-extension://. The pairing token stands in for the
        # same-origin check: a web page can't send an Authorization header here without a preflight we never answer.
        origin = self.headers.get("Origin")
        if origin is not None and not origin.startswith("chrome-extension://"):
            return self._send(b"forbidden origin", "text/plain", 403)
        if not live.authorized(self.db, self.headers.get("Authorization")):
            return self._send(b"not paired: run python -m spike linkedin-token", "text/plain", 401)
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self._send(b"json only", "text/plain", 415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if not 0 < length <= live.MAX_BODY:
            return self._send(b"bad length", "text/plain", 400)
        try:
            body = json.loads(self.rfile.read(length))
            if body == {"ping": True}:  # the extension checks it's paired before spending a network's requests
                return self._json({"ok": True})
            if what == "status":  # the extension's own view: a network switched on or off, or why it stopped
                live.report(self.db, body)
                return self._json({"ok": True})
            network, res = live.parse(body, "linkedin" if what == "linkedin" else None)
        except ValueError as err:
            return self._send(str(err).encode(), "text/plain", 400)
        store = Store(self.db)
        try:
            summary = live.save(store, network, res)
        finally:
            store.close()
        you = body["me"].get("name") or body["me"].get("username")
        live.record(self.db, network, ok=time.time(), summary=summary, error=None, enabled=True,
                    **({"you": you} if isinstance(you, str) else {}))
        self._json({"ok": True, "network": network, "summary": summary, "notes": res.notes})

    def _json(self, data) -> None:
        self._send(json.dumps(data).encode(), "application/json")


def serve(db: str, port: int = 8765, phone_on: bool = False, bind: str | None = None, url: str | None = None) -> None:
    remote = None
    if phone_on:
        how = "given"
        if not url:
            url, how = phone.guess_url(port)
        remote = {"url": url.rstrip("/") if url else None, "how": how}
        phone.set_url(db, remote["url"])
    host = bind or ("0.0.0.0" if phone_on else "127.0.0.1")
    httpd = ThreadingHTTPServer((host, port), partial(Handler, db=db, port=port, remote=remote))
    print(f"soloyolo viewer on http://127.0.0.1:{port}  (Ctrl-C to stop)")
    if remote:
        print(phone.banner(db, remote["url"], remote["how"]))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
