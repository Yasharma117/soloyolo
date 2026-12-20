"""python -m unittest spike.test_jump_fields  (offline)

The phone's Jump to the message and "back Thu 18" read fields the server already sends; these pin that contract:
an item carries done_message_id and snoozed_until, Today's items carry the source id, and the message ids point into
that person's own thread (what /api/thread returns), so a tap on the quote or "Show me" always has a message to land on."""
import tempfile
import time
import unittest
from pathlib import Path

from spike import nudge, server
from spike.test_nudge import Chats

DAY = 86400


class JumpFieldsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = Chats(Path(self.tmp.name) / "s.db")
        self.st = self.c.st

    def tearDown(self):
        self.st.close()
        self.tmp.cleanup()

    def test_done_item_points_at_the_message_that_closed_it_in_the_same_thread(self):
        ask = self.c.say("priya", 2, False, "Send me your latest CV")
        sent = self.c.say("priya", 1.9, True, "Sent it to your mail")
        self.c.items("priya", dict(kind="ask", action="Send Priya your CV", status="done", source_message_id=ask,
                                   done_message_id=sent))
        pid = self.c.pid("priya")
        item = server.person(self.st, pid)["commitments"][0]
        self.assertEqual((item["source_message_id"], item["done_message_id"]), (ask, sent))
        thread = {r["id"] for r in self.st.thread(pid)}
        self.assertTrue({ask, sent} <= thread)

    def test_snoozed_item_says_when_it_comes_back(self):
        src = self.c.say("rohan", 1, False, "Agreement ka scan bhej dena")
        self.c.items("rohan", dict(action="Send Rohan the scan", source_message_id=src))
        pid = self.c.pid("rohan")
        until = time.time() + 7 * DAY
        self.st.resolve(pid, src, "me", "snoozed", "you", until=until)
        item = server.person(self.st, pid)["commitments"][0]
        self.assertTrue(item["snoozed"])
        self.assertAlmostEqual(item["snoozed_until"], until, places=3)
        self.st.unresolve(pid, src, "me")
        item = server.person(self.st, pid)["commitments"][0]
        self.assertEqual((item["snoozed"], item["snoozed_until"]), (False, None))

    def test_today_items_carry_the_fields(self):
        src = self.c.say("ma", 0.5, False, "21 ki ticket kara dena beta")
        self.c.items("ma", dict(action="Book Ma's ticket", source_message_id=src, due=Chats.due(1)))
        items = nudge.assess(self.st)
        self.assertTrue(items)
        for c in items:
            self.assertIn("done_message_id", c)
            self.assertIn("snoozed_until", c)
            self.assertIn(c["source_message_id"], {r["id"] for r in self.st.thread(c["person_id"])})


if __name__ == "__main__":
    unittest.main()
