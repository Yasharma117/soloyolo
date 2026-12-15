"""soloyolo as a cloud service for a few testers: one server, one folder per person (docs/CLOUD.md, docs/DEPLOY.md).

    root/
      invites.json                    hashes of one-time invite codes, each for one person
      users/<person>/
        soloyolo.db                   that person's store (connectord's hub writes messages; this server and the
                                      reader write marks and items)
        phone-devices.json            hashes of the app's device tokens (spike/phone.py)
        connector-tokens.json         hashes of connector tokens (docs/PROTOCOL.md); the hub reads these
        connector-status.json         how each account and connector is doing (the hub writes it)
        connector/                    the cloud's own connectord for this person, only when the server holds keys
        consent.json                  which consent text they agreed to, and when
        usage.jsonl                   per reading pass: counts only (chats, messages, tokens, cost), never text

Three processes (deploy/docker-compose.yml): `connectord hub` takes events from connectors; `python -m spike cloud
serve` is the app's API; `python -m spike cloud watch` reads chats that changed and have gone quiet.

The owner's decisions are settings, each defaulting to the more private choice:

    SOLOYOLO_CLOUD_HOLDS_KEYS   1: the server links WhatsApp and Telegram itself and keeps their keys, sealed with
                                a key service (SOLOYOLO_KEY_SERVICE) on a confidential VM; it refuses to without
                                both. Default 0: every account is linked on the person's own computer.
    SOLOYOLO_KEEP_CONTEXT       after the reader has read a chat, its message text is blanked except the lines an
                                item came from and the newest N lines per chat, kept so the next read understands a
                                reply (default 0: keep only the items). "all" turns this off.
    SOLOYOLO_RETAIN_DAYS        backstop: message text older than this is blanked, read or not, unless an item came
                                from it (default 60, the reader's own window: older text is never read anyway).
    SOLOYOLO_KEY_SERVICE        where account keys are sealed (connectord/internal/seal): needed to hold keys.
    SOLOYOLO_REQUIRE_CONFIDENTIAL  0 lets the server hold keys on a VM that isn't confidential (AMD SEV-SNP or
                                Intel TDX). Default 1. For a test box only: its memory is open to the host.
    SOLOYOLO_CONSENT_FILE       the text testers agree to before their first sign-in. Without it nobody can sign in.

The model: SOLOYOLO_COUNCIL (reader=<model>,checker=<model>) or SOLOYOLO_LLM_MODEL, with SOLOYOLO_LLM_URL and
SOLOYOLO_LLM_KEY (spike/extract.py, OpenModelExtractor). With neither, the reader uses the offline heuristic and
sends nothing anywhere. SOLOYOLO_LLM_PRICES ({"model": [in, out]} in dollars per million tokens) prices the usage log.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import threading
import time
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from . import phone, server, setup
from .store import Store

PERSON = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")  # the same rule as connectord's hub (internal/protocol/tokens.go)
INVITE_TTL = 7 * 86400
PAIR_TRIES = 10  # wrong invite codes per address per hour
CLOUD_NETWORKS = ("whatsapp", "telegram")  # what the server's own connectord may link, when it holds keys
# Off on a shared server: each needs this computer's files, or a browser extension on the person's own computer.
MAC_ONLY = {"/api/phone/code": "Invites come from the server's owner, not from the app.",
            "/api/live/token": "The browser extension isn't connected to the cloud server yet.",
            "/api/setup/import": "The cloud server can't read your Downloads folder. Uploading an export isn't built yet.",
            "/api/setup/read": "The cloud server reads your chats by itself, about an hour after a chat goes quiet."}
NO_KEYS = ("This server doesn't link accounts itself, so it never holds your WhatsApp or Telegram keys. Link them on "
           "your own computer with connectord --server (docs/DEPLOY.md), and it sends your messages here.")
# DeepInfra list prices from docs/CLOUD.md (fetched 2026-11-11), dollars per million tokens in / out. Matched by
# substring of the model id; SOLOYOLO_LLM_PRICES overrides. Unknown models are logged with no cost.
PRICES = {"gemma-4-26b": (0.07, 0.34), "gemma-4-31b": (0.20, 0.40)}
_LOCK = threading.Lock()


def env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


class Cloud:
    """Everything a person's folder holds, and the invites. Shared by the CLI, the API server and the reader."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root or os.environ.get("SOLOYOLO_CLOUD_ROOT") or "/srv/soloyolo").expanduser()
        self.users = self.root / "users"

    # --- people ---------------------------------------------------------------------------------
    def dir(self, person: str) -> Path:
        if not PERSON.fullmatch(person or ""):
            raise ValueError("A person's id is 1 to 32 lowercase letters, digits or dashes, like asha or tester-2.")
        return self.users / person

    def db(self, person: str) -> str:
        return str(self.dir(person) / "soloyolo.db")

    def people(self) -> list[str]:
        if not self.users.is_dir():
            return []
        return sorted(d.name for d in self.users.iterdir() if d.is_dir() and PERSON.fullmatch(d.name)
                      and (d / "soloyolo.db").exists())

    def add_user(self, person: str) -> Path:
        d = self.dir(person)
        if (d / "soloyolo.db").exists():
            raise ValueError(f"{person} already exists.")
        self.users.mkdir(parents=True, exist_ok=True, mode=0o700)
        d.mkdir(mode=0o700, exist_ok=True)
        Store(str(d / "soloyolo.db")).close()  # the schema, so the hub and the server find a store
        return d

    def delete_user(self, person: str) -> None:
        """Deletes the folder: their store, keys, tokens and logs. The running server stops their connectord within a
        minute. Backups roll off on their own schedule (docs/DEPLOY.md)."""
        d = self.dir(person)
        if not d.is_dir():
            raise ValueError(f"No person {person}.")
        shutil.rmtree(d)

    # --- invites ----------------------------------------------------------------------------------
    def _invites(self) -> dict:
        try:
            return json.loads((self.root / "invites.json").read_text())
        except (OSError, ValueError):
            return {"invites": []}

    def _save_invites(self, data: dict) -> None:
        _write_private(self.root / "invites.json", data)

    def invite(self, person: str, now: float | None = None) -> str:
        """A one-time code that signs one device in as this person, for 7 days. Shown once, kept as a hash."""
        if person not in self.people():
            raise ValueError(f"No person {person}: add them first with `python -m spike cloud add-user {person}`.")
        code = "".join(secrets.choice(phone.ALPHABET) for _ in range(8))
        now = now or time.time()
        with _LOCK:
            data = self._invites()
            data["invites"] = [i for i in data["invites"] if i["expires"] > now and not i.get("used")]
            data["invites"].append({"hash": _hash(code), "person": person, "expires": now + INVITE_TTL})
            self._save_invites(data)
        return f"{code[:4]}-{code[4:]}"

    def invite_for(self, code: str, now: float | None = None) -> str | None:
        """The person an unused, unexpired invite code is for, without using it up."""
        digest, now = _hash(phone.normalize(code)), now or time.time()
        for i in self._invites()["invites"]:
            if hmac.compare_digest(i["hash"], digest) and i["expires"] > now and not i.get("used"):
                return i["person"] if i["person"] in self.people() else None
        return None

    def redeem(self, code: str, name: str, consent: dict | None, now: float | None = None) -> dict:
        """Use an invite: a device token for that person's folder. Raises ValueError when the code is no good."""
        digest, now = _hash(phone.normalize(code)), now or time.time()
        with _LOCK:
            data = self._invites()
            hit = next((i for i in data["invites"] if hmac.compare_digest(i["hash"], digest)
                        and i["expires"] > now and not i.get("used")), None)
            if not hit or hit["person"] not in self.people():
                raise ValueError("That invite code didn't work. Check it, or ask for a new one.")
            hit["used"] = now
            self._save_invites(data)
        person = hit["person"]
        out = phone.add_device(self.db(person), name or "Phone", now)
        if consent:
            _write_private(self.dir(person) / "consent.json",
                           {"version": consent["version"], "at": now, "device": out["id"]})
        return {**out, "person": person}

    # --- connector tokens -------------------------------------------------------------------------
    def connector_token(self, person: str, name: str, networks: list[str] | None = None, token_id: str | None = None) -> str:
        """A token one connector (a Mac's connectord, or the server's own) sends with every request to the hub.
        Shown once; only its hash is kept. A token id that exists is replaced."""
        d = self.dir(person)
        if not d.is_dir():
            raise ValueError(f"No person {person}.")
        token = "scp1_" + secrets.token_urlsafe(32)
        tid = token_id or secrets.token_hex(4)
        with _LOCK:
            data = self.connector_tokens(person)
            data = [t for t in data if t["id"] != tid]
            data.append({"id": tid, "name": (name or "Connector")[:60], "hash": _hash(token),
                         "networks": sorted(set(networks or [])), "created": time.time()})
            _write_private(d / "connector-tokens.json", {"tokens": data})
        return token

    def connector_tokens(self, person: str) -> list[dict]:
        try:
            return json.loads((self.dir(person) / "connector-tokens.json").read_text())["tokens"]
        except (OSError, ValueError, KeyError):
            return []

    def revoke_connector(self, person: str, token_id: str) -> bool:
        with _LOCK:
            data = self.connector_tokens(person)
            keep = [t for t in data if t["id"] != token_id]
            if len(keep) == len(data):
                return False
            _write_private(self.dir(person) / "connector-tokens.json", {"tokens": keep})
        return True

    def connector_status(self, person: str) -> dict:
        try:
            return json.loads((self.dir(person) / "connector-status.json").read_text())
        except (OSError, ValueError):
            return {"accounts": {}, "connectors": {}}

    # --- usage --------------------------------------------------------------------------------------
    def log_usage(self, person: str, row: dict) -> None:
        line = json.dumps({"at": round(time.time()), **row}) + "\n"
        p = self.dir(person) / "usage.jsonl"
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(line)

    def usage(self, person: str, days: float = 30, now: float | None = None) -> dict:
        since = (now or time.time()) - days * 86400
        total = {"passes": 0, "read": 0, "messages": 0, "chars": 0, "calls": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
        try:
            lines = (self.dir(person) / "usage.jsonl").read_text().splitlines()
        except OSError:
            lines = []
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("at", 0) < since:
                continue
            total["passes"] += 1
            for k in total:
                if k != "passes" and isinstance(row.get(k), (int, float)):
                    total[k] += row[k]
        total["cost_usd"] = round(total["cost_usd"], 4)
        return total


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _write_private(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


# --- consent ------------------------------------------------------------------------------------
def consent() -> dict | None:
    """The text testers agree to, and its version (a hash of the text, so any edit asks everyone again)."""
    p = os.environ.get("SOLOYOLO_CONSENT_FILE")
    if not p:
        return None
    try:
        text = re.sub(r"<!--.*?-->", "", Path(p).read_text(), flags=re.S).strip()  # the owner's notes stay out
    except OSError:
        return None
    return {"version": hashlib.sha256(text.encode()).hexdigest()[:12], "text": text} if text else None


# --- retention ------------------------------------------------------------------------------------
def retain_days() -> float:
    """The backstop. Not shorter than the reader's window by default: a first link brings weeks of history that the
    reader goes through over a few passes, and blanking it first would leave nothing to read."""
    from .__main__ import WINDOW_DAYS
    return float(os.environ.get("SOLOYOLO_RETAIN_DAYS") or WINDOW_DAYS)


def keep_context() -> int | None:
    """How many read lines per chat keep their text (SOLOYOLO_KEEP_CONTEXT); None: forgetting after reading is off."""
    v = (os.environ.get("SOLOYOLO_KEEP_CONTEXT") or "0").strip().lower()
    if v == "all":
        return None
    try:
        return max(int(v), 0)
    except ValueError:
        print("SOLOYOLO_KEEP_CONTEXT isn't a number or \"all\"; keeping 0 lines", file=sys.stderr)
        return 0


KEEP_REFERENCED = (" SELECT source_message_id FROM commitment UNION SELECT done_message_id FROM commitment"
                   " WHERE done_message_id IS NOT NULL UNION SELECT source_message_id FROM resolution"
                   " UNION SELECT evidence_message_id FROM edge WHERE evidence_message_id IS NOT NULL")


def forget_read(db: str, keep: int = 0) -> int:
    """Keep less: blank the text of every message the reader has already read (id up to that chat's read mark),
    except the lines an item, a decision or a link came from, and the newest `keep` read lines of each chat. What's
    left is the items. Messages not read yet keep their text until the reader gets to them (or SOLOYOLO_RETAIN_DAYS
    passes). Returns how many were blanked."""
    conn = sqlite3.connect(db, timeout=30)
    try:
        with conn:
            return conn.execute(
                "UPDATE message SET text = '' WHERE id IN ("
                " SELECT id FROM (SELECT m.id, ROW_NUMBER() OVER (PARTITION BY m.person_id ORDER BY m.ts DESC, m.id DESC)"
                "   AS n FROM message m JOIN extraction_run r ON r.person_id = m.person_id"
                "   WHERE r.last_message_id IS NOT NULL AND m.id <= r.last_message_id AND m.text != '')"
                " WHERE n > ?) AND id NOT IN (" + KEEP_REFERENCED + ")", (keep,)).rowcount
    finally:
        conn.close()


def retain(db: str, days: float, now: float | None = None) -> dict:
    """Blank the text of messages older than `days`, except the ones an item, a decision or a link came from (the
    app shows those lines). The rows stay, so a message synced again isn't stored again. Group lines and SMS kept as
    evidence go the same way, except the ones that closed an item. Counts only."""
    cut = (now or time.time()) - days * 86400
    conn = sqlite3.connect(db, timeout=30)
    try:
        with conn:
            blanked = conn.execute(
                "UPDATE message SET text = '' WHERE ts < ? AND text != '' AND id NOT IN (" + KEEP_REFERENCED + ")",
                (cut,)).rowcount
            dropped = conn.execute(
                "DELETE FROM evidence WHERE ts < ? AND id NOT IN (SELECT evidence_id FROM resolution"
                " WHERE evidence_id IS NOT NULL)", (cut,)).rowcount
    finally:
        conn.close()
    return {"blanked": blanked, "evidence_deleted": dropped}


# --- the reader -----------------------------------------------------------------------------------
def reader():
    """The extractor the cloud reads with: the council, one open model, or (with no model set) the offline
    heuristic, which sends nothing."""
    from .__main__ import EXTRACTORS
    if os.environ.get("SOLOYOLO_COUNCIL"):
        return "council", EXTRACTORS["council"]()
    if os.environ.get("SOLOYOLO_LLM_MODEL"):
        return "open-model", EXTRACTORS["open-model"]()
    return "heuristic", EXTRACTORS["heuristic"]()


def models_of(ex) -> list:
    """The OpenModelExtractors inside an extractor, so their token counts can be read."""
    if hasattr(ex, "models"):
        return list(ex.models.values())
    return [ex] if hasattr(ex, "usage") else []


def prices() -> dict[str, tuple[float, float]]:
    table = dict(PRICES)
    try:
        table.update({k: (float(v[0]), float(v[1])) for k, v in json.loads(os.environ.get("SOLOYOLO_LLM_PRICES") or "{}").items()})
    except (ValueError, TypeError, IndexError):
        print("SOLOYOLO_LLM_PRICES isn't {\"model\": [in, out]}; using the defaults", file=sys.stderr)
    return table


def price(model: str, tokens_in: int, tokens_out: int, table: dict | None = None) -> float | None:
    table = table or prices()
    hit = table.get(model) or next((v for k, v in table.items() if k.lower() in model.lower()), None)
    return None if hit is None else (tokens_in * hit[0] + tokens_out * hit[1]) / 1e6


def read_once(cloud: Cloud, person: str, kind: str, ex, quiet_min: float = 60, max_wait_min: float = 360,
              context: int = 30, top: int = 30) -> dict:
    """One pass over one person's chats that changed and have gone quiet; logs the counts and returns them."""
    from .__main__ import extract
    before = {id(m): dict(m.usage) for m in models_of(ex)}
    stats: dict = {}
    store = Store(cloud.db(person))
    try:
        failed = extract(store, kind, 1000, top=top, changed=True, min_messages=4, ex=ex, context=context,
                         quiet=quiet_min * 60, max_wait=max_wait_min * 60 or None, stats=stats)
    finally:
        store.close()
    row = {k: stats.get(k, 0) for k in ("read", "messages", "chars", "small_talk", "moving")}
    row.update(failed=failed, reader=getattr(ex, "name", kind), calls=0, tokens_in=0, tokens_out=0, cost_usd=0.0)
    table, unpriced = prices(), False
    for m in models_of(ex):
        b = before.get(id(m), {"calls": 0, "tokens_in": 0, "tokens_out": 0})
        d = {k: m.usage[k] - b[k] for k in ("calls", "tokens_in", "tokens_out")}
        for k, v in d.items():
            row[k] += v
        cost = price(m.model, d["tokens_in"], d["tokens_out"], table)
        unpriced |= cost is None and d["calls"] > 0
        row["cost_usd"] += cost or 0.0
    row["cost_usd"] = round(row["cost_usd"], 6)
    if unpriced:
        row["unpriced"] = True
    if row["read"] or row["calls"]:
        cloud.log_usage(person, row)
    return row


def watch(cloud: Cloud, every_min: float = 10, once: bool = False, **kw) -> None:
    """Every few minutes, a pass over each person in turn. After it, the text of what was read is blanked (keep
    less) and so is any text past the backstop. Prints counts only."""
    kind, ex = reader()
    days, keep = retain_days(), keep_context()
    kept = ("until read, then only the items" + (f" and the newest {keep} lines per chat" if keep else "")
            if keep is not None else "after reading too")
    print(f"reading with {getattr(ex, 'name', kind)}; message text kept {kept}; never past {days:g} days", flush=True)
    while True:
        for person in cloud.people():
            try:
                row = read_once(cloud, person, kind, ex, **kw)
                if row["read"] or row["moving"]:
                    print(f"{person}: read {row['read']} chats, {row['messages']} messages, {row['tokens_in']} tokens in,"
                          f" {row['tokens_out']} out, ${row['cost_usd']:.4f}; {row['moving']} still moving", flush=True)
                out = retain(cloud.db(person), days)
                out["read_blanked"] = forget_read(cloud.db(person), keep) if keep is not None else 0
                if any(out.values()):
                    print(f"{person}: blanked {out['read_blanked']} read and {out['blanked']} old messages, deleted"
                          f" {out['evidence_deleted']} evidence lines", flush=True)
            except Exception as err:  # one person's broken store mustn't stop everyone else's reads
                print(f"{person}: pass failed: {type(err).__name__}: {str(err)[:200]}", file=sys.stderr, flush=True)
        if once:
            return
        time.sleep(every_min * 60)


# --- the server's own connectord (only when it holds keys) -------------------------------------------
def confidential_vm(root: str = "/") -> str | None:
    """Which confidential-computing guest this is, if any: "AMD SEV-SNP", "Intel TDX" or "AMD SEV". Best effort, from
    the guest devices and CPU flags Linux shows; SOLOYOLO_CONFIDENTIAL names it where those aren't visible (a
    container without /dev access). A VM that is confidential keeps its memory encrypted from the host, so a
    provider's operator or a host exploit sees ciphertext; the keys this server unseals live in that memory."""
    said = (os.environ.get("SOLOYOLO_CONFIDENTIAL") or "").strip().lower()
    if said in ("sev-snp", "snp"):
        return "AMD SEV-SNP"
    if said == "tdx":
        return "Intel TDX"
    r = Path(root)
    if (r / "dev/sev-guest").exists():
        return "AMD SEV-SNP"
    if (r / "dev/tdx_guest").exists() or (r / "dev/tdx-guest").exists():
        return "Intel TDX"
    try:
        flags = next((ln.split(":", 1)[1].split() for ln in (r / "proc/cpuinfo").read_text().splitlines()
                      if ln.startswith("flags")), [])
    except OSError:
        flags = []
    if "tdx_guest" in flags:
        return "Intel TDX"
    if "sev_snp" in flags:
        return "AMD SEV-SNP"
    if "sev_es" in flags or "sev" in flags:
        return "AMD SEV"
    return None


def safeguards() -> str | None:
    """Why this server may not hold anyone's keys right now, or None. Checked before every link and sync."""
    if not os.environ.get("SOLOYOLO_KEY_SERVICE"):
        return ("This server isn't set up to keep WhatsApp keys safely yet (no key service), so it won't link. "
                "The owner can set SOLOYOLO_KEY_SERVICE: docs/DEPLOY.md.")
    if confidential_vm() is None and os.environ.get("SOLOYOLO_REQUIRE_CONFIDENTIAL", "1") != "0":
        return ("This server isn't running on a confidential VM, so it won't hold WhatsApp keys. "
                "The owner can move it to one: docs/DEPLOY.md.")
    return None


class CloudSetup(setup.Setup):
    """Setup for one person on the cloud server. Its connectord sends to the hub like any other connector, so the
    hub stays the only writer of messages. Linking here means the server keeps that account's keys, so it's off
    unless SOLOYOLO_CLOUD_HOLDS_KEYS=1."""

    def __init__(self, cloud: Cloud, person: str, hub: str, holds_keys: bool):
        super().__init__(cloud.db(person))
        self.cloud, self.person, self.hub, self.holds_keys = cloud, person, hub, holds_keys
        self.data = cloud.dir(person) / "connector"

    def _argv(self, *args: str) -> list[str]:
        self.data.mkdir(mode=0o700, exist_ok=True)
        tok = self.data / "connector-token"
        if not tok.exists():  # connectord reads it from beside its data (cmd/connectord/main.go)
            t = self.cloud.connector_token(self.person, "This server", list(CLOUD_NETWORKS), token_id="cloud")
            fd = os.open(tok, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(t)
        return [str(self.connectord), "--data", str(self.data), "--server", self.hub, *args]

    def _env(self) -> dict:
        """The key service binds each sealed key to this context, so one person's file can't open as another's."""
        base = os.environ.get("SOLOYOLO_KEY_CONTEXT") or "soloyolo"
        return {**os.environ, "SOLOYOLO_KEY_CONTEXT": f"{base}/{self.person}"}

    def running(self) -> bool:  # other people's connectords run on this machine too: only ours counts
        return bool(self.proc and self.proc.poll() is None)

    def link(self, phone_number: str) -> dict:
        if not self.holds_keys:
            raise ValueError(NO_KEYS)
        if why := safeguards():
            raise ValueError(why)
        return super().link(phone_number)

    def tg_link(self, phone_number: str) -> dict:
        if not self.holds_keys:
            raise ValueError(NO_KEYS)
        if why := safeguards():
            raise ValueError(why)
        return super().tg_link(phone_number)

    def sync(self) -> dict:
        if not self.holds_keys:
            raise ValueError(NO_KEYS)
        if why := safeguards():
            raise ValueError(why)
        return super().sync()

    def unlink(self, network: str) -> dict:
        if not self.holds_keys and not (self.data / "relay.db").exists():
            raise ValueError("This server never linked an account of yours, so there's nothing here to disconnect. "
                             "If a computer of yours sends to it, disconnect there.")
        return super().unlink(network)

    def _forget(self, network: str) -> None:
        """The hub copied the server's own account into the person's store at hello; drop it, so status agrees."""
        conn = sqlite3.connect(self.db, timeout=30)
        try:
            with conn:
                conn.execute("DELETE FROM account WHERE network = ? AND id LIKE 'cloud:%'", (network,))
        except sqlite3.OperationalError:
            pass  # no account table: the hub never said hello for this person
        finally:
            conn.close()

    def has_accounts(self) -> bool:
        return self.own_accounts()

    def read(self, extractor: str) -> dict:
        raise ValueError(MAC_ONLY["/api/setup/read"])

    def exports(self) -> list[dict]:
        return []

    def own_accounts(self) -> bool:
        """The server's connectord has a linked account (its relay.db), so it should be syncing."""
        try:
            conn = sqlite3.connect(f"file:{self.data / 'relay.db'}?mode=ro", uri=True)
            try:
                return conn.execute("SELECT 1 FROM account WHERE remote_user != ''").fetchone() is not None
            finally:
                conn.close()
        except sqlite3.Error:
            return False

    def _account_ids(self) -> set[str] | None:
        """Accounts the person's store knows (a disconnected one is gone even if the hub's status file still lists it)."""
        try:
            conn = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
            try:
                return {r[0] for r in conn.execute("SELECT id FROM account")}
            finally:
                conn.close()
        except sqlite3.Error:
            return None

    def status(self) -> dict:
        out = super().status()
        st = self.cloud.connector_status(self.person)
        live = {a.split(":", 1)[-1].split("-")[0] for a, s in st.get("accounts", {}).items()
                if s.get("state") in ("connected", "syncing")}
        blocked = safeguards() if self.holds_keys else None
        out["ready"] = self.holds_keys and self.connectord.exists() and blocked is None
        out["claude"] = False
        out["whatsapp"]["syncing"] = out["whatsapp"]["linked"] and (self.running() or "whatsapp" in live)
        known = self._account_ids()
        out["cloud"] = {"holds_keys": self.holds_keys, "blocked": blocked, "sealed": bool(os.environ.get("SOLOYOLO_KEY_SERVICE")),
                        "confidential": confidential_vm(),
                        "connectors": [{"name": c.get("name"), "seen": c.get("seen"), "accounts": c.get("accounts")}
                                       for c in st.get("connectors", {}).values()],
                        "accounts": [{"network": a.split(":", 1)[-1].split("-")[0], "state": s.get("state"),
                                      "error": s.get("error")} for a, s in st.get("accounts", {}).items()
                                     if known is None or a in known]}
        return out


class Supervisor:
    """One CloudSetup per person, started on first use. With keys held, keeps each linked person's connectord
    syncing, and stops it once their folder is deleted."""

    def __init__(self, cloud: Cloud, hub: str, holds_keys: bool):
        self.cloud, self.hub, self.holds_keys = cloud, hub, holds_keys
        self.setups: dict[str, CloudSetup] = {}
        self.lock = threading.Lock()

    def get(self, person: str) -> CloudSetup:
        with self.lock:
            if person not in self.setups:
                self.setups[person] = CloudSetup(self.cloud, person, self.hub, self.holds_keys)
            return self.setups[person]

    def tick(self) -> None:
        people = set(self.cloud.people())
        with self.lock:
            gone = [p for p in self.setups if p not in people]
            for p in gone:
                self.setups.pop(p).stop()
        if not self.holds_keys:
            return
        if why := safeguards():  # never start a connectord that would keep keys unprotected
            if not getattr(self, "warned", False):
                print(f"supervisor: not syncing anyone: {why}", file=sys.stderr, flush=True)
                self.warned = True
            return
        for p in people:
            s = self.get(p)
            if not s.running() and s.own_accounts() and s.connectord.exists():
                with s.lock:
                    s.wa = {"state": "linked", "code": None, "message": None}
                    s._start("sync")

    def run(self, every: float = 60) -> None:
        while True:
            try:
                self.tick()
            except Exception as err:
                print(f"supervisor: {type(err).__name__}: {str(err)[:200]}", file=sys.stderr, flush=True)
            time.sleep(every)

    def stop(self) -> None:
        with self.lock:
            for s in self.setups.values():
                s.stop()


# --- the API --------------------------------------------------------------------------------------
class Pairing:
    """Wrong invite codes per client address, so codes can't be guessed. In memory: a restart forgives."""

    def __init__(self):
        self.misses: dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def blocked(self, who: str, now: float | None = None) -> bool:
        now = now or time.time()
        with self.lock:
            recent = [t for t in self.misses.get(who, []) if t > now - 3600]
            self.misses[who] = recent
            total = sum(len(v) for v in self.misses.values())
            return len(recent) >= PAIR_TRIES or total >= 20 * PAIR_TRIES

    def miss(self, who: str) -> None:
        with self.lock:
            self.misses.setdefault(who, []).append(time.time())


class CloudHandler(server.Handler):
    """The same API as the Mac's server, for many people: the device token picks the person's folder. Nothing is
    'local' here (it sits behind Caddy), so every /api route but signing in needs a token."""

    def __init__(self, *args, cloud: Cloud, sup: Supervisor, pairing: Pairing, url: str | None, **kwargs):
        self.cloud, self.sup, self.pairing, self.person, self.checked = cloud, sup, pairing, None, False
        super().__init__(*args, db="", port=0, remote={"url": url, "how": "cloud"}, **kwargs)

    def _local(self) -> bool:
        return False

    def _client(self) -> str:
        if env_flag("SOLOYOLO_TRUST_PROXY"):  # Caddy sets it; without a proxy in front, a client could forge it
            fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            if fwd:
                return fwd
        return self.client_address[0]

    def _who(self) -> str | None:
        """The person this request's device token belongs to. Checked against their own file every time, so a
        revoked phone stops at once."""
        header = self.headers.get("Authorization")
        if not header:
            return None
        for person in self.cloud.people():
            if phone.check(self.cloud.db(person), header):
                return person
        return None

    def _gate(self) -> bool:
        if self.checked:  # the base do_GET and do_POST call it again after ours
            return True
        self.device = self.person = None
        route = urlsplit(self.path).path
        if route == "/healthz":
            self._send(b"ok\n", "text/plain")
            return False
        if not route.startswith("/api/"):
            if self.command == "GET":
                self.checked = True
                return True  # the app itself; it signs in before it shows anything of yours
            self._send(b"not found", "text/plain", 404)
            return False
        if route in ("/api/cloud",) or (self.command == "POST" and route == "/api/phone/pair"):
            self.checked = True
            return True
        if route in MAC_ONLY or route in server.LIVE_ROUTES:
            self._send(MAC_ONLY.get(route, "Not on the cloud server yet.").encode(), "text/plain", 409)
            return False
        person = self._who()
        if not person:
            self._send(b"not signed in: open the app and enter your invite code", "text/plain", 401)
            return False
        self.person, self.db, self.device = person, self.cloud.db(person), "cloud"
        self.checked = True
        return True

    def do_GET(self) -> None:
        if not self._gate():
            return
        route = urlsplit(self.path).path
        if route == "/api/cloud":  # what the app needs before signing in
            c = consent()
            return self._json({"cloud": True, "consent": c, "ready": c is not None,
                               "holds_keys": self.sup.holds_keys,
                               "retain_days": retain_days(), "keep_context": keep_context()})
        if route == "/api/setup":
            return self._json(self.sup.get(self.person).status())
        if route == "/api/usage":  # their own counts, for the app's settings
            return self._json(self.cloud.usage(self.person))
        if route == "/api/phone":
            return self._json({"on": True, "url": self.remote["url"], "how": "cloud", "devices": phone.devices(self.db)})
        super().do_GET()

    def handle_one_request(self) -> None:
        self.checked = False  # per request: a kept-alive connection carries several
        super().handle_one_request()

    def _phone(self, what: str, length: int) -> None:
        if what != "pair":
            if what == "revoke" and self.person:  # a phone may sign itself or another of yours out
                return super()._phone(what, length)
            return self._send(MAC_ONLY["/api/phone/code"].encode(), "text/plain", 409)
        try:
            req = json.loads(self.rfile.read(length))
            code, name, agreed = req["code"], req.get("name") or "Phone", req.get("consent")
            if not (isinstance(code, str) and isinstance(name, str) and (agreed is None or isinstance(agreed, str))):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(b"bad request", "text/plain", 400)
        who = self._client()
        if self.pairing.blocked(who):
            return self._send(b"Too many wrong codes. Try again in an hour.", "text/plain", 429)
        c = consent()
        if c is None:
            return self._send(b"This server isn't taking sign-ins yet: its owner hasn't added the consent text.",
                              "text/plain", 503)
        if not self.cloud.invite_for(code):
            self.pairing.miss(who)
            return self._send(b"That invite code didn't work. Check it, or ask for a new one.", "text/plain", 403)
        if agreed != c["version"]:
            body = json.dumps({"error": "Read and agree to this first.", "consent": c}).encode()
            return self._send(body, "application/json", 412)
        try:
            out = self.cloud.redeem(code, name, c)
        except ValueError as err:
            self.pairing.miss(who)
            return self._send(str(err).encode(), "text/plain", 403)
        return self._json({"id": out["id"], "name": out["name"], "token": out["token"]})

    def _setup_for(self) -> setup.Setup:
        return self.sup.get(self.person)


def serve(cloud: Cloud, port: int = 8765, bind: str = "127.0.0.1", url: str | None = None, hub: str | None = None) -> None:
    holds = env_flag("SOLOYOLO_CLOUD_HOLDS_KEYS")
    hub = hub or os.environ.get("SOLOYOLO_HUB_URL") or "http://127.0.0.1:8766"
    sup = Supervisor(cloud, hub, holds)
    threading.Thread(target=sup.run, daemon=True).start()
    if consent() is None:
        print("No consent text (SOLOYOLO_CONSENT_FILE): nobody can sign in until there is one.", file=sys.stderr)
    if holds and (why := safeguards()):
        print(f"Holding keys is on, but: {why}", file=sys.stderr)
    elif holds:
        print(f"Keys sealed with {os.environ['SOLOYOLO_KEY_SERVICE'].split(':', 1)[0]} on {confidential_vm() or 'a VM the owner said is confidential'}.",
              file=sys.stderr)
    httpd = ThreadingHTTPServer((bind, port), partial(CloudHandler, cloud=cloud, sup=sup, pairing=Pairing(), url=url))
    print(f"soloyolo cloud API on http://{bind}:{port} for {len(cloud.people())} people;"
          f" {'this server links accounts and holds their keys' if holds else 'accounts link on each person’s own computer'}",
          flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sup.stop()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="python -m spike cloud", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", help="the server's data folder (default $SOLOYOLO_CLOUD_ROOT or /srv/soloyolo)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("users", help="list people: messages, phones, connectors, last 30 days of reading")
    p = sub.add_parser("add-user", help="make a folder and an empty store for a new person")
    p.add_argument("person")
    p = sub.add_parser("invite", help="a one-time code that signs one phone in as this person (7 days)")
    p.add_argument("person")
    p = sub.add_parser("connector-token", help="a token for a connectord --server, e.g. on their Mac for iMessage")
    p.add_argument("person")
    p.add_argument("--name", default="My computer")
    p.add_argument("--networks", default="", help="comma-separated networks it may send (default: any)")
    p = sub.add_parser("revoke-connector", help="stop a connector token working")
    p.add_argument("person")
    p.add_argument("token_id")
    p = sub.add_parser("delete-user", help="delete a person's folder: store, tokens, keys, logs")
    p.add_argument("person")
    p.add_argument("--yes", action="store_true", help="don't ask")
    p = sub.add_parser("usage", help="reading counts and cost per person")
    p.add_argument("--days", type=float, default=30)
    p = sub.add_parser("retain", help="blank read and old message text now (the reader does both itself)")
    p.add_argument("--days", type=float, default=None)
    p = sub.add_parser("serve", help="the app's API")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--url", help="the address the app uses, e.g. https://soloyolo.example.com")
    p.add_argument("--hub", help="where this server's own connectord sends (default $SOLOYOLO_HUB_URL)")
    p = sub.add_parser("watch", help="read changed chats for everyone, every few minutes")
    p.add_argument("--every", type=float, default=10, help="minutes between passes")
    p.add_argument("--quiet", type=float, default=60, help="read a chat once it's had no message for this many minutes")
    p.add_argument("--max-wait", type=float, default=360, help="but never leave a message unread longer than this")
    p.add_argument("--context", type=int, default=30)
    p.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    cloud = Cloud(a.root)
    try:
        if a.cmd == "users":
            for person in cloud.people():
                store = Store(cloud.db(person))
                try:
                    msgs = store.conn.execute("SELECT COUNT(*) FROM message").fetchone()[0]
                finally:
                    store.close()
                u = cloud.usage(person)
                print(f"{person}: {msgs} messages, {len(phone.devices(cloud.db(person)))} phones,"
                      f" {len(cloud.connector_tokens(person))} connectors; 30 days: {u['read']} chats read, ${u['cost_usd']:.2f}")
            if not cloud.people():
                print("Nobody yet: python -m spike cloud add-user <person>")
        elif a.cmd == "add-user":
            print(f"Made {cloud.add_user(a.person)}. Next: python -m spike cloud invite {a.person}")
        elif a.cmd == "invite":
            code = cloud.invite(a.person)
            print(f"{code}\nGive this to {a.person}. It signs in one phone, once, within 7 days.")
        elif a.cmd == "connector-token":
            nets = [n.strip() for n in a.networks.split(",") if n.strip()]
            print(cloud.connector_token(a.person, a.name, nets))
            print("Shown once. On that computer: SOLOYOLO_CONNECTOR_TOKEN=<it> connectord --server <this server> link ...",
                  file=sys.stderr)
        elif a.cmd == "revoke-connector":
            print("Revoked." if cloud.revoke_connector(a.person, a.token_id) else "No such token.")
        elif a.cmd == "delete-user":
            if not a.yes and input(f"Delete everything of {a.person}? Type their id: ").strip() != a.person:
                print("Not deleted.")
                return 1
            cloud.delete_user(a.person)
            print(f"Deleted {a.person}'s folder. Ask them to log this server out in WhatsApp (Linked devices) if it"
                  " held their keys. Backups that hold it roll off on their own schedule.")
        elif a.cmd == "usage":
            for person in cloud.people():
                print(f"{person}: {json.dumps(cloud.usage(person, a.days))}")
        elif a.cmd == "retain":
            days, keep = a.days or retain_days(), keep_context()
            for person in cloud.people():
                out = retain(cloud.db(person), days)
                out["read_blanked"] = forget_read(cloud.db(person), keep) if keep is not None else 0
                print(f"{person}: {json.dumps(out)}")
        elif a.cmd == "serve":
            serve(cloud, a.port, a.bind, a.url, a.hub)
        elif a.cmd == "watch":
            watch(cloud, a.every, a.once, quiet_min=a.quiet, max_wait_min=a.max_wait, context=a.context)
    except ValueError as err:
        print(err, file=sys.stderr)
        return 2
    return 0

