"""Turn a Mobile E2E run's log back into the screenshots it printed (the "Print every screenshot" step).

    gh api repos/OWNER/REPO/actions/jobs/JOB_ID/logs > e2e.log
    python3 scripts/screens-from-log.py e2e.log out-dir/
"""
import base64
import re
import sys
from pathlib import Path

log, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
name, n = None, 0
for line in log.read_text(errors="replace").splitlines():
    body = re.sub(r"^\S+Z ", "", line)  # GitHub puts a timestamp before every line
    if body.startswith("=== SHOT "):
        name = re.sub(r"[^A-Za-z0-9_.-]", "_", body[len("=== SHOT "):].strip())
    elif name and body and not body.startswith("==="):
        (out / f"{name}.jpg").write_bytes(base64.b64decode(body))
        n, name = n + 1, None
print(f"{n} screenshots in {out}")
