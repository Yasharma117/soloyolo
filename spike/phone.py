"""Pairing your phone with this server.

`python -m spike serve --phone` listens beyond this Mac (Tailscale is the private route we recommend; your home
Wi-Fi works too). Off the Mac, every /api request needs a device token. A phone gets one by trading a one-time
code: the setup screen (or the terminal) shows a QR code of `soloyolo://pair?url=<this server>&code=<code>`,
the phone's camera opens the app, and the app posts the code to /api/phone/pair.

A code lasts 10 minutes, works once, and dies after 5 wrong tries, so it can't be guessed from the network.
Only hashes of codes and tokens are kept, in phone-devices.json next to the store (mode 600). Revoking a device
deletes its hash; the phone then has to pair again.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

CODE_TTL = 600
MAX_TRIES = 5
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 letters, none that read as another (0/O, 1/I)
SEEN_EVERY = 60  # seconds: how often a device's last_seen is written back
_LOCK = threading.Lock()  # threads in this process; the file lock below covers other processes

try:
    import fcntl
except ImportError:  # Windows: no flock; one process at a time is the best we can do there
    fcntl = None


def path(db: str | Path) -> Path:
    return Path(db).expanduser().resolve().parent / "phone-devices.json"


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _load(db) -> dict:
    try:
        data = json.loads(path(db).read_text())
    except (OSError, ValueError):
        data = {}
    data.setdefault("devices", [])
    data.setdefault("code", None)
    return data


@contextmanager
def _locked(db):
    """Hold the paired-phones file for one read-change-write.

    The server and `python -m spike phone --revoke` are separate processes, so a thread lock alone let the server
    write back a copy it read before a revoke and bring the revoked phone back. flock on a file beside the JSON
    makes every writer wait its turn, whichever process it is in.
    """
    with _LOCK:
        if fcntl is None:
            yield
            return
        p = path(db)
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p.with_suffix(".lock"), os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)  # closing releases the lock


def _save(db, data: dict) -> None:
    p = path(db)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=p.name + ".", suffix=".tmp", dir=p.parent)  # mode 600, a name of its own
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def normalize(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


def new_code(db, now: float | None = None) -> str:
    """A fresh one-time code (the last one stops working), shown as ABCD-EFGH."""
    code = "".join(secrets.choice(ALPHABET) for _ in range(8))
    with _locked(db):
        data = _load(db)
        data["code"] = {"hash": _hash(code), "expires": (now or time.time()) + CODE_TTL, "tries": 0}
        _save(db, data)
    return f"{code[:4]}-{code[4:]}"


def pair(db, code: str, name: str = "Phone", now: float | None = None) -> dict:
    """Trade the one-time code for a device token. Raises ValueError with what to do when it can't."""
    now = now or time.time()
    with _locked(db):
        data = _load(db)
        pending = data["code"]
        if not pending or pending["expires"] < now:
            data["code"] = None
            _save(db, data)
            raise ValueError("That code has expired. Show a new one on your computer and scan it again.")
        if not hmac.compare_digest(pending["hash"], _hash(normalize(code))):
            pending["tries"] += 1
            if pending["tries"] >= MAX_TRIES:
                data["code"] = None
            _save(db, data)
            raise ValueError("That code didn't match. Check it on your computer and try again.")
        data["code"] = None
        out = _add(data, name, now)
        _save(db, data)
    return out


def _add(data: dict, name: str, now: float) -> dict:
    token = secrets.token_urlsafe(32)
    device = {"id": secrets.token_hex(4), "name": (name or "Phone").strip()[:60] or "Phone",
              "hash": _hash(token), "created": now, "last_seen": now}
    data["devices"].append(device)
    return {"id": device["id"], "name": device["name"], "token": token}


def add_device(db, name: str = "Phone", now: float | None = None) -> dict:
    """A device token with no code: for a server that checked something else first (spike/cloud.py's invites)."""
    with _LOCK:
        data = _load(db)
        out = _add(data, name, now or time.time())
        _save(db, data)
    return out


def check(db, header: str | None, now: float | None = None) -> str | None:
    """The paired device this Authorization header belongs to, or None."""
    given = (header or "").removeprefix("Bearer ").strip()
    if not given:
        return None
    digest = _hash(given)
    now = now or time.time()
    with _locked(db):
        data = _load(db)
        for d in data["devices"]:
            if hmac.compare_digest(d["hash"], digest):
                if now - d.get("last_seen", 0) > SEEN_EVERY:
                    d["last_seen"] = now
                    _save(db, data)
                return d["id"]
    return None


def devices(db) -> list[dict]:
    return [{k: d[k] for k in ("id", "name", "created", "last_seen")} for d in _load(db)["devices"]]


def revoke(db, device_id: str) -> bool:
    """Forget a device ("all" forgets every one). True when something was revoked."""
    with _locked(db):
        data = _load(db)
        keep = [] if device_id == "all" else [d for d in data["devices"] if d["id"] != device_id]
        if len(keep) == len(data["devices"]):
            return False
        data["devices"] = keep
        _save(db, data)
    return True


def link(url: str, code: str) -> str:
    return f"soloyolo://pair?url={quote(url, safe='')}&code={normalize(code)}"


# --- which address the phone should use ---------------------------------------------------------------
def tailscale_ip() -> str | None:
    """This machine's Tailscale address, when Tailscale is running here."""
    exe = shutil.which("tailscale") or next(
        (p for p in ("/Applications/Tailscale.app/Contents/MacOS/Tailscale",) if Path(p).exists()), None)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, timeout=3).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return None
    return out[0] if out else None


def lan_ip() -> str | None:
    """The address other devices on this network reach this machine at. Sends nothing (UDP connect only routes)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return None if ip.startswith("127.") else ip


def guess_url(port: int) -> tuple[str | None, str]:
    """(url, how): Tailscale when it's here, else the local network."""
    ip = tailscale_ip()
    if ip:
        return f"http://{ip}:{port}", "tailscale"
    ip = lan_ip()
    return (f"http://{ip}:{port}", "lan") if ip else (None, "none")


def set_url(db, url: str | None) -> None:
    """Remember where the phone reaches this server, so `python -m spike phone` can show a code too."""
    with _locked(db):
        data = _load(db)
        data["url"] = url
        _save(db, data)


def saved_url(db) -> str | None:
    return _load(db).get("url")


def banner(db, url: str | None, how: str) -> str:
    """What `serve --phone` prints: where the phone reaches this computer, and a code to scan."""
    from . import qr
    if not url:
        return ("Listening beyond this computer, but couldn't tell this computer's address. Start again with\n"
                "  python -m spike serve --phone --url http://<this computer's address>:8765")
    where = {"tailscale": f"Your phone reaches this computer over Tailscale at {url}.",
             "lan": f"Your phone reaches this computer on this Wi-Fi at {url}.\n"
                    "Tailscale is safer and works away from home too: see docs/PHONE.md.",
             }.get(how, f"Your phone reaches this computer at {url}.")
    code = new_code(db)
    return (f"{where}\n{qr.terminal(link(url, code))}\n"
            f"Scan it with your phone's camera, or in the app type {url} and the code {code}.\n"
            "The code works once, for 10 minutes. For a new one: the Phone card in Set up, or python -m spike phone.")
