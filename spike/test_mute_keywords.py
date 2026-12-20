"""python -m unittest spike.test_mute_keywords  (offline: a muted chat is read only for the words you kept)"""
import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

from spike import priority
from spike.__main__ import extract
from spike.extract import Extraction, HeuristicExtractor
from spike.server import Handler
from spike.store import Store, says_any

LINES = ["hey, the wifi bill is with me", "ok", "send 4k for the wifi bill by Friday", "I'll send it tonight",
         "also the plumber is coming Tuesday", "I'll be home for the plumber", "Rent ₹14,500 by 5th please", "I'll pay the rent by 5th"]


class Spy:
    """An extractor that remembers every message it was handed, and finds a promise in each line of yours."""
    name, remote = "spy", True

    def __init__(self):
        self.seen: list[str] = []

    def extract(self, thread, prior=None):
        self.seen += [r["text"] for r in thread]
        self.prior = list(prior or [])
        return HeuristicExtractor().extract(thread)


class MuteKeywordsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "s.db"
        self.st = Store(self.db)
        t = time.time() - 3600
        self.st.add_messages("whatsapp", [SimpleNamespace(guid=f"f{i}", handle="+919800000001", from_me=i % 2, ts=t + i, text=x)
                                          for i, x in enumerate(LINES)], {"+919800000001": "Flat group"})
        self.pid = self.st.people()[0]["id"]

    def tearDown(self):
        self.st.close()
        self.tmp.cleanup()

    def test_words_match_whole_words_and_signs(self):
        self.assertTrue(says_any("Rent ₹14,500", ["rent"]))
        self.assertFalse(says_any("my parents are here", ["rent"]))
        self.assertTrue(says_any("₹500 bhej", ["₹"]))
        self.assertTrue(says_any("hey YASH", ["Yash"]))
        self.assertFalse(says_any(None, ["rent"]))

    def test_keywords_are_cleaned_and_only_count_while_muted(self):
        self.assertEqual(self.st.set_mute_keywords(self.pid, [" rent ", "Rent", "", "₹", "x" * 60]), ["rent", "₹", "x" * 40])
        self.assertEqual(self.st.mute_keywords(), {})  # not muted: no words to catch
        self.st.mute(self.pid, "muted in the app")
        self.assertEqual(self.st.mute_keywords(), {self.pid: ["rent", "₹", "x" * 40]})
        self.st.unmute(self.pid)
        self.st.mute(self.pid)
        self.assertEqual(self.st.mute_keywords(), {})  # unmuting forgets them

    def test_muted_text_without_a_word_never_reaches_the_reader(self):
        self.st.mute(self.pid)
        spy = Spy()
        extract(self.st, "heuristic", 200, ex=spy, changed=True)
        self.assertEqual(spy.seen, [])  # muted, no words: not read at all
        self.st.set_mute_keywords(self.pid, ["rent", "₹"])
        extract(self.st, "heuristic", 200, ex=spy, changed=True)
        self.assertEqual(spy.seen, [LINES[6], LINES[7]])  # only the lines that say rent or ₹
        actions = [c["action"] for c in self.st.items(self.pid)]
        self.assertTrue(actions)
        self.assertTrue(all("wifi" not in a and "plumber" not in a for a in actions))

    def test_items_found_before_the_mute_are_kept_but_not_sent(self):
        extract(self.st, "heuristic", 200, ex=Spy())  # read in full while not muted
        before = {c["source_message_id"] for c in self.st.items(self.pid)}
        self.assertGreater(len(before), 1)
        self.st.mute(self.pid)
        self.st.set_mute_keywords(self.pid, ["rent"])
        t = time.time()
        self.st.add_messages("whatsapp", [SimpleNamespace(guid=f"n{i}", handle="+919800000001", from_me=0, ts=t + i, text=x)
                                          for i, x in enumerate(["wifi guy comes at 5, be home", "rent goes up to ₹15,000 from December"])], {})
        spy = Spy()
        spy.extract = lambda thread, prior=None: (spy.seen.extend(r["text"] for r in thread) or
                                                 setattr(spy, "prior", list(prior or [])) or Extraction(commitments=[], topics=[]))
        extract(self.st, "heuristic", 200, ex=spy, changed=True, context=30)
        self.assertIn("rent goes up to ₹15,000 from December", spy.seen)
        self.assertTrue(all("rent" in x.lower() for x in spy.seen))
        self.assertTrue(all("rent" in (c.get("source_text") or "").lower() for c in spy.prior))
        self.assertEqual({c["source_message_id"] for c in self.st.items(self.pid)}, before)  # nothing lost

    def test_ranked_list_shows_only_items_with_a_word(self):
        extract(self.st, "heuristic", 200, ex=Spy())
        self.assertGreater(len(priority.rank(self.st)), 1)
        self.st.mute(self.pid)
        self.assertEqual(priority.rank(self.st), [])
        self.st.set_mute_keywords(self.pid, ["rent"])
        ranked = priority.rank(self.st)
        self.assertTrue(ranked)
        self.assertTrue(all(says_any(c["source_text"], ["rent"]) for c in ranked))

    def test_mute_endpoint_takes_words(self):
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: None)
        port = httpd.server_address[1]
        httpd.RequestHandlerClass = partial(Handler, db=str(self.db), port=port)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)

        def post(body):
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/mute", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as err:
                return err.code, None

        self.assertEqual(post({"person_id": self.pid, "mute": True, "keywords": "rent"})[0], 400)
        self.assertEqual(post({"person_id": self.pid, "mute": True, "keywords": [1]})[0], 400)
        code, out = post({"person_id": self.pid, "mute": True, "keywords": ["rent", "₹", "rent"]})
        self.assertEqual((code, out["keywords"]), (200, ["rent", "₹"]))
        person = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/person/{self.pid}").read())
        self.assertEqual((person["muted"], person["mute_keywords"]), (True, ["rent", "₹"]))
        self.assertNotIn("mute_keywords", [a["key"] for a in person["attributes"]])
        self.assertEqual(post({"person_id": self.pid, "mute": False})[0], 200)
        person = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/person/{self.pid}").read())
        self.assertEqual((person["muted"], person["mute_keywords"]), (False, []))
        post({"person_id": self.pid, "mute": True, "keywords": ["rent"]})
        code, out = post({"person_id": self.pid, "mute": True})  # muted again without words: none kept
        self.assertEqual((code, out["keywords"], self.st.mute_keywords()), (200, [], {}))


if __name__ == "__main__":
    unittest.main()
