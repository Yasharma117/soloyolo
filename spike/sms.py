"""Bank SMS as closing evidence: "send me ₹950" is done when the ₹950 credit alert arrives.

Reads an Android "SMS Backup & Restore" XML export (the usual way to get texts off an Android phone).
Only bank transaction alerts are kept: OTPs, offers, reminders, personal texts and anything else
are dropped while reading and never stored.

Matching is local and deterministic, no model involved: an open money item is closed by a payment
in the expected direction (money to you if they owe it, from you if you do), after the item was
made, for the same amount. No amount in the item, no match: a near miss stays open for you to tap.
"""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# --- parsing bank alerts ---------------------------------------------------------------------
_AMOUNT = r"(?:(?<![a-z])rs\.?|(?<![a-z])inr|₹)\s*([\d,]+(?:\.\d{1,2})?)"  # not the "rs" in "Hrs 15"
_AMT = re.compile(_AMOUNT, re.I)
# SBI writes "debited by 950.0" / "credited by Rs1000" with or without the currency.
_AMT_BY = re.compile(r"\b(?:debited|credited)\s+(?:by|for|with)\s+(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d{1,2})?)", re.I)
_ACCOUNT = re.compile(r"\b(a/?c|acct|account|upi|vpa|imps|neft|card)\b", re.I)
_OUT = re.compile(r"\b(debited|sent|paid|spent|withdrawn|transferred)\b", re.I)
_IN = re.compile(r"\b(credited|received|deposited)\b", re.I)
# Alerts about money that hasn't moved, or isn't a transfer at all.
_NOT_A_PAYMENT = re.compile(
    r"\b(otp|one time password|will be (?:debited|credited)|is due|amount due|requested|request(?:ed)? money"
    r"|collect request|pre-?approved|offer|loan|limit|declined|failed|reversed|bill)\b", re.I)
_TO = re.compile(r"\b(?:to|trf to|towards)\s+(?:vpa\s+)?([A-Za-z][\w.@ &-]{1,40}?)(?=\s+(?:on|ref\w*|upi|via|at)\b|\.(?:\s|$)|[;,\n(]|$)", re.I)
_FROM = re.compile(r"\b(?:from|by)\s+(?:vpa\s+)?([A-Za-z][\w.@ &-]{1,40}?)(?=\s+(?:on|ref\w*|upi|via|at)\b|\.(?:\s|$)|[;,\n(]|$)", re.I)
_P2A = re.compile(r"UPI/P2[AM]/\d+/([^/\n]+)", re.I)
_NOT_A_NAME = re.compile(r"^(?:a/?c|acct|account|hdfc|sbi|icici|axis|kotak|bank|your|ur|you|rs|inr|upi)(?:\b|\d)", re.I)


@dataclass(frozen=True)
class Payment:
    remote_id: str
    ts: float
    sender: str          # the SMS sender id, e.g. VM-HDFCBK
    text: str
    amount: float
    direction: str       # 'in' (to you) | 'out' (from you)
    counterparty: str | None


def _money(s: str) -> float:
    return float(s.replace(",", ""))


def parse_alert(body: str) -> tuple[float, str, str | None] | None:
    """(amount, direction, counterparty) for a bank transaction alert, else None."""
    if _NOT_A_PAYMENT.search(body) or not _ACCOUNT.search(body):
        return None
    m = _AMT_BY.search(body) or _AMT.search(body)
    if not m:
        return None
    amount = _money(m.group(1))
    if amount <= 0:
        return None
    # "debited ...; SHENA credited" (ICICI) is money out: the first verb wins.
    out, inn = _OUT.search(body), _IN.search(body)
    if out and (not inn or out.start() < inn.start()):
        direction = "out"
    elif inn:
        direction = "in"
    else:
        return None
    p2a = _P2A.search(body)
    names = [p2a.group(1)] if p2a else [m.group(1) for m in (_TO if direction == "out" else _FROM).finditer(body)]
    name = next((n.strip() for n in names if not _NOT_A_NAME.match(n.strip())), None)
    return amount, direction, name


def load_backup(path: Path | str) -> tuple[list[Payment], int]:
    """(bank payments, number of SMS read). Everything that isn't a payment alert is discarded here."""
    payments: list[Payment] = []
    read = 0
    for _, el in ET.iterparse(str(path), events=("end",)):
        if el.tag != "sms":
            if el.tag not in ("smses", "mms"):
                el.clear()
            continue
        read += 1
        body, address, date, kind = (el.get("body") or "", el.get("address") or "", el.get("date") or "",
                                     el.get("type") or "1")
        el.clear()
        if kind != "1":  # 1 = received; banks don't get texts from you
            continue
        parsed = parse_alert(body)
        if not parsed:
            continue
        try:
            ts = int(date) / 1000
        except ValueError:
            continue  # one malformed row must not sink the whole backup
        amount, direction, who = parsed
        rid = hashlib.sha256(f"{address}|{date}|{body}".encode()).hexdigest()[:40]
        payments.append(Payment(rid, ts, address, body, amount, direction, who))
    return payments, read


# --- matching money items -------------------------------------------------------------------
_K = re.compile(r"(?<![\w.$€£])(\d+(?:\.\d+)?)\s?k\b", re.I)
_BARE = re.compile(r"(?<![\w.:/$€£₹-])(\d{2,7})(?![\w.:/-]|\s?(?:lakhs?|lacs?|crores?|cr)\b)")  # never a $ / € / £ figure: no conversion
_MONEY_WORDS = re.compile(r"\b(pay|paid|money|monies|paise|paisa|rupees?|upi|transfer|bhej\w*|deposit|refund|"
                          r"reimburse|pay ?back|owe)\b|₹|\brs\b", re.I)
WINDOW_DAYS = 45


def amounts(text: str, bare: bool = False) -> set[float]:
    """Amounts written as ₹950, Rs 1,000, 2.7k; with bare=True also plain numbers (model-written actions)."""
    # "₹5 lakh" is 500000, not 5: a rupee figure with a size word is read whole, by money_amounts.
    found = {_money(m.group(1)) for m in _AMT.finditer(text) if not _SIZED.match(text, m.end())}
    found |= {a for c, a in money_amounts(text) if c == "INR"}
    found |= {round(float(m.group(1)) * 1000, 2) for m in _K.finditer(text)}
    if bare:
        found |= {float(m.group(1)) for m in _BARE.finditer(text)}
    return {a for a in found if a >= 10}


# --- money in any currency, for tagging and ranking (never for matching rupee payments) -------------
# "$40", "€1.2k", "£300", "USD 2M", "₹5 lakh", "Rs 1.5 cr", and bare "5 lakh" / "2 crore". A bare "5k" is
# not money ("a 5k run"), nor is "2k25" (a year), "5L" (litres) or a phone number: those need a
# currency in front. Amounts are read in their own currency and never converted.
_CUR = r"(?:(?<![a-z])(?:rs\.?|inr|usd|eur|gbp|us\$)|₹|\$|€|£)"
_SUFFIX = {"k": 1e3, "m": 1e6, "mn": 1e6, "l": 1e5, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5,
           "cr": 1e7, "crore": 1e7, "crores": 1e7}
_NUM = r"(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.(\d{1,2}))?"
_CUR_AMT = re.compile(_CUR + r"\s?" + _NUM + r"(?:\s?(k|mn|m|lakhs?|lacs?|l|crores?|cr)\b)?(?!\w|\.\d)", re.I)
_WORD_AMT = re.compile(r"(?<![\w.$€£₹])" + _NUM + r"\s?(lakhs?|lacs?|crores?)\b", re.I)
_CODE = {"rs": "INR", "rs.": "INR", "inr": "INR", "₹": "INR", "usd": "USD", "us$": "USD", "$": "USD",
         "eur": "EUR", "€": "EUR", "gbp": "GBP", "£": "GBP"}


_SIZED = re.compile(r"\s?(?:k|mn|m|lakhs?|lacs?|l|crores?|cr)\b", re.I)


def _scaled(whole: str, frac: str | None, suffix: str | None) -> float:
    n = float(whole.replace(",", "") + (f".{frac}" if frac else ""))
    return round(n * _SUFFIX.get((suffix or "").lower(), 1), 2)


def money_amounts(text: str) -> list[tuple[str, float]]:
    """(currency, amount) for every sum of money written in the text, in its own currency.
    A bare number with a word for lakh or crore is rupees; a bare "5k" is not money at all."""
    out = []
    for m in _CUR_AMT.finditer(text):
        cur = re.match(_CUR, m.group(0), re.I).group(0).lower()
        out.append((_CODE.get(cur, "INR"), _scaled(m.group(1), m.group(2), m.group(3))))
    out += [("INR", _scaled(m.group(1), m.group(2), m.group(3))) for m in _WORD_AMT.finditer(text)]
    return [(c, a) for c, a in out if a > 0]


def candidate_amounts(item: dict, nearby: list[str]) -> set[float]:
    """What the item could be for. Its own amount if it states one; otherwise the amounts in the nearest
    message that names money (nearby: nearest first, the asker's messages before the payer's), plus their
    sum when a few are listed ("2.7k for meds and 700 for the cab"). Never a union of everything around
    it: a neighbouring request for a different sum would match the wrong payment."""
    stated = money_amounts(item["action"]) + money_amounts(item.get("source_text") or "")
    if stated and all(c != "INR" for c, _ in stated):
        return set()  # "$40": a rupee alert can't pay it, and a rupee sum in a nearby message isn't its amount
    own = (amounts(item["action"], bare=True) if _MONEY_WORDS.search(item["action"]) else set())
    own |= amounts(item.get("source_text") or "", bare=bool(_MONEY_WORDS.search(item.get("source_text") or "")))
    if own:
        return own
    for text in nearby:
        near = sorted(amounts(text, bare=bool(_MONEY_WORDS.search(text))))
        if near:
            return set(near) | ({round(sum(near), 2)} if 2 <= len(near) <= 3 else set())
    return set()


def is_money_item(item: dict) -> bool:
    """Could a rupee payment close it. A "$40" item never matches a ₹40 alert; "5 lakh" can."""
    texts = (item["action"], item.get("source_text") or "")
    return any(_MONEY_WORDS.search(t) or any(c == "INR" for c, _ in money_amounts(t)) for t in texts)


def short_date(ts: float) -> str:
    d = datetime.fromtimestamp(ts)
    return f"{d.day} {d:%b}"  # not %-d: that's glibc/BSD only


def describe(p: dict) -> str:
    when = short_date(p["ts"])
    who = f" {'from' if p['direction'] == 'in' else 'to'} {p['counterparty']}" if p["counterparty"] else ""
    verb = "credited" if p["direction"] == "in" else "debited"
    return f"₹{p['amount']:,.0f} {verb}{who}, {when} ({p['sender']})"


def match(store, now: float | None = None) -> list[tuple[dict, dict]]:
    """Close open money items with a matching payment. Returns (item, payment) for each closure.
    Each payment closes at most one item; oldest items are matched first."""
    items = sorted((i for i in store.open_items(now)), key=lambda i: i["source_ts"])
    pays = [dict(r) for r in store.conn.execute(
        "SELECT * FROM evidence WHERE source = 'sms' AND amount IS NOT NULL ORDER BY ts")]
    used = {r[0] for r in store.conn.execute(
        "SELECT evidence_id FROM resolution WHERE decided_by = 'sms' AND evidence_id IS NOT NULL")}
    closed = []
    threads: dict[int, list] = {}
    for item in items:
        pid = item["person_id"]
        if pid not in threads:
            threads[pid] = list(store.thread(pid))
        thread = threads[pid]
        idx = next((i for i, m in enumerate(thread) if m["id"] == item["source_message_id"]), None)
        # Nearest first, earlier before later at the same distance, and the asker's own messages before
        # the payer's: whoever wants the money is the one who says how much.
        around = [] if idx is None else [
            thread[j] for d in range(1, 7) for j in (idx - d, idx + d) if 0 <= j < len(thread)]
        asker_is_me = item["owner"] == "them"
        nearby = [m["text"] for m in around if bool(m["from_me"]) == asker_is_me] + \
                 [m["text"] for m in around if bool(m["from_me"]) != asker_is_me]
        if not is_money_item(item):
            continue
        want = candidate_amounts(item, nearby)
        if not want:
            continue
        direction = "in" if item["owner"] == "them" else "out"
        for p in pays:
            if p["direction"] != direction or not item["source_ts"] < p["ts"] <= item["source_ts"] + WINDOW_DAYS * 86400:
                continue
            if p["id"] in used or not any(abs(p["amount"] - a) <= max(1.0, a * 0.005) for a in want):
                continue
            if store.resolve(pid, item["source_message_id"], item["owner"], "done", "sms", evidence=describe(p),
                             evidence_id=p["id"]):
                used.add(p["id"])
                closed.append((item, p))
            break
    return closed
