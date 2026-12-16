"""Settled before you chase: a new item that repeats one this person closed lately.

Someone asks for the rent agreement scan, you send it, and nine days later the reader finds "send the agreement
scan" again in the same chat: often a re-ask of something already handled, sometimes a real second request. This
pass puts "You answered this on 4 Nov" beside the new item, with the old one to look at. It never closes anything:
it only writes *suggested* resolutions, the same kind the closure pass writes, and your own mark always wins.

No model and nothing leaves the Mac: it compares words. Two items match when they have the same owner, the old one
closed at most WINDOW_DAYS before the new one was said, and both the actions and the source messages share at least
half their words (ACTION_MIN, TEXT_MIN). The thresholds are the starting values from the idea list, untuned.

How good is it? `python -m spike.eval.settled` scores it on the labelled eval cases. They hold no repeated asks, so
that run can only count false matches between different items, not how many real repeats it finds. That is why the
pass is off by default: `close --settled`, `watch --settled` or SOLOYOLO_SETTLED=1 turns it on.
"""
from __future__ import annotations

import os
import re
import time
from datetime import datetime

ACTION_MIN = 0.5      # Jaccard overlap of the two actions' words
TEXT_MIN = 0.5        # overlap of the two source messages' words, over the shorter one
WINDOW_DAYS = 14      # the old item closed at most this long before the new one was said
BY = "settled"        # decided_by on the suggestions this pass writes
ENV = "SOLOYOLO_SETTLED"

_WORD = re.compile(r"[a-z0-9ऀ-ॿ₹]+")
_STOP = set("""the and for you your are not but can will with that this from have has had was were been about into
just only also some any all our their them they then than what when how who why its it's please pls plz kindly
send sent share get got give make made let lets can't cant dont don't did does doing done ok okay yes no haan nahi
kya hai hain bhai aaj kal karo kardo karna kiya tha thi hoon hun dena dedo bhej bhejo bhejna mujhe tum aap""".split())


def words(text: str | None) -> set[str]:
    """Content words, lower case, a trailing plural s dropped ("receipts" and "receipt" are one word)."""
    out = set()
    for w in _WORD.findall((text or "").lower()):
        if len(w) < 3 or w in _STOP:
            continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def overlap(a: set[str], b: set[str]) -> float:
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def similar(new: dict, old: dict) -> tuple[float, float]:
    """(action score, source message score) for two items."""
    return (jaccard(words(new["action"]), words(old["action"])),
            overlap(words(new.get("source_text")), words(old.get("source_text"))))


def is_match(new: dict, old: dict) -> bool:
    a, s = similar(new, old)
    return a >= ACTION_MIN and s >= TEXT_MIN


def enabled() -> bool:
    return os.environ.get(ENV, "").strip().lower() in ("1", "true", "yes", "on")


def _closed_at(store) -> dict[tuple[int, int, str], float]:
    """When each closed item closed: your or a signal's Done mark, else the message the chat closed it with."""
    out = {(r[0], r[1], r[2]): r[3] for r in store.conn.execute(
        "SELECT c.person_id, c.source_message_id, c.owner, d.ts FROM commitment c JOIN message d ON d.id = c.done_message_id"
        " WHERE c.done_message_id IS NOT NULL")}
    for r in store.conn.execute("SELECT person_id, source_message_id, owner, at FROM resolution WHERE state = 'done'"):
        out[(r[0], r[1], r[2])] = r[3]
    return out


def find(store, now: float | None = None) -> list[tuple[dict, dict, float]]:
    """(new item, the closed item it repeats, when that closed) for every open item with a match, each new item
    once, with the closest match. Items you've marked, and ones with any other suggestion, are left alone."""
    now = now or time.time()
    closed_at = _closed_at(store)
    muted = store.muted()
    out = []
    for p in store.people(now):
        if p["id"] in muted:
            continue
        done = []
        for c in p["commitments"]:
            when = closed_at.get((p["id"], c["source_message_id"], c["owner"]))
            if c["status"] == "done" and not c["dismissed"] and when:
                done.append((c, when))
        if not done:
            continue
        for c in p["commitments"]:
            if not store.is_open(c) or c["suggestion"] or c["resolved_by"]:
                continue
            best = None
            for old, when in done:
                if old["owner"] != c["owner"] or old["source_message_id"] == c["source_message_id"]:
                    continue
                if not (old["source_ts"] < c["source_ts"] and when <= c["source_ts"] + 3600
                        and c["source_ts"] - when <= WINDOW_DAYS * 86400):
                    continue
                score = sum(similar(c, old))
                if is_match(c, old) and (best is None or score > best[0]):
                    best = (score, old, when)
            if best:
                out.append((dict(c, person_id=p["id"], name=p["name"]), best[1], best[2]))
    return out


def say(new: dict, when: float) -> str:
    d = datetime.fromtimestamp(when)
    first = (new.get("name") or "They").split(" ")[0]
    return f"{'You' if new['owner'] == 'me' else first} answered this on {d.day} {d:%b}"


def run(store, now: float | None = None) -> list[tuple[dict, dict, str]]:
    """Write a suggestion for every match. Returns (new, old, words) for each one written."""
    written = []
    for new, old, when in find(store, now):
        text = say(new, when)
        if store.resolve(new["person_id"], new["source_message_id"], new["owner"], "suggested", BY,
                         evidence=text, evidence_id=old["source_message_id"]):
            written.append((new, old, text))
    return written
