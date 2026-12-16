"""python -m unittest spike.test_settled  (offline; synthetic chats only, never a model)"""
import contextlib
import io
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from datetime import datetime
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

from spike import settled
from spike.__main__ import main as cli
from spike.test_nudge import Chats, DAY


class SettledTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "s.db"
        self.c = Chats(self.path)
        self.c.NOW = time.time()
        self.st = self.c.st

    def tearDown(self):
        self.st.close()
        self.tmp.cleanup()

    def rohan(self, gap_days: float = 9, again: str = "bhai rent agreement scan bhej do please",
              action: str = "Send Rohan the rent agreement scan") -> tuple[int, int, int]:
        """Rohan asks for the scan, you send it, and `gap_days` later the same ask is read again."""
        first = self.c.say("rohan", gap_days + 3, False, "Rent agreement ka scan bhej dena, broker maang raha hai")
        sent = self.c.say("rohan", gap_days + 2, True, "sent the scan")
        new = self.c.say("rohan", 1, False, again)
        self.c.items("rohan",
                     dict(action="Send Rohan the rent agreement scan", source_message_id=first, status="done", done_message_id=sent),
                     dict(action=action, source_message_id=new))
        return self.c.pid("rohan"), first, new

    def item(self, pid: int, src: int) -> dict:
        p = next(p for p in self.st.people() if p["id"] == pid)
        return next(c for c in p["commitments"] if c["source_message_id"] == src)

    def test_repeat_gets_a_suggestion_and_stays_open(self):
        pid, first, new = self.rohan()
        written = settled.run(self.st)
        self.assertEqual(len(written), 1)
        c = self.item(pid, new)
        closed = datetime.fromtimestamp(self.c.NOW - 11 * DAY)
        self.assertEqual(c["suggestion"], f"You answered this on {closed.day} {closed:%b}")
        self.assertEqual(c["suggestion_item"], first)  # the closed item, for "Show me"
        self.assertEqual((c["status"], c["resolved_by"]), ("open", None))  # suggested, never closed
        self.assertTrue(self.st.is_open(c))
        self.assertEqual(settled.run(self.st), [])  # once is enough
        self.assertIsNone(self.item(pid, first)["suggestion_item"])

    def test_too_old_or_another_thing_is_left_alone(self):
        pid, _, new = self.rohan(gap_days=20)
        self.assertEqual(settled.run(self.st), [])
        self.st.conn.execute("DELETE FROM commitment")
        pid, _, new = self.rohan(again="can you send the electricity bill", action="Send Rohan the electricity bill")
        self.assertEqual(settled.run(self.st), [])
        self.assertIsNone(self.item(pid, new)["suggestion"])

    def test_your_mark_wins_and_a_bank_sms_outranks_it(self):
        pid, _, new = self.rohan()
        self.st.resolve(pid, new, "me", "open", "you")  # "Still open", before or after: never asked again
        self.assertEqual(settled.run(self.st), [])
        self.st.unresolve(pid, new, "me")
        settled.run(self.st)
        self.assertIsNotNone(self.item(pid, new)["suggestion_item"])
        self.assertTrue(self.st.resolve(pid, new, "me", "done", "sms", evidence="₹950 debited"))
        self.assertEqual(self.item(pid, new)["status"], "done")
        self.assertIsNone(self.item(pid, new)["suggestion_item"])

    def test_muted_and_their_own_items(self):
        pid, _, _ = self.rohan()
        self.st.mute(pid)
        self.assertEqual(settled.run(self.st), [])
        self.st.unmute(pid)
        asked = self.c.say("meera", 8, True, "will you send the goa photos")
        sent = self.c.say("meera", 7, False, "[photo] goa photos")
        again = self.c.say("meera", 2, True, "send the goa photos na")
        self.c.items("meera", dict(owner="them", action="Send the Goa photos", source_message_id=asked, status="done", done_message_id=sent),
                     dict(owner="them", action="Send the Goa photos", source_message_id=again))
        said = {new["name"]: text for new, _, text in settled.run(self.st)}
        self.assertTrue(said["Meera"].startswith("Meera answered this on "))

    def test_cli_close_settled_is_opt_in(self):
        self.rohan()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli(["--db", str(self.path), "close"])
        self.assertNotIn("maybe answered", out.getvalue())
        with contextlib.redirect_stdout(out):
            cli(["--db", str(self.path), "close", "--settled"])
        self.assertIn("maybe answered: Rohan: Send Rohan the rent agreement scan", out.getvalue())

    def test_eval_finds_no_false_match_between_different_things(self):
        from spike.eval.settled import score
        r = score(settled.ACTION_MIN, settled.TEXT_MIN)
        self.assertGreater(r["cross"], 1000)
        self.assertEqual(r["cross_fp"], [])


class MergeWithTest(unittest.TestCase):
    """"Same person as...": two people you picked yourself, not a pair soloyolo suggested."""

    def test_picked_pair_merges_and_undoes(self):
        from spike.server import Handler
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name) / "s.db"
        c = Chats(path)
        c.NOW = time.time()
        c.say("ivy", 3, True, "I'll send the slides")
        c.say("ivy", 2, False, "thanks")
        c.say("ivy-work", 1, False, "hi from my work number")
        st = c.st
        ivy, work = c.pid("ivy"), c.pid("ivy-work")
        st.close()
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: None)
        port = httpd.server_address[1]
        httpd.RequestHandlerClass = partial(Handler, db=str(path), port=port)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{port}"
        get = lambda p: json.loads(urllib.request.urlopen(base + p).read())

        def post(p, body):
            req = urllib.request.Request(base + p, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as err:
                return err.code, None
        try:
            self.assertEqual(post("/api/merge", {"a": ivy, "b": work, "same": True})[0], 404)  # not suggested, not picked
            self.assertEqual(post("/api/merge", {"a": ivy, "b": ivy, "same": True, "picked": True})[0], 400)
            self.assertEqual(post("/api/merge", {"a": ivy, "b": work, "same": True, "picked": "yes"})[0], 400)
            self.assertEqual(post("/api/merge", {"a": ivy, "b": 999, "same": True, "picked": True})[0], 404)
            code, body = post("/api/merge", {"a": work, "b": ivy, "same": True, "picked": True})
            self.assertEqual(code, 200)
            self.assertEqual(body["kept"], ivy)  # the chat with more messages stays
            self.assertEqual(len(get(f"/api/thread/{ivy}")), 3)
            self.assertEqual(post("/api/merge", {"a": work, "b": ivy, "same": True, "picked": True})[0], 404)  # merged away
            self.assertEqual(post("/api/merge/undo", {"log_id": body["log_id"]})[0], 200)
            self.assertEqual(len(get(f"/api/thread/{ivy}")), 2)
            self.assertEqual(len(get(f"/api/thread/{work}")), 1)
            self.assertEqual(get("/api/merges"), [])  # undone: a no, never suggested back
        finally:
            httpd.shutdown()
            httpd.server_close()
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
