"""python -m unittest spike.test_cloud  (offline, made-up data: the multi-person cloud server. Invites and consent,
one person never seeing another's store, what's off on a shared server, retention, and the per-person usage log.)"""
import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from spike import cloud, phone
from spike.extract import Commitment, Extraction
from spike.store import Store

OLD = time.time() - 10 * 86400  # quiet long ago: read on the first pass


def rows(handle, texts, start=OLD, prefix="m"):
    return [SimpleNamespace(guid=f"{prefix}{handle}{i}", handle=handle, ts=start + i * 60, from_me=i % 2 == 1, text=t)
            for i, t in enumerate(texts)]


class CloudTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cloud = cloud.Cloud(self.root)
        self.consent = self.root / "consent.md"
        self.consent.write_text("Made-up consent text for tests.")
        self.env = mock.patch.dict(os.environ, {"SOLOYOLO_CONSENT_FILE": str(self.consent)}, clear=False)
        self.env.start()
        for k in ("SOLOYOLO_CLOUD_HOLDS_KEYS", "SOLOYOLO_COUNCIL", "SOLOYOLO_LLM_MODEL", "SOLOYOLO_LLM_PRICES",
                  "SOLOYOLO_KEY_SERVICE", "SOLOYOLO_CONFIDENTIAL", "SOLOYOLO_REQUIRE_CONFIDENTIAL",
                  "SOLOYOLO_KEEP_CONTEXT", "SOLOYOLO_RETAIN_DAYS"):
            os.environ.pop(k, None)
        self.servers = []

    def tearDown(self):
        for h in self.servers:
            h.shutdown()
            h.server_close()
        self.env.stop()
        self.tmp.cleanup()

    def start(self, holds_keys=False):
        sup = cloud.Supervisor(self.cloud, "http://hub:8766", holds_keys=holds_keys)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(cloud.CloudHandler, cloud=self.cloud, sup=sup,
                                                              pairing=cloud.Pairing(), url="https://soloyolo.example.com"))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.servers.append(httpd)
        return httpd.server_address[1]

    def call(self, port, path, body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers=headers,
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read()
                return r.status, json.loads(raw) if "json" in r.headers.get("Content-Type", "") else raw
        except urllib.error.HTTPError as err:
            raw = err.read()
            return err.code, json.loads(raw) if "json" in (err.headers.get("Content-Type") or "") else raw

    def person(self, pid, texts=("Can you send the deck by Friday?", "Yes, I'll send it tomorrow")):
        self.cloud.add_user(pid)
        s = Store(self.cloud.db(pid))
        s.add_messages("whatsapp", rows(f"+1555{pid}", texts), {f"+1555{pid}": f"Friend of {pid}"})
        s.close()

    def sign_in(self, port, pid):
        code = self.cloud.invite(pid)
        status, out = self.call(port, "/api/phone/pair", {"code": code, "name": "Test phone"})
        self.assertEqual(status, 412)
        status, out = self.call(port, "/api/phone/pair", {"code": code, "name": "Test phone",
                                                          "consent": out["consent"]["version"]})
        self.assertEqual(status, 200, out)
        return out["token"]

    def test_invite_consent_and_sign_in(self):
        self.person("asha")
        port = self.start()
        self.assertEqual(self.call(port, "/healthz")[0], 200)
        status, info = self.call(port, "/api/cloud")
        self.assertTrue(info["ready"])
        self.assertFalse(info["holds_keys"])
        self.assertEqual(self.call(port, "/api/phone/pair", {"code": "AAAA-BBBB"})[0], 403)
        code = self.cloud.invite("asha")
        status, out = self.call(port, "/api/phone/pair", {"code": code})
        self.assertEqual(status, 412)
        self.assertIn("Made-up consent", out["consent"]["text"])
        status, out = self.call(port, "/api/phone/pair", {"code": code.lower().replace("-", " "), "consent": out["consent"]["version"]})
        self.assertEqual(status, 200, out)
        self.assertEqual(json.loads((self.root / "users/asha/consent.json").read_text())["device"], out["id"])
        # used once
        self.assertEqual(self.call(port, "/api/phone/pair", {"code": code, "consent": "x"})[0], 403)
        self.assertEqual(self.call(port, "/api/people")[0], 401)
        status, people = self.call(port, "/api/people", token=out["token"])
        self.assertEqual(status, 200)
        self.assertEqual([p["name"] for p in people], ["Friend of asha"])

    def test_no_consent_text_no_sign_in(self):
        self.person("asha")
        port = self.start()
        os.environ.pop("SOLOYOLO_CONSENT_FILE")
        self.assertEqual(self.call(port, "/api/phone/pair", {"code": self.cloud.invite("asha")})[0], 503)

    def test_consent_leaves_out_owner_notes(self):
        self.consent.write_text("<!-- draft: rewrite me -->\n# Before you join\nPlain text.<!-- and\nthis -->\n")
        c = cloud.consent()
        self.assertEqual(c["text"], "# Before you join\nPlain text.")
        self.consent.write_text("<!-- only a note -->")
        self.assertIsNone(cloud.consent())

    def test_people_are_kept_apart(self):
        self.person("asha")
        self.person("ravi")
        port = self.start()
        a, r = self.sign_in(port, "asha"), self.sign_in(port, "ravi")
        self.assertEqual([p["name"] for p in self.call(port, "/api/people", token=a)[1]], ["Friend of asha"])
        self.assertEqual([p["name"] for p in self.call(port, "/api/people", token=r)[1]], ["Friend of ravi"])
        ravi_person = self.call(port, "/api/people", token=r)[1][0]["id"]
        # asha's token on ravi's ids reads asha's store, where that id is asha's own friend (ids are per store)
        status, p = self.call(port, f"/api/person/{ravi_person}", token=a)
        self.assertNotIn("ravi", json.dumps(p))
        phone.revoke(self.cloud.db("asha"), "all")
        self.assertEqual(self.call(port, "/api/people", token=a)[0], 401)

    def test_shared_server_limits(self):
        self.person("asha")
        port = self.start()
        t = self.sign_in(port, "asha")
        self.assertEqual(self.call(port, "/api/setup/read", {"extractor": "heuristic"}, token=t)[0], 409)
        self.assertEqual(self.call(port, "/api/phone/code", {}, token=t)[0], 409)
        self.assertEqual(self.call(port, "/api/live/token", {}, token=t)[0], 409)
        status, body = self.call(port, "/api/setup/whatsapp", {"phone": "15550000001"}, token=t)
        self.assertEqual(status, 400)
        self.assertIn(b"never holds your WhatsApp", body)
        status, s = self.call(port, "/api/setup", token=t)
        self.assertEqual(status, 200)
        self.assertFalse(s["cloud"]["holds_keys"])
        self.assertEqual(s["exports"], [])

    def test_confidential_vm_is_detected(self):
        root = Path(self.tmp.name) / "vm"
        (root / "proc").mkdir(parents=True)
        (root / "proc/cpuinfo").write_text("processor\t: 0\nflags\t\t: fpu vme sse2 avx\n")
        self.assertIsNone(cloud.confidential_vm(str(root)))
        (root / "proc/cpuinfo").write_text("flags\t\t: fpu tdx_guest avx\n")
        self.assertEqual(cloud.confidential_vm(str(root)), "Intel TDX")
        (root / "proc/cpuinfo").write_text("flags\t\t: fpu sev sev_es avx\n")
        self.assertEqual(cloud.confidential_vm(str(root)), "AMD SEV")
        (root / "dev").mkdir()
        (root / "dev/sev-guest").write_text("")
        self.assertEqual(cloud.confidential_vm(str(root)), "AMD SEV-SNP")
        with mock.patch.dict(os.environ, {"SOLOYOLO_CONFIDENTIAL": "tdx"}):
            self.assertEqual(cloud.confidential_vm(str(Path(self.tmp.name) / "nothing")), "Intel TDX")

    def test_holding_keys_needs_a_key_service_and_a_confidential_vm(self):
        self.person("asha")
        st = cloud.CloudSetup(self.cloud, "asha", "http://hub:8766", holds_keys=True)
        with mock.patch.object(cloud, "confidential_vm", return_value=None):
            with self.assertRaisesRegex(ValueError, "no key service"):
                st.link("919800000000")
            os.environ["SOLOYOLO_KEY_SERVICE"] = "file:/made/up.key"
            with self.assertRaisesRegex(ValueError, "confidential VM"):
                st.sync()
            self.assertFalse(st.status()["ready"])
            self.assertIn("confidential", st.status()["cloud"]["blocked"])
            os.environ["SOLOYOLO_REQUIRE_CONFIDENTIAL"] = "0"  # a test box, the owner's call
            self.assertIsNone(cloud.safeguards())
        with mock.patch.object(cloud, "confidential_vm", return_value="AMD SEV-SNP"):
            os.environ.pop("SOLOYOLO_REQUIRE_CONFIDENTIAL")
            self.assertIsNone(cloud.safeguards())
            self.assertEqual(st.status()["cloud"]["confidential"], "AMD SEV-SNP")
            self.assertTrue(st.status()["cloud"]["sealed"])

    def test_disconnect_logs_out_and_wipes(self):
        self.person("asha")
        bin_dir = Path(self.tmp.name) / "bin"
        bin_dir.mkdir()
        log = bin_dir / "calls"
        fake = bin_dir / "connectord"
        # A made-up connectord: logout wipes its keys file and says WhatsApp couldn't be told (exit 3).
        fake.write_text(f"#!/bin/sh\necho \"$@\" >> {log}\n"
                        "case \"$*\" in *logout*) rm -f \"$2/keys.sealed\"; exit 3;; esac\nsleep 30\n")
        fake.chmod(0o755)
        os.environ["SOLOYOLO_CONNECTORD"] = str(fake)
        s = Store(self.cloud.db("asha"))
        s.conn.execute("CREATE TABLE account (id TEXT PRIMARY KEY, network TEXT, remote_user TEXT)")  # the hub's table
        s.conn.execute("INSERT INTO account(id, network, remote_user) VALUES ('cloud:whatsapp-1', 'whatsapp', 'x')")
        s.conn.execute("INSERT INTO account(id, network, remote_user) VALUES ('mac:imessage-1', 'imessage', 'y')")
        s.conn.commit()
        s.close()
        port = self.start(holds_keys=True)
        t = self.sign_in(port, "asha")
        status, body = self.call(port, "/api/setup/unlink", {"network": "whatsapp"}, token=t)
        self.assertEqual(status, 200, body)  # holds keys: there is a connector folder to wipe
        conn_dir = self.root / "users/asha/connector"
        (conn_dir / "keys.sealed").write_text("sealed made-up keys")
        status, out = self.call(port, "/api/setup/unlink", {"network": "whatsapp"}, token=t)
        self.assertEqual(status, 200, out)
        self.assertFalse(out["told"])
        self.assertIn("Linked devices", out["note"])
        self.assertFalse((conn_dir / "keys.sealed").exists())
        self.assertIn(f"--data {conn_dir} --server http://hub:8766 logout --network whatsapp", log.read_text())
        self.assertEqual(cloud.CloudSetup(self.cloud, "asha", "h", True)._env()["SOLOYOLO_KEY_CONTEXT"], "soloyolo/asha")
        s = Store(self.cloud.db("asha"))
        self.assertEqual([r[0] for r in s.conn.execute("SELECT id FROM account")], ["mac:imessage-1"])
        s.close()
        self.assertFalse(out["status"]["whatsapp"]["linked"])
        self.assertEqual(self.call(port, "/api/setup/unlink", {"network": "imessage"}, token=t)[0], 400)

    def test_disconnect_with_nothing_held(self):
        self.person("asha")
        port = self.start()
        t = self.sign_in(port, "asha")
        status, body = self.call(port, "/api/setup/unlink", {"network": "whatsapp"}, token=t)
        self.assertEqual(status, 400)
        self.assertIn(b"never linked", body)

    def test_wrong_codes_are_limited(self):
        self.person("asha")
        port = self.start()
        for _ in range(cloud.PAIR_TRIES):
            self.assertEqual(self.call(port, "/api/phone/pair", {"code": "WRONGCOD"})[0], 403)
        self.assertEqual(self.call(port, "/api/phone/pair", {"code": self.cloud.invite("asha")})[0], 429)

    def test_connector_tokens_are_hashes(self):
        self.cloud.add_user("asha")
        tok = self.cloud.connector_token("asha", "Made-up Mac", ["imessage"])
        raw = (self.root / "users/asha/connector-tokens.json").read_text()
        self.assertNotIn(tok, raw)
        entry = json.loads(raw)["tokens"][0]
        self.assertEqual(entry["networks"], ["imessage"])
        self.assertTrue(self.cloud.revoke_connector("asha", entry["id"]))
        self.assertEqual(self.cloud.connector_tokens("asha"), [])

    def test_retention(self):
        self.person("asha", ("old line", "old promise: I'll call you", "another old line", "and one more"))
        s = Store(self.cloud.db("asha"))
        s.add_messages("whatsapp", rows("+1555asha", ["a new line"], start=time.time(), prefix="n"))
        ids = [r[0] for r in s.conn.execute("SELECT id FROM message ORDER BY id")]
        pid = s.conn.execute("SELECT person_id FROM message").fetchone()[0]
        s.replace_extraction(pid, [{"owner": "me", "action": "Call", "status": "open", "source_message_id": ids[1]}], [], "test")
        s.close()
        self.assertEqual(cloud.retain(self.cloud.db("asha"), 5), {"blanked": 3, "evidence_deleted": 0})
        s = Store(self.cloud.db("asha"))
        texts = [r[0] for r in s.conn.execute("SELECT text FROM message ORDER BY id")]
        s.close()
        self.assertEqual(texts, ["", "old promise: I'll call you", "", "", "a new line"])

    def test_forget_read_keeps_only_items(self):
        self.person("asha", ("line one", "I'll call you Friday", "line three", "line four"))
        s = Store(self.cloud.db("asha"))
        ids = [r[0] for r in s.conn.execute("SELECT id FROM message ORDER BY id")]
        pid = s.conn.execute("SELECT person_id FROM message").fetchone()[0]
        # The reader read up to the third line and found one item in the second.
        s.replace_extraction(pid, [{"owner": "me", "action": "Call", "status": "open", "source_message_id": ids[1]}],
                             [], "test", last_message_id=ids[2])
        s.add_messages("whatsapp", rows("+1555asha", ["new, not read yet"], start=time.time(), prefix="n"))
        s.close()
        self.assertEqual(cloud.forget_read(self.cloud.db("asha"), 0), 2)
        s = Store(self.cloud.db("asha"))
        texts = [r[0] for r in s.conn.execute("SELECT text FROM message ORDER BY id")]
        # The next read gets no blank lines as context.
        thread = s.thread_since(pid, ids[2], context=30)
        s.close()
        self.assertEqual(texts, ["", "I'll call you Friday", "", "line four", "new, not read yet"])
        self.assertEqual([r["text"] for r in thread], ["I'll call you Friday", "line four", "new, not read yet"])
        self.assertEqual(cloud.forget_read(self.cloud.db("asha"), 0), 0)

    def test_forget_read_can_keep_some_context(self):
        self.person("ravi", ("one", "two", "three", "four"))
        s = Store(self.cloud.db("ravi"))
        ids = [r[0] for r in s.conn.execute("SELECT id FROM message ORDER BY id")]
        s.mark_read(s.conn.execute("SELECT person_id FROM message").fetchone()[0])
        s.close()
        self.assertEqual(cloud.forget_read(self.cloud.db("ravi"), 2), 2)
        s = Store(self.cloud.db("ravi"))
        self.assertEqual([r[0] for r in s.conn.execute("SELECT text FROM message ORDER BY id")], ["", "", "three", "four"])
        s.close()
        self.assertEqual(len(ids), 4)

    def test_keep_context_setting(self):
        for raw, want in (("", 0), ("5", 5), ("all", None), ("ALL", None), ("-3", 0)):
            with mock.patch.dict(os.environ, {"SOLOYOLO_KEEP_CONTEXT": raw}):
                self.assertEqual(cloud.keep_context(), want, raw)
        with mock.patch.dict(os.environ, {"SOLOYOLO_RETAIN_DAYS": ""}):
            self.assertEqual(cloud.retain_days(), 60)

    def test_usage_is_counted_per_person(self):
        self.person("asha", ("Can you send me the deck by Friday?", "Sure, I'll send it Thursday", "Thanks!",
                             "Also can you intro me to Priya?"))

        class Fake:  # an open model that answers with nothing found and reports its tokens
            name, model, remote = "fake gemma-4-26b", "google/gemma-4-26b-a4b-it", False

            def __init__(self):
                self.usage = {"calls": 0, "tokens_in": 0, "tokens_out": 0}

            def extract(self, thread, prior=None):
                self.usage["calls"] += 1
                self.usage["tokens_in"] += 4000
                self.usage["tokens_out"] += 1300
                return Extraction(commitments=[Commitment(kind="promise", owner="them", action="Send the deck", due=None,
                                                          status="open", source_message_id=thread[1]["id"],
                                                          done_message_id=None)], topics=[])

        row = cloud.read_once(self.cloud, "asha", "open-model", Fake())
        self.assertEqual((row["read"], row["calls"], row["tokens_in"], row["tokens_out"]), (1, 1, 4000, 1300))
        self.assertAlmostEqual(row["cost_usd"], (4000 * 0.07 + 1300 * 0.34) / 1e6)
        log = (self.root / "users/asha/usage.jsonl").read_text()
        self.assertNotIn("deck", log)
        self.assertEqual(self.cloud.usage("asha")["read"], 1)
        # nothing new: no second read, no line
        self.assertEqual(cloud.read_once(self.cloud, "asha", "open-model", Fake())["read"], 0)
        self.assertEqual(len(log.splitlines()), 1)

    def test_prices(self):
        self.assertIsNone(cloud.price("some/other-model", 1000, 1000))
        with mock.patch.dict(os.environ, {"SOLOYOLO_LLM_PRICES": '{"some/other-model": [1, 2]}'}):
            self.assertAlmostEqual(cloud.price("some/other-model", 1_000_000, 1_000_000), 3.0)

    def test_delete_user(self):
        self.person("asha")
        self.cloud.delete_user("asha")
        self.assertEqual(self.cloud.people(), [])
        with self.assertRaises(ValueError):
            self.cloud.dir("../etc")


class FakeHost(BaseHTTPRequestHandler):
    """An OpenAI-compatible host that finds nothing and reports made-up token counts."""

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        body = json.dumps({"choices": [{"message": {"content": json.dumps({"commitments": [], "topics": []})}}],
                           "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class HostedScoreTest(unittest.TestCase):
    def test_scores_and_prices_a_setup(self):
        from spike.eval import hosted
        from spike.eval.cases import CASES
        from spike.extract import OpenModelExtractor
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeHost)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        ex = OpenModelExtractor("google/gemma-4-26B-A4B-it", url=f"http://127.0.0.1:{httpd.server_address[1]}/v1", key="made-up")
        r = hosted.score_setup("26b", jobs=2, cases=CASES[:4], ex=ex)
        self.assertEqual((r["calls"], r["tokens_in_per_chat"], r["tokens_out_per_chat"]), (4, 1000, 100))
        self.assertAlmostEqual(r["usd_per_1000_chats"], (1000 * 0.07 + 100 * 0.34) / 1e6 * 1000, places=3)
        self.assertIn("| `26b` |", hosted.table([r]))

    def test_no_key_scores_nothing(self):
        from spike.eval import hosted
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(hosted.main([]), 0)


if __name__ == "__main__":
    unittest.main()
