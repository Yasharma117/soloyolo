"""python -m unittest spike.test_notes_track  (offline; never calls a model)

Items you track by hand, the log of your marks (how many times you snoozed something) and private notes."""
import json
import re
import sqlite3
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from spike.extract import Commitment, Extraction, HeuristicExtractor, _stdin
from spike.store import SCHEMA, Store

NOTE = "secret-note-qx7: going through a divorce, don't bring up the wedding"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "s.db"
        self.st = Store(self.db)
        self.now = time.time()
        self.n = 0

    def tearDown(self):
        self.st.close()
        self.tmp.cleanup()

    def add(self, handle, ago, text, me=False):
        M = type("M", (), {})
        m = M()
        self.n += 1
        m.guid, m.handle, m.ts, m.from_me, m.text = f"g{self.n}", handle, self.now - ago, me, text
        self.st.add_messages("whatsapp", [m], {handle: handle.title()})
        return self.st.newest_id(self.pid(handle))

    def pid(self, handle):
        return next(p["id"] for p in self.st.people() if p["name"] == handle.title())

    def items(self, handle):
        return next(p["commitments"] for p in self.st.people() if p["name"] == handle.title())


class HandAddedTest(Base):
    def setUp(self):
        super().setUp()
        self.ask = self.add("sam", 7200, "can you send me the lease?")
        self.mine = self.add("sam", 7000, "will drop the keys at yours on saturday", me=True)
        self.sam = self.pid("sam")

    def read(self, rows):
        self.st.replace_extraction(self.sam, [dict(kind="promise", owner=o, action=a, due=None, status="open",
                                                   source_message_id=s, done_message_id=None) for o, a, s in rows], [], "model")

    def test_a_reread_keeps_what_you_added(self):
        self.read([("me", "Send Sam the lease", self.ask)])
        self.st.add_item(self.sam, self.mine, "me", "  Drop the keys at  Sam's on Saturday ")
        got = {(c["action"], c["origin"], c["extractor"]) for c in self.items("sam")}
        self.assertEqual(got, {("Send Sam the lease", "read", "model"), ("Drop the keys at Sam's on Saturday", "you", "you")})
        self.read([])  # a re-read that finds nothing: the read's item goes, yours stays
        self.assertEqual([c["action"] for c in self.items("sam")], ["Drop the keys at Sam's on Saturday"])
        self.read([("me", "Drop off the keys", self.mine)])  # a read that now finds yours: still one item, yours
        self.assertEqual([(c["action"], c["origin"]) for c in self.items("sam")], [("Drop the keys at Sam's on Saturday", "you")])
        self.assertEqual(self.items("sam")[0]["status"], "open")
        self.assertEqual(len(self.st.open_items()), 1)

    def test_add_item_guards(self):
        other = self.add("ravi", 100, "see you")
        with self.assertRaises(LookupError):
            self.st.add_item(self.sam, other, "me", "Something")  # not Sam's message
        with self.assertRaises(ValueError):
            self.st.add_item(self.sam, self.mine, "us", "Something")
        with self.assertRaises(ValueError):
            self.st.add_item(self.sam, self.mine, "me", "   ")
        with self.assertRaises(ValueError):
            self.st.add_item(self.sam, self.mine, "me", "x" * 201)
        self.st.add_item(self.sam, self.ask, "them", "Sam waits on the lease", kind="ask")
        with self.assertRaises(ValueError):
            self.st.add_item(self.sam, self.ask, "them", "Again")  # already tracked
        self.read([("me", "Send Sam the lease", self.ask)])
        with self.assertRaises(ValueError):
            self.st.add_item(self.sam, self.ask, "me", "Send the lease")  # the read already tracks it

    def test_a_full_pass_never_shows_the_reader_your_items_and_keeps_them(self):
        from spike.__main__ import extract
        self.st.add_item(self.sam, self.mine, "me", "Drop the keys at Sam's on Saturday")
        seen = []

        class Fake(HeuristicExtractor):
            remote = False
            name = "fake"

            def extract(self, thread, prior=None):
                seen.append(prior)
                return Extraction(commitments=[], topics=[])
        with mock.patch("sys.stdout"):
            extract(self.st, "heuristic", 1000, ex=Fake())
        self.assertEqual(seen, [None])  # no earlier items from a read, and yours aren't shown as one
        self.assertEqual([c["origin"] for c in self.items("sam")], ["you"])

    def test_marks_work_on_it_like_any_item(self):
        self.st.add_item(self.sam, self.mine, "me", "Drop the keys")
        self.assertTrue(self.st.resolve(self.sam, self.mine, "me", "done", "you"))
        self.read([])
        self.assertEqual((self.items("sam")[0]["status"], self.items("sam")[0]["resolved_by"]), ("done", "you"))


class MigrationTest(unittest.TestCase):
    def test_an_older_store_gains_the_column_and_tables_and_keeps_its_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "old.db"
            old = re.sub(r"\('promise', 'ask'\)\),([^\n]*)\n  origin TEXT[^\n]*", r"('promise', 'ask'))\1", SCHEMA)
            old = re.sub(r"CREATE TABLE IF NOT EXISTS (resolution_log|note) \(.*?\n\);", "", old, flags=re.S)
            old = old.replace("CREATE INDEX IF NOT EXISTS resolution_log_item ON resolution_log(source_message_id, owner);", "")
            self.assertNotIn("origin", old)
            conn = sqlite3.connect(db)
            conn.executescript(old)
            conn.execute("INSERT INTO person(id, display_name) VALUES (1, 'Sam')")
            conn.execute("INSERT INTO message(id, network, remote_id, person_id, ts, from_me, text) VALUES (1, 'x', 'a', 1, 1, 1, 'hi')")
            conn.execute("INSERT INTO commitment(person_id, owner, action, status, source_message_id, extractor)"
                         " VALUES (1, 'me', 'Say hi', 'open', 1, 'model')")
            conn.commit()
            conn.close()
            st = Store(db)
            try:
                c = st.people()[0]["commitments"][0]
                self.assertEqual((c["action"], c["origin"], c["snooze_count"]), ("Say hi", "read", 0))
                st.set_note(1, "kept")
                self.assertEqual(st.note(1)["text"], "kept")
                st.close()
                st = Store(db)  # opening again changes nothing
                self.assertEqual(st.people()[0]["commitments"][0]["origin"], "read")
            finally:
                st.close()

    def test_a_snooze_from_before_the_upgrade_still_counts_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "old.db"
            old = re.sub(r"\('promise', 'ask'\)\),([^\n]*)\n  origin TEXT[^\n]*", r"('promise', 'ask'))\1", SCHEMA)
            old = re.sub(r"CREATE TABLE IF NOT EXISTS (resolution_log|note) \(.*?\n\);", "", old, flags=re.S)
            old = old.replace("CREATE INDEX IF NOT EXISTS resolution_log_item ON resolution_log(source_message_id, owner);", "")
            conn = sqlite3.connect(db)
            conn.executescript(old)
            conn.execute("INSERT INTO person(id, display_name) VALUES (1, 'Sam')")
            conn.execute("INSERT INTO message(id, network, remote_id, person_id, ts, from_me, text) VALUES (1, 'x', 'a', 1, 1, 1, 'hi')")
            conn.execute("INSERT INTO commitment(person_id, owner, action, status, source_message_id, extractor)"
                         " VALUES (1, 'me', 'Say hi', 'open', 1, 'model')")
            conn.execute("INSERT INTO resolution(person_id, source_message_id, owner, state, until, decided_by, at)"
                         " VALUES (1, 1, 'me', 'snoozed', ?, 'you', ?)", (time.time() + 86400, time.time() - 60))
            conn.commit()
            conn.close()
            for _ in range(2):  # the server and a read both open it: logged once
                st = Store(db)
                try:
                    self.assertEqual(st.people()[0]["commitments"][0]["snooze_count"], 1)
                    self.assertEqual(st.conn.execute("SELECT COUNT(*) FROM resolution_log").fetchone()[0], 1)
                finally:
                    st.close()


class ResolutionLogTest(Base):
    def setUp(self):
        super().setUp()
        self.src = self.add("sam", 7200, "I'll send the lease", me=True)
        self.sam = self.pid("sam")
        self.st.replace_extraction(self.sam, [dict(kind="promise", owner="me", action="Send the lease", due=None,
                                                   status="open", source_message_id=self.src, done_message_id=None)], [], "m")

    def count(self):
        return self.items("sam")[0]["snooze_count"]

    def test_every_mark_is_appended_and_snoozes_are_counted(self):
        self.assertEqual(self.count(), 0)
        self.st.resolve(self.sam, self.src, "me", "snoozed", "you", until=time.time() + 60)
        self.st.resolve(self.sam, self.src, "me", "open", "you")  # still on
        self.st.resolve(self.sam, self.src, "me", "snoozed", "you", until=time.time() + 60)
        self.assertEqual(self.count(), 2)
        states = [r[0] for r in self.st.conn.execute("SELECT state FROM resolution_log ORDER BY id")]
        self.assertEqual(states, ["snoozed", "open", "snoozed"])
        self.assertEqual(self.st.conn.execute("SELECT COUNT(*) FROM resolution").fetchone()[0], 1)  # still one decision

    def test_an_undone_snooze_does_not_count_and_signals_never_do(self):
        self.st.resolve(self.sam, self.src, "me", "snoozed", "you", until=time.time() + 60)
        self.st.unresolve(self.sam, self.src, "me")  # Undo on the toast
        self.assertEqual(self.count(), 0)
        self.st.resolve(self.sam, self.src, "me", "suggested", "closure", evidence="maybe")
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.st.conn.execute("SELECT COUNT(*) FROM resolution_log").fetchone()[0], 3)

    def test_the_count_follows_a_rekeyed_item(self):
        self.st.resolve(self.sam, self.src, "me", "snoozed", "you", until=time.time() + 60)
        new = self.add("sam", 60, "sending the lease tonight", me=True)
        self.st.rekey(self.sam, (self.src, "me"), (new, "me"))
        self.st.replace_extraction(self.sam, [dict(kind="promise", owner="me", action="Send the lease", due=None,
                                                   status="open", source_message_id=new, done_message_id=None)], [], "m")
        self.assertEqual(self.count(), 1)

    def test_undoing_a_signals_mark_keeps_your_earlier_snooze(self):
        # A re-read moves your snoozed item onto a key a closure guess already holds: the guess stays current.
        self.st.resolve(self.sam, self.src, "me", "snoozed", "you", until=time.time() + 60)
        new = self.add("sam", 60, "sending the lease tonight", me=True)
        self.st.resolve(self.sam, new, "me", "suggested", "closure", evidence="maybe")
        self.st.rekey(self.sam, (self.src, "me"), (new, "me"))
        self.st.replace_extraction(self.sam, [dict(kind="promise", owner="me", action="Send the lease", due=None,
                                                   status="open", source_message_id=new, done_message_id=None)], [], "m")
        self.st.unresolve(self.sam, new, "me")  # Undo takes back the guess, not your snooze
        self.assertEqual(self.count(), 1)


class NoteTest(Base):
    def setUp(self):
        super().setUp()
        self.src = self.add("sam", 7200, "can you send the lease?")
        self.sam = self.pid("sam")

    def test_one_note_per_person_that_can_expire(self):
        self.assertIsNone(self.st.note(self.sam))
        self.st.set_note(self.sam, "  first  ")
        self.st.set_note(self.sam, "second")
        self.assertEqual(self.st.note(self.sam)["text"], "second")
        self.assertEqual(self.st.conn.execute("SELECT COUNT(*) FROM note").fetchone()[0], 1)
        self.st.set_note(self.sam, "")
        self.assertIsNone(self.st.note(self.sam))
        self.st.set_note(self.sam, "for a week", expires_at=time.time() + 7 * 86400)
        self.assertEqual(self.st.note(self.sam)["text"], "for a week")
        self.assertIsNone(self.st.note(self.sam, now=time.time() + 8 * 86400))
        self.assertEqual(self.st.conn.execute("SELECT COUNT(*) FROM note").fetchone()[0], 0)  # gone, not hidden
        with self.assertRaises(ValueError):
            self.st.set_note(self.sam, "x" * (Store.NOTE_MAX + 1))

    def test_a_note_never_reaches_a_model(self):
        """What a reader, a re-read and the closure pass are sent, and the morning message, never hold a note."""
        from spike import closure, daily
        from spike.__main__ import extract
        self.st.set_note(self.sam, NOTE)
        sent = []

        class Fake(HeuristicExtractor):
            remote = False
            name = "fake"

            def extract(self, thread, prior=None):
                sent.append(_stdin(thread, prior))
                ask = Commitment(kind="ask", owner="me", action="Send Sam the lease", due=None, status="open",
                                 source_message_id=thread[0]["id"], done_message_id=None)
                return Extraction(commitments=[ask], topics=[])
        with mock.patch("sys.stdout"):
            extract(self.st, "heuristic", 1000, ex=Fake())
            self.add("sam", 60, "any update?")
            extract(self.st, "heuristic", 1000, changed=True, context=5, ex=Fake())  # a re-read, with earlier items
        self.assertEqual(len(sent), 2)
        self.assertIn("earlier_items", sent[1])

        class Closer:
            name = "fake-closer"

            def __init__(self):
                self.sent = []

            def ask(self, system, prompt, stdin, schema):
                self.sent.append(system + prompt + stdin)
                return schema.model_validate({"closures": []})
        closer = Closer()
        closure.run(self.st, closer, other_chats=True)
        out = daily.digest(self.st) + daily.digest(self.st, fmt="telegram")
        for text in [*sent, *closer.sent, out, json.dumps(self.st.people()), json.dumps(self.st.open_items())]:
            self.assertNotIn("secret-note-qx7", text)

    def test_a_merge_carries_the_note_and_undo_puts_it_back(self):
        from spike import identity
        self.add("sam2", 100, "hey")
        other = self.pid("sam2")
        self.st.set_note(other, "met at the trek", expires_at=time.time() + 86400)
        lid = identity.merge(self.st.conn, self.sam, other, "you", "you")
        self.assertEqual(self.st.note(self.sam)["text"], "met at the trek")
        self.assertIsNone(self.st.note(other))
        identity.undo(self.st.conn, lid)
        self.assertEqual((self.st.note(self.sam), self.st.note(other)["text"]), (None, "met at the trek"))
        self.st.set_note(self.sam, "owes me a book")
        lid = identity.merge(self.st.conn, self.sam, other, "you", "you")
        self.assertEqual(self.st.note(self.sam)["text"], "owes me a book\n\nmet at the trek")
        self.assertIsNone(self.st.note(self.sam)["expires_at"])  # one of them never expires: neither does the pair
        identity.undo(self.st.conn, lid)
        self.assertEqual((self.st.note(self.sam)["text"], self.st.note(other)["text"]), ("owes me a book", "met at the trek"))

    def test_a_merge_never_brings_back_an_expired_note(self):
        from spike import identity
        self.add("sam2", 100, "hey")
        other = self.pid("sam2")
        self.st.set_note(self.sam, "owes me a book")
        self.st.set_note(other, "only for the trip", expires_at=time.time() + 60)
        self.st.conn.execute("UPDATE note SET expires_at = ? WHERE person_id = ?", (time.time() - 1, other))  # expired, unread
        self.st.conn.commit()
        identity.merge(self.st.conn, self.sam, other, "you", "you")
        self.assertEqual(self.st.note(self.sam)["text"], "owes me a book")
        self.assertIsNone(self.st.note(self.sam)["expires_at"])

    def test_only_the_store_and_the_api_touch_the_note_table(self):
        """A guard for later code: nothing else in spike/ reads notes, so nothing can put one in a prompt."""
        uses = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN|TABLE)\s+note\b|\.(?:set_)?note\(|/api/note", re.I)
        allowed = {"store.py", "server.py", "identity.py"}  # identity: a merge carries the note to the kept card
        spike = Path(__file__).parent
        found = {p.name for p in spike.glob("*.py") if not p.name.startswith("test_") and uses.search(p.read_text())}
        self.assertTrue({"store.py", "server.py"} <= found)
        self.assertEqual(found - allowed, set())


class ApiTest(Base):
    def setUp(self):
        super().setUp()
        self.ask = self.add("sam", 7200, "can you send me the lease?")
        self.mine = self.add("sam", 7000, "will drop the keys on saturday", me=True)
        self.other = self.add("ravi", 100, "see you")
        self.sam = self.pid("sam")
        from spike.server import Handler
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: None)
        self.port = self.httpd.server_address[1]
        self.httpd.RequestHandlerClass = partial(Handler, db=str(self.db), port=self.port)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        super().tearDown()

    def call(self, path, body=None, **headers):
        h = {"Content-Type": "application/json", **headers} if body is not None else headers
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", headers=h, method="POST" if body is not None else "GET",
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_track_an_item(self):
        good = {"person_id": self.sam, "source_message_id": self.mine, "owner": "me", "action": "Drop the keys on Saturday"}
        self.assertEqual(self.call("/api/item", good, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.call("/api/item", {**good, "owner": "us"})[0], 400)
        self.assertEqual(self.call("/api/item", {**good, "person_id": True})[0], 400)
        self.assertEqual(self.call("/api/item", {**good, "action": ""})[0], 400)
        self.assertEqual(self.call("/api/item", {**good, "action": "x" * 201})[0], 400)
        self.assertEqual(self.call("/api/item", {**good, "kind": "wish"})[0], 400)
        self.assertEqual(self.call("/api/item", [good])[0], 400)
        self.assertEqual(self.call("/api/item", {**good, "source_message_id": self.other})[0], 404)
        self.assertEqual(self.items("sam"), [])  # nothing above wrote anything
        status, item = self.call("/api/item", good)
        self.assertEqual(status, 200)
        self.assertEqual({k: item[k] for k in ("person_id", "name", "source_message_id", "owner", "kind", "action", "status",
                                               "origin", "snooze_count", "snoozed", "dismissed", "live")},
                         {"person_id": self.sam, "name": "Sam", "source_message_id": self.mine, "owner": "me", "kind": "promise",
                          "action": "Drop the keys on Saturday", "status": "open", "origin": "you", "snooze_count": 0,
                          "snoozed": False, "dismissed": False, "live": item["live"]})
        self.assertEqual(item["source_text"], "will drop the keys on saturday")
        self.assertEqual(self.call("/api/item", good)[0], 409)
        _, person = self.call(f"/api/person/{self.sam}")
        self.assertEqual([c["origin"] for c in person["commitments"]], ["you"])

    def test_notes(self):
        self.assertEqual(self.call(f"/api/note/{self.sam}")[1]["text"], "")
        self.assertEqual(self.call("/api/note", {"person_id": 999, "text": "x"})[0], 404)
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": 5})[0], 400)
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": "x", "expires_at": time.time() - 5})[0], 400)
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": "x" * 2001})[0], 400)
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": "hi"}, Origin="https://evil.example")[0], 403)
        hindi = "मिलने पर शादी की बात मत करना। " * 60  # under 2,000 characters, over 4 KB of JSON
        status, saved = self.call("/api/note", {"person_id": self.sam, "text": hindi})
        self.assertEqual((status, saved["text"]), (200, hindi.strip()))
        self.assertEqual(self.call(f"/api/note/{self.sam}")[1]["text"], hindi.strip())
        status, saved = self.call("/api/note", {"person_id": self.sam, "text": "for now", "expires_at": time.time() + 86400})
        self.assertEqual((status, saved["text"]), (200, "for now"))
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": ""})[1]["text"], "")
        self.assertIsNone(self.st.note(self.sam))

    def test_snooze_count_through_the_api(self):
        self.call("/api/item", {"person_id": self.sam, "source_message_id": self.mine, "owner": "me", "action": "Drop the keys"})
        mark = {"person_id": self.sam, "source_message_id": self.mine, "owner": "me", "state": "snoozed", "days": 1}
        self.assertEqual(self.call("/api/mark", mark)[0], 200)
        self.assertEqual(self.call("/api/mark", {**mark, "state": "open"})[0], 200)
        self.assertEqual(self.call(f"/api/person/{self.sam}")[1]["commitments"][0]["snooze_count"], 1)

    def test_from_elsewhere_the_new_routes_need_a_paired_phone(self):
        from spike.server import Handler
        relayed = {"X-Forwarded-For": "100.64.0.9"}  # through a proxy: not this Mac
        self.assertEqual(self.call(f"/api/note/{self.sam}", **relayed)[0], 403)  # not started with --phone
        self.httpd.RequestHandlerClass = partial(Handler, db=str(self.db), port=self.port, remote={"url": None, "how": "none"})
        self.assertEqual(self.call(f"/api/note/{self.sam}", **relayed)[0], 401)
        self.assertEqual(self.call("/api/note", {"person_id": self.sam, "text": "x"}, **relayed)[0], 401)
        self.assertEqual(self.call("/api/item", {"person_id": self.sam, "source_message_id": self.mine, "owner": "me",
                                                 "action": "x"}, **relayed)[0], 401)
        self.assertIsNone(self.st.note(self.sam))
        self.assertEqual(self.items("sam"), [])


if __name__ == "__main__":
    unittest.main()
