"""The protocol-neutral store: person, handle, message, commitment.

This is the "own your data model" rule from BUILD-WITHOUT-BEEPER.md. chat.db, WhatsApp or
Beeper are just sources that write into it. One SQLite file, on the user's machine.
The schema lives in connectord/internal/store/core.sql so the Go daemon and this spike share it.
"""
from __future__ import annotations

import math
import re
import sqlite3
import time
from pathlib import Path
from typing import Iterable

SCHEMA = (Path(__file__).resolve().parents[1] / "connectord/internal/store/core.sql").read_text()

HALF_LIFE_DAYS = 30  # same decay as mini_mesh.py


class Store:
    def __init__(self, path: Path | str):
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self._migrate()

    def _migrate(self) -> None:
        """Bring stores made by older versions up to the schema. CREATE IF NOT EXISTS won't add columns."""
        # resolution's state CHECK gained 'suggested': SQLite can't alter a CHECK, so rebuild the table.
        sql = self.conn.execute("SELECT sql FROM sqlite_master WHERE name = 'resolution'").fetchone()
        if sql and "'suggested'" not in sql[0]:
            ddl = re.search(r"CREATE TABLE IF NOT EXISTS resolution \(.*?\n\);", SCHEMA, re.S).group(0)
            cols = ", ".join(r[1] for r in self.conn.execute("PRAGMA table_info(resolution)"))
            # One script, one transaction: a crash midway leaves the old table, not an empty new one.
            self.conn.executescript(
                f"BEGIN; ALTER TABLE resolution RENAME TO resolution_old; {ddl}"
                f" INSERT INTO resolution({cols}) SELECT {cols} FROM resolution_old; DROP TABLE resolution_old; COMMIT;")
        if "last_message_id" not in {r[1] for r in self.conn.execute("PRAGMA table_info(extraction_run)")}:
            with self.conn:
                self.conn.execute("ALTER TABLE extraction_run ADD COLUMN last_message_id INTEGER")
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(commitment)")}
        if "kind" not in cols:
            with self.conn:
                self.conn.execute("ALTER TABLE commitment ADD COLUMN kind TEXT NOT NULL DEFAULT 'promise'"
                                  " CHECK (kind IN ('promise', 'ask'))")
        if "origin" not in cols:  # every older row came from a read
            try:
                with self.conn:
                    self.conn.execute("ALTER TABLE commitment ADD COLUMN origin TEXT NOT NULL DEFAULT 'read'"
                                      " CHECK (origin IN ('read', 'you'))")
            except sqlite3.OperationalError as err:  # the server and a read opened the old store at once
                if "duplicate column" not in str(err):
                    raise
        # A store made before resolution_log keeps your current marks in resolution only: log them once, so a
        # snooze from before the upgrade still counts toward "snoozed twice". Checked read-only first, so opening
        # a store doesn't take the write lock every time; the insert re-checks, so two openers log it once.
        if not self.conn.execute("SELECT 1 FROM resolution_log LIMIT 1").fetchone() \
                and self.conn.execute("SELECT 1 FROM resolution LIMIT 1").fetchone():
            with self.conn:
                self.conn.execute(
                    "INSERT INTO resolution_log(person_id, source_message_id, owner, state, decided_by, at)"
                    " SELECT person_id, source_message_id, owner, state, decided_by, at FROM resolution"
                    " WHERE NOT EXISTS (SELECT 1 FROM resolution_log) ORDER BY at")

    def close(self) -> None:
        self.conn.close()

    # --- ingest -----------------------------------------------------------------------
    def person_for(self, network: str, address: str, name: str | None = None) -> int:
        row = self.conn.execute(
            "SELECT person_id FROM handle WHERE network = ? AND address = ?", (network, address)
        ).fetchone()
        if row:
            if name:
                self.conn.execute("UPDATE person SET display_name = ? WHERE id = ?", (name, row[0]))
            return row[0]
        pid = self.conn.execute(
            "INSERT INTO person(display_name) VALUES (?)", (name or address,)
        ).lastrowid
        self.conn.execute(
            "INSERT INTO handle(network, address, person_id) VALUES (?, ?, ?)", (network, address, pid)
        )
        return pid

    def add_messages(self, network: str, rows: Iterable, names: dict[str, str] | None = None) -> int:
        """rows: objects with guid, handle, ts, from_me, text. Returns rows newly inserted."""
        names = names or {}
        added = 0
        for r in rows:
            pid = self.person_for(network, r.handle, names.get(r.handle))
            added += self.conn.execute(
                "INSERT OR IGNORE INTO message(network, remote_id, person_id, ts, from_me, text)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (network, r.guid, pid, r.ts, int(r.from_me), r.text),
            ).rowcount
        self.conn.commit()
        return added

    # --- extraction results -------------------------------------------------------------
    def replace_extraction(self, person_id: int, commitments: list[dict], topics: list[str],
                           extractor: str, last_message_id: int | None = None) -> None:
        with self.conn:
            # Items you added by hand stay: a read never saw them, so it can't take them away. A read that finds
            # the same item (same message, same side) doesn't add a second copy of it.
            yours = {(r[0], r[1]) for r in self.conn.execute(
                "SELECT source_message_id, owner FROM commitment WHERE person_id = ? AND origin = 'you'", (person_id,))}
            self.conn.execute("DELETE FROM commitment WHERE person_id = ? AND origin != 'you'", (person_id,))
            self.conn.execute("DELETE FROM topic WHERE person_id = ?", (person_id,))
            for c in commitments:
                if (c["source_message_id"], c["owner"]) in yours:
                    continue
                self.conn.execute(
                    "INSERT INTO commitment(person_id, kind, owner, action, due, status, source_message_id,"
                    " done_message_id, extractor) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (person_id, c.get("kind", "promise"), c["owner"], c["action"], c.get("due"), c["status"],
                     c["source_message_id"], c.get("done_message_id"), extractor),
                )
            self.conn.executemany(
                "INSERT OR IGNORE INTO topic(person_id, label) VALUES (?, ?)",
                [(person_id, t) for t in topics],
            )
            self.conn.execute(
                "INSERT OR REPLACE INTO extraction_run(person_id, extractor, ran_at, last_message_id) VALUES (?, ?, ?, ?)",
                (person_id, extractor, time.time(), last_message_id),
            )

    def items(self, person_id: int, hand: bool = True) -> list[dict]:
        """This person's items as stored (before resolutions), oldest first, with source time and text.
        `hand=False` leaves out the ones you added by hand: what a re-read is shown as its earlier list."""
        only = "" if hand else " AND c.origin != 'you'"
        return [dict(r) for r in self.conn.execute(
            "SELECT c.kind, c.owner, c.action, c.due, c.status, c.source_message_id, c.done_message_id,"
            " m.ts AS source_ts, m.text AS source_text FROM commitment c JOIN message m ON m.id = c.source_message_id"
            f" WHERE c.person_id = ?{only} ORDER BY m.ts, c.id", (person_id,))]

    # --- by hand: an item the reader missed, added from a message in the person's timeline ----------
    ACTION_MAX = 200

    def add_item(self, person_id: int, source_message_id: int, owner: str, action: str, kind: str = "promise") -> None:
        """Track a message as a promise or an ask. Raises LookupError when the message isn't this person's, and
        ValueError when that item is already tracked (by hand or by a read) or the input is bad."""
        action = " ".join(action.split())
        if owner not in ("me", "them") or kind not in ("promise", "ask") or not 0 < len(action) <= self.ACTION_MAX:
            raise ValueError("bad item")
        with self.conn:
            if not self.conn.execute("SELECT 1 FROM message WHERE id = ? AND person_id = ?",
                                     (source_message_id, person_id)).fetchone():
                raise LookupError("no such message")
            if self.has_item(person_id, source_message_id, owner):
                raise ValueError("already tracked")
            self.conn.execute(
                "INSERT INTO commitment(person_id, kind, owner, action, due, status, source_message_id, done_message_id,"
                " extractor, origin) VALUES (?, ?, ?, ?, NULL, 'open', ?, NULL, 'you', 'you')",
                (person_id, kind, owner, action, source_message_id))

    # --- private notes: yours alone. Nothing that builds a model's input reads this table. ---------
    NOTE_MAX = 2000

    def note(self, person_id: int, now: float | None = None) -> dict | None:
        """Your note on this person, or None (none, or it has expired: an expired note is deleted here)."""
        row = self.conn.execute("SELECT text, updated_at, expires_at FROM note WHERE person_id = ?", (person_id,)).fetchone()
        if not row:
            return None
        if row["expires_at"] is not None and row["expires_at"] <= (now or time.time()):
            with self.conn:
                self.conn.execute("DELETE FROM note WHERE person_id = ?", (person_id,))
            return None
        return dict(person_id=person_id, **dict(row))

    def set_note(self, person_id: int, text: str, expires_at: float | None = None) -> dict | None:
        """Save (or with empty text, clear) your note on this person. Returns it as `note` would."""
        text = text.strip()
        if len(text) > self.NOTE_MAX:
            raise ValueError("note too long")
        with self.conn:
            if not text:
                self.conn.execute("DELETE FROM note WHERE person_id = ?", (person_id,))
                return None
            self.conn.execute("INSERT OR REPLACE INTO note(person_id, text, updated_at, expires_at) VALUES (?, ?, ?, ?)",
                              (person_id, text, time.time(), expires_at))
        return self.note(person_id)

    # --- muted: chats that aren't a person you owe things to (a bot, an assistant, a shop) ----
    def mute(self, person_id: int, why: str = "not a person") -> None:
        """Keep this chat out of Today and the ranked list, and stop sending it for extraction.
        Its messages stay: they still count as evidence, and `unmute` brings it back."""
        with self.conn:
            self.conn.execute("DELETE FROM attribute WHERE person_id = ? AND key = 'muted'", (person_id,))
            self.conn.execute("INSERT INTO attribute(person_id, key, value, source, ts) VALUES (?, 'muted', ?, 'you', ?)",
                              (person_id, why, time.time()))

    def unmute(self, person_id: int) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM attribute WHERE person_id = ? AND key IN ('muted', 'mute_keywords')", (person_id,))

    def muted(self) -> set[int]:
        return {r[0] for r in self.conn.execute("SELECT person_id FROM attribute WHERE key = 'muted'")}

    # A muted chat can still be read for a few words you pick ("₹", "rent", your name): only its messages that
    # say one of them are sent for extraction, and only items from those come back. Kept one per line.
    MUTE_WORDS_MAX = 10

    def set_mute_keywords(self, person_id: int, words: list[str]) -> list[str]:
        clean: list[str] = []
        for w in words:
            w = " ".join(str(w).split())[:40]
            if w and w.casefold() not in {c.casefold() for c in clean}:
                clean.append(w)
        clean = clean[:self.MUTE_WORDS_MAX]
        with self.conn:
            self.conn.execute("DELETE FROM attribute WHERE person_id = ? AND key = 'mute_keywords'", (person_id,))
            if clean:
                self.conn.execute("INSERT INTO attribute(person_id, key, value, source, ts) VALUES (?, 'mute_keywords', ?, 'you', ?)",
                                  (person_id, "\n".join(clean), time.time()))
        return clean

    def mute_keywords(self) -> dict[int, list[str]]:
        """Muted chats' words to still catch, by person. A chat that isn't muted has none."""
        return {r[0]: r[1].split("\n") for r in self.conn.execute(
            "SELECT k.person_id, k.value FROM attribute k JOIN attribute m ON m.person_id = k.person_id AND m.key = 'muted'"
            " WHERE k.key = 'mute_keywords' AND k.value != ''")}

    def find_person(self, query: str) -> list[tuple[int, str]]:
        """By id, by phone digits in a handle (any 7+ digits), or by part of the name."""
        if query.isdigit() and len(query) < 7:
            return [tuple(r) for r in self.conn.execute("SELECT id, display_name FROM person WHERE id = ?", (int(query),))]
        digits = "".join(ch for ch in query if ch.isdigit())
        if len(digits) >= 7:
            return [tuple(r) for r in self.conn.execute(
                "SELECT DISTINCT p.id, p.display_name FROM person p JOIN handle h ON h.person_id = p.id"
                " WHERE h.address LIKE ?", (f"%{digits[-10:]}%",))]
        return [tuple(r) for r in self.conn.execute(
            "SELECT id, display_name FROM person WHERE display_name LIKE ? ORDER BY id", (f"%{query}%",))]

    def decided_by_you(self, person_id: int) -> set[tuple[int, str]]:
        return {(r[0], r[1]) for r in self.conn.execute(
            "SELECT source_message_id, owner FROM resolution WHERE person_id = ? AND decided_by = 'you'", (person_id,))}

    def rekey(self, person_id: int, old: tuple[int, str], new: tuple[int, str]) -> None:
        """A re-read cited a different message (or owner) for the same item: its marks follow it.
        If the new key already has a mark, the older mark loses: one item, one decision."""
        with self.conn:
            self.conn.execute(
                "UPDATE OR IGNORE resolution SET source_message_id = ?, owner = ?"
                " WHERE person_id = ? AND source_message_id = ? AND owner = ?", (*new, person_id, *old))
            self.conn.execute("DELETE FROM resolution WHERE person_id = ? AND source_message_id = ? AND owner = ?",
                              (person_id, *old))
            self.conn.execute("UPDATE resolution_log SET source_message_id = ?, owner = ?"
                              " WHERE source_message_id = ? AND owner = ?", (*new, *old))

    # --- resolutions: what happened to an item after extraction -----------------------------
    STATES = ("done", "dismissed", "snoozed", "open", "suggested")
    RANK = {"closure": 0, "settled": 0, "sms": 1, "you": 2}  # who may overwrite whom: you > a bank SMS > a guess

    def resolve(self, person_id: int, source_message_id: int, owner: str, state: str, decided_by: str,
                evidence: str | None = None, until: float | None = None, evidence_id: int | None = None) -> bool:
        """Record what happened to an item. A signal never overrides your own call, and a guess (closure)
        never overrides a bank SMS. Returns whether the row was written."""
        if state not in self.STATES:
            raise ValueError(f"unknown state {state!r}")
        with self.conn:
            if decided_by != "you":
                row = self.conn.execute(
                    "SELECT decided_by FROM resolution WHERE person_id = ? AND source_message_id = ? AND owner = ?",
                    (person_id, source_message_id, owner)).fetchone()
                if row and self.RANK.get(row[0], 2) > self.RANK.get(decided_by, 0):
                    return False
            self.conn.execute(
                "INSERT OR REPLACE INTO resolution(person_id, source_message_id, owner, state, until, decided_by,"
                " evidence, evidence_id, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (person_id, source_message_id, owner, state, until, decided_by, evidence, evidence_id, time.time()))
            self._log(person_id, source_message_id, owner, state, decided_by)
        return True

    def _log(self, person_id: int, source_message_id: int, owner: str, state: str, decided_by: str) -> None:
        self.conn.execute("INSERT INTO resolution_log(person_id, source_message_id, owner, state, decided_by, at)"
                          " VALUES (?, ?, ?, ?, ?, ?)", (person_id, source_message_id, owner, state, decided_by, time.time()))

    def snooze_counts(self) -> dict[tuple[int, str], int]:
        """(source_message_id, owner) -> how many times you snoozed it. An undo takes back the mark before it,
        so a snooze you undid at once doesn't count. That mark may be a signal's (undoing a closure's Done), so
        every mark is kept in order, not only yours: an undo must never take back an earlier snooze of yours."""
        marks: dict[tuple[int, str], list[tuple[str, str]]] = {}
        for src, owner, state, by in self.conn.execute(
                "SELECT source_message_id, owner, state, decided_by FROM resolution_log ORDER BY at, id"):
            seq = marks.setdefault((src, owner), [])
            if state == "clear":
                if seq:
                    seq.pop()
            else:
                seq.append((state, by))
        return {k: n for k, v in marks.items() if (n := v.count(("snoozed", "you")))}

    def unresolve(self, person_id: int, source_message_id: int, owner: str) -> None:
        """Undo: back to whatever the extractor said."""
        with self.conn:
            self.conn.execute("DELETE FROM resolution WHERE person_id = ? AND source_message_id = ? AND owner = ?",
                              (person_id, source_message_id, owner))
            self._log(person_id, source_message_id, owner, "clear", "you")

    def has_item(self, person_id: int, source_message_id: int, owner: str) -> bool:
        return self.conn.execute(
            "SELECT 1 FROM commitment WHERE person_id = ? AND source_message_id = ? AND owner = ?",
            (person_id, source_message_id, owner)).fetchone() is not None

    def open_items(self, now: float | None = None) -> list[dict]:
        """Every item that's open after resolutions are applied, with its source message's time and text."""
        now = now or time.time()
        return [dict(person_id=p["id"], name=p["name"], **c)
                for p in self.people(now) for c in p["commitments"] if self.is_open(c)]

    @staticmethod
    def is_open(c: dict) -> bool:
        """Open, and not snoozed or marked "not real"."""
        return c["status"] == "open" and not c["snoozed"] and not c["dismissed"]

    def add_evidence(self, source: str, rows) -> int:
        """rows: objects with remote_id, ts, sender, text, and optionally amount, direction, counterparty.
        Returns rows newly inserted (re-importing the same backup adds nothing)."""
        added = 0
        with self.conn:
            for r in rows:
                added += self.conn.execute(
                    "INSERT OR IGNORE INTO evidence(source, remote_id, ts, sender, text, amount, direction, counterparty)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (source, r.remote_id, r.ts, r.sender, r.text, getattr(r, "amount", None),
                     getattr(r, "direction", None), getattr(r, "counterparty", None))).rowcount
        return added

    def record_disclosure(self, person_id: int, recipient: str) -> None:
        """Log that a thread's text is about to leave this machine. Call before sending."""
        with self.conn:
            self.conn.execute("INSERT INTO disclosure(person_id, recipient, at) VALUES (?, ?, ?)",
                              (person_id, recipient, time.time()))

    def disclosures(self) -> list[str]:
        """Every service that has ever received thread text from this store."""
        return [r[0] for r in self.conn.execute("SELECT DISTINCT recipient FROM disclosure ORDER BY recipient")]

    # --- reads -------------------------------------------------------------------------
    def thread(self, person_id: int, limit: int | None = None, since: float | None = None) -> list[sqlite3.Row]:
        """Oldest first: the newest `limit` messages, and none before `since`."""
        rows = self.conn.execute(
            "SELECT id, ts, from_me, text FROM message WHERE person_id = ? AND ts >= ? ORDER BY ts DESC LIMIT ?",
            (person_id, since or 0, limit or -1),
        ).fetchall()
        return rows[::-1]

    def thread_since(self, person_id: int, after_id: int, context: int, limit: int | None = None,
                     since: float | None = None, keep: Iterable[int] = ()) -> list[sqlite3.Row]:
        """What a re-read needs, oldest first: the messages stored after `after_id` (the newest `limit` of them,
        none before `since`), the `context` messages just before the first of those, and the messages whose ids
        are in `keep` (the sources of open items, so the reader can see what it is asked to keep or drop).
        Empty when nothing new is in the window."""
        new = self.conn.execute(
            "SELECT id, ts, from_me, text FROM message WHERE person_id = ? AND id > ? AND ts >= ?"
            " ORDER BY ts DESC, id DESC LIMIT ?", (person_id, after_id, since or 0, limit or -1)).fetchall()
        if not new:
            return []
        first = min(r["ts"] for r in new)
        before = self.conn.execute(
            "SELECT id, ts, from_me, text FROM message WHERE person_id = ? AND id <= ? AND ts <= ? AND ts >= ?"
            " ORDER BY ts DESC, id DESC LIMIT ?", (person_id, after_id, first, since or 0, max(context, 0))).fetchall()
        keep = [int(i) for i in keep]
        kept = self.conn.execute(
            f"SELECT id, ts, from_me, text FROM message WHERE person_id = ? AND id IN ({','.join('?' * len(keep))})",
            (person_id, *keep)).fetchall() if keep else []
        rows = {r["id"]: r for r in [*kept, *before, *new]}
        return sorted(rows.values(), key=lambda r: (r["ts"], r["id"]))

    def last_read(self, person_id: int) -> int | None:
        """The newest message id the last read of this person covered; None if never read."""
        row = self.conn.execute("SELECT last_message_id FROM extraction_run WHERE person_id = ?", (person_id,)).fetchone()
        return row[0] if row else None

    def newest_id(self, person_id: int) -> int | None:
        return self.conn.execute("SELECT MAX(id) FROM message WHERE person_id = ?", (person_id,)).fetchone()[0]

    def mark_read(self, person_id: int, up_to: int | None = None) -> None:
        """Nothing worth reading (every message is older than the window, or the new ones can't hold an item):
        don't count them as changed again. `up_to`: the newest id that was looked at (default: the newest)."""
        up_to = up_to if up_to is not None else self.newest_id(person_id)
        with self.conn:
            self.conn.execute("UPDATE extraction_run SET last_message_id = ? WHERE person_id = ?", (up_to, person_id))
            self.conn.execute(
                "INSERT OR IGNORE INTO extraction_run(person_id, extractor, ran_at, last_message_id)"
                " VALUES (?, 'none: nothing recent', ?, ?)", (person_id, time.time(), up_to))

    def unread(self) -> list[sqlite3.Row]:
        """Everyone with messages newer than their last read: person_id, the time of their chat's latest message
        (`last_ts`) and of the oldest one not yet read (`first_unread_ts`). By row id, as changed_ids."""
        return self.conn.execute(
            "SELECT m.person_id, MAX(m.ts) AS last_ts,"
            " MIN(CASE WHEN r.last_message_id IS NULL OR m.id > r.last_message_id THEN m.ts END) AS first_unread_ts"
            " FROM message m LEFT JOIN extraction_run r ON r.person_id = m.person_id"
            " GROUP BY m.person_id HAVING r.last_message_id IS NULL OR MAX(m.id) > r.last_message_id").fetchall()

    def changed_ids(self) -> list[int]:
        """People with messages newer than their last extraction read (or never extracted).
        By row id, not timestamp: history sync delivers old messages after the fact."""
        return [r[0] for r in self.conn.execute(
            "SELECT m.person_id FROM message m LEFT JOIN extraction_run r ON r.person_id = m.person_id"
            " GROUP BY m.person_id HAVING r.last_message_id IS NULL OR MAX(m.id) > r.last_message_id")]

    def person_ids(self) -> list[int]:
        return [r[0] for r in self.conn.execute("SELECT id FROM person ORDER BY id")]

    def people(self, now: float | None = None) -> list[dict]:
        """Everyone, ranked: most open items on you (promises and asks) first, then the mini_mesh decay score.

        Three queries in total, not one per person: the viewer calls this on every load.
        """
        now = now or time.time()
        k = math.log(2) / 86400 / HALF_LIFE_DAYS
        stats: dict[int, dict] = {}
        for pid, ts, from_me in self.conn.execute("SELECT person_id, ts, from_me FROM message"):
            s = stats.setdefault(pid, {"score": 0.0, "sent": 0, "count": 0, "last": 0.0})
            s["score"] += math.exp(-k * (now - ts))
            s["sent"] += from_me
            s["count"] += 1
            s["last"] = max(s["last"], ts)
        resolutions = {(r["person_id"], r["source_message_id"], r["owner"]): dict(r)
                       for r in self.conn.execute("SELECT * FROM resolution")}
        snoozes = self.snooze_counts()
        commitments: dict[int, list[dict]] = {}
        hidden: dict[int, int] = {}
        for c in self.conn.execute(
                "SELECT c.person_id, c.id, c.kind, c.owner, c.action, c.due, c.status, c.source_message_id,"
                " c.done_message_id, c.extractor, c.origin, m.ts AS source_ts, m.text AS source_text"
                " FROM commitment c JOIN message m ON m.id = c.source_message_id"
                " ORDER BY m.ts DESC"):
            d = dict(c)
            pid = d.pop("person_id")
            r = resolutions.get((pid, d["source_message_id"], d["owner"]))
            d.update(resolved_by=None, evidence=None, snoozed=False, snoozed_until=None, dismissed=False,
                     suggestion=None, snooze_count=snoozes.get((d["source_message_id"], d["owner"]), 0))
            if r:
                if r["state"] == "dismissed":
                    hidden[pid] = hidden.get(pid, 0) + 1
                    d["dismissed"] = True
                elif r["state"] == "snoozed" and (r["until"] or 0) > now:
                    d.update(snoozed=True, snoozed_until=r["until"])
                elif r["state"] in ("done", "open"):
                    d["status"] = r["state"]
                if r["state"] == "suggested":
                    d["suggestion"] = r["evidence"]  # still open: only you can close it
                else:
                    d.update(resolved_by=r["decided_by"], evidence=r["evidence"])
            # a repeat of a closed item (spike/settled.py): that item's source message, so the app can show it
            d["suggestion_item"] = r["evidence_id"] if r and r["state"] == "suggested" and r["decided_by"] == "settled" else None
            commitments.setdefault(pid, []).append(d)
        for items in commitments.values():  # open first, snoozed after open, newest first within each
            items.sort(key=lambda d: (d["dismissed"], d["status"] != "open", d["snoozed"]))
        topics: dict[int, list[str]] = {}
        for pid, label in self.conn.execute("SELECT person_id, label FROM topic ORDER BY label"):
            topics.setdefault(pid, []).append(label)
        out = []
        for p in self.conn.execute(
                "SELECT p.id, p.display_name, r.extractor FROM person p"
                " LEFT JOIN extraction_run r ON r.person_id = p.id"):
            s = stats.get(p["id"])
            if not s:
                continue
            score = s["score"] if s["sent"] and s["count"] - s["sent"] else s["score"] * 0.2  # one-way traffic
            out.append({
                "id": p["id"],
                "name": p["display_name"],
                "score": round(score, 2),
                "last": s["last"],
                "count": s["count"],
                "extractor": p["extractor"],  # None until extracted
                "commitments": commitments.get(p["id"], []),
                "hidden": hidden.get(p["id"], 0),  # items you marked "not real"
                "topics": topics.get(p["id"], []),
            })
        owed = lambda p: sum(c["owner"] == "me" and self.is_open(c) for c in p["commitments"])
        return sorted(out, key=lambda p: (-owed(p), -p["score"]))


def says_any(text: str | None, words: list[str]) -> bool:
    """Does the text say one of the words: whole words for words ("rent", not "parent"), anywhere for a sign ("₹")."""
    for w in words:
        pat = re.escape(w)
        if w[:1].isalnum():
            pat = r"(?<!\w)" + pat
        if w[-1:].isalnum():
            pat += r"(?!\w)"
        if text and re.search(pat, text, re.I):
            return True
    return False
