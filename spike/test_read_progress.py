"""python -m unittest spike.test_read_progress  (offline: the read pass ticks off each chat, and Stop ends it after one)"""
import json
import os
import time
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from spike import setup, test_setup
from spike.store import Store


def chat(st, handle, name, t, lines):
    st.add_messages("whatsapp", [SimpleNamespace(guid=f"{handle}{i}", handle=handle, from_me=i % 2, ts=t - 3600 + i, text=x)
                                 for i, x in enumerate(lines)], {handle: name})


class ReadProgressTest(test_setup.SetupTest):
    # SetupTest's own tests run in their file; here only the ones below.
    test_link_shows_the_code_then_linked = test_not_built_says_what_to_run = None
    test_import_reads_an_export_from_downloads = test_read_turns_messages_into_promises = None
    test_telegram_asks_for_the_code_then_the_password = None

    def stop(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/read/stop", data=b"{}",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())

    def test_each_chat_ticks_off_with_its_new_items(self):
        st = Store(self.db)
        t = time.time()
        chat(st, "+919811111111", "Ivy Secretname", t, ["are you free", "yes", "can you send the deck", "I'll send the deck by Friday", "thanks"])
        chat(st, "+919833333333", "Raj", t, ["hey", "hi", "how was the trip", "good, the hills were lovely", "nice"])
        ivy = st.find_person("Ivy")[0][0]
        st.close()
        self.assertEqual(self.get()["read"]["chats"], [])
        self.assertEqual(self.post("read", {"extractor": "heuristic"})[0], 200)
        s = self.until(lambda s: s["read"]["state"] in ("done", "error"), seconds=20)["read"]
        self.assertEqual(s["state"], "done")
        self.assertEqual(len(s["chats"]), s["done"])
        by = {c["person_id"]: c for c in s["chats"]}
        self.assertGreaterEqual(by[ivy]["new"], 1)
        self.assertFalse(by[ivy]["failed"])
        self.assertEqual(sum(c["new"] for c in s["chats"]), len(s["new_keys"]))
        self.assertTrue(all(k.startswith(f"{ivy}:") for k in s["new_keys"]))
        self.assertEqual(s["new"], len(s["new_keys"]))
        self.assertFalse(s["stopped"])
        text = json.dumps(s)
        self.assertNotIn("Secretname", text)  # ids and counts: the app names the chat itself
        self.assertNotIn("deck", text)

    def test_stop_ends_the_pass_after_the_chat_in_hand(self):
        st = Store(self.db)
        t = time.time()
        for n in range(4):
            chat(st, f"+91980000000{n}", f"Friend {n}", t, ["hi", "hello", f"send me the photos {n}", "I'll send them tonight", "ok"])
        st.close()
        self.assertEqual(self.stop()[0], 200)  # nothing running: nothing to stop
        self.assertFalse(self.get()["read"]["stopping"])
        s = setup.get(self.db)
        s.reading.update(state="reading")  # stand in for a running pass, and see Stop leave its mark
        s.reader = SimpleNamespace(poll=lambda: None)
        code, out = self.stop()
        self.assertEqual(code, 200)
        self.assertTrue(out["read"]["stopping"])
        self.assertTrue((self.db.parent / ".extract.stop").exists())
        s.reader = None
        s.reading = dict(setup.IDLE_READ)
        # A real pass that finds the stop file reads no chat at all, says so, and leaves them unread.
        (self.db.parent / ".extract.stop").touch()
        with mock.patch.object(Path, "unlink"):  # keep it there past read()'s own clean-up
            self.assertEqual(self.post("read", {"extractor": "heuristic"})[0], 200)
            r = self.until(lambda x: x["read"]["state"] in ("done", "error"), seconds=20)
        self.assertEqual((r["read"]["state"], r["read"]["done"], r["read"]["stopped"]), ("done", 0, True))
        self.assertEqual(r["unread"], 4)

    def test_watch_stops_between_chats(self):
        from spike.__main__ import extract
        tmp = Path(self.tmp.name)
        st = Store(tmp / "w.db")
        t = time.time()
        for n in range(3):
            chat(st, f"+91970000000{n}", f"Pal {n}", t, ["hi", "hello", f"send the file {n}", "I'll send it tonight", "ok"])
        flag = tmp / "stop"
        seen = []

        class OneThenStop:
            name, remote = "heuristic", False

            def extract(self, thread):
                seen.append(thread[0]["id"])
                flag.touch()  # Stop pressed while this chat is read
                from spike.extract import HeuristicExtractor
                return HeuristicExtractor().extract(thread)

        with mock.patch.dict(os.environ, {"SOLOYOLO_STOP": str(flag)}):
            extract(st, "heuristic", 200, ex=OneThenStop())
        self.assertEqual(len(seen), 1)  # the chat in hand finished; the other two wait
        self.assertEqual(len(st.changed_ids()), 2)
        st.close()


if __name__ == "__main__":
    unittest.main()
