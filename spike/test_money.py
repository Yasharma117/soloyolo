"""python -m unittest spike.test_money  (offline: money in any currency, read but never converted)"""
import tempfile
import time
import unittest
from pathlib import Path

from spike.priority import is_money
from spike.sms import amounts, is_money_item, money_amounts
from spike.store import Store


class MoneyAmountsTest(unittest.TestCase):
    def test_other_currencies_and_size_words(self):
        cases = {
            "Send Arjun $40 for the domain": [("USD", 40.0)],
            "€1.2k deposit for the flat in Lisbon": [("EUR", 1200.0)],
            "Lend Meera 5 lakh for the flat": [("INR", 500000.0)],
            "£300 for the tickets": [("GBP", 300.0)],
            "Rs 1.5 cr for the plot": [("INR", 15000000.0)],
            "₹14,500 rent": [("INR", 14500.0)],
            "₹2,00,000 by Friday": [("INR", 200000.0)],
            "₹5L for the car": [("INR", 500000.0)],
            "USD 2M round": [("USD", 2000000.0)],
            "US$15 a month": [("USD", 15.0)],
            "$40/month for the server.": [("USD", 40.0)],
            "2 crore for the house": [("INR", 20000000.0)],
        }
        for text, want in cases.items():
            self.assertEqual(money_amounts(text), want, text)

    def test_refuses_numbers_that_are_not_money(self):
        for text in ["a 5k run on Saturday?", "2k25 plans", "call me on +91 98765 43210", "5L water can",
                     "meet at 5:30", "echo $HOME", "flight at 15:10 Hrs 1500", "the 3k pages of notes"]:
            self.assertEqual(money_amounts(text), [], text)
            self.assertFalse(is_money(text), text)

    def test_ranking_tags_other_currencies_as_money(self):
        for text in ["Pay Arjun back $40", "Send €1.2k for the deposit", "Return the 5 lakh"]:
            self.assertTrue(is_money(text), text)

    def test_foreign_amounts_never_match_rupee_payments(self):
        # No conversion: "$40" must not close an item on a ₹40 bank alert, and a lakh is read whole.
        self.assertEqual(amounts("Pay $40 for the domain", bare=True), set())
        self.assertEqual(amounts("€1.2k for the deposit"), set())
        self.assertEqual(amounts("Send ₹50 lakh", bare=True), {5000000.0})
        self.assertEqual(amounts("Return the 5 lakh"), {500000.0})
        self.assertEqual(amounts("2.7k meds aur 700 cab"), {2700.0})  # the old Hinglish shorthand still matches
        self.assertFalse(is_money_item(dict(action="Send $40 for the domain", source_text="$40 ok?")))
        self.assertTrue(is_money_item(dict(action="Return the 5 lakh", source_text="")))

    def test_a_dollar_item_never_takes_a_rupee_sum_from_a_nearby_message(self):
        from spike.sms import candidate_amounts
        item = dict(action="Pay $40 for the tickets", source_text="can you pay $40 for the tickets")
        self.assertEqual(candidate_amounts(item, ["the cab was ₹450"]), set())
        self.assertEqual(candidate_amounts(dict(action="Pay me back", source_text="pay me back"), ["the cab was ₹450"]), {450.0})


class MoneyRankTest(unittest.TestCase):
    def test_dollar_item_gets_the_money_reason(self):
        from spike import priority
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        st = Store(Path(tmp.name) / "s.db")
        self.addCleanup(st.close)
        now = time.time()
        Msg = type("M", (), {})
        rows = []
        for i in range(4):
            m = Msg(); m.guid, m.handle, m.ts, m.from_me, m.text = f"a{i}", "arjun", now - 86400 * (4 - i), i % 2 == 0, f"a {i}"
            rows.append(m)
        st.add_messages("x", rows, {"arjun": "Arjun"})
        pid = st.people()[0]["id"]
        thread = st.thread(pid)
        st.replace_extraction(pid, [
            dict(kind="promise", owner="me", action="Send Arjun $40 for the domain", due=None, status="open",
                 source_message_id=thread[1]["id"]),
            dict(kind="promise", owner="me", action="Do a 5k run with Arjun", due=None, status="open",
                 source_message_id=thread[2]["id"])], [], "heuristic")
        reasons = {c["action"]: c["reasons"] for c in priority.rank(st, now)}
        self.assertIn("money", reasons["Send Arjun $40 for the domain"])
        self.assertNotIn("money", reasons["Do a 5k run with Arjun"])


if __name__ == "__main__":
    unittest.main()
