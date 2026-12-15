# soloyolo

A local-first personal CRM that reads what you actually said in your messages, reminds you of the promises
you made, and lets you follow through. Beeper has the messages but doesn't understand the people behind them;
Mesh understands the people but can't see what you said or send anything. soloyolo aims to do both, on your machine.

| Path | What it is | State |
|---|---|---|
| `REPORT.md` | Teardown of how Beeper and Mesh work | Research |
| `BUILD-WITHOUT-BEEPER.md` | The plan: own the data model, use protocol libraries directly | Current plan |
| `spike/` | **Start here.** Tests the thesis: extract promises and asks from your message threads, view them locally | Runs; tested offline |
| `connectord/` | Go daemon: iMessage and WhatsApp adapters → one SQLite store, JSON-RPC over stdio | Builds; unit-tested; not run on a Mac |
| `site/` | Landing hero, an animated demo built with the Stageshow skill | Builds; filmed and gated |
| `mini_mesh.py` | Mesh-style ranking from message counts alone (the baseline to beat) | Runs |
| `refs/` | Reference repos (submodules). Mesh's proprietary files are local-only, see `refs/README.md` | Reference |

`spike/` and `connectord/` share one schema: `connectord/internal/store/core.sql`.

## Quick start

On a Mac or a Linux machine (Ubuntu, Debian, a Raspberry Pi, an ARM VM), with Python 3.10 or newer:

```bash
curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/main/install.sh | bash
```

It downloads the latest release into `~/.soloyolo` and checks every file against its `SHA256SUMS`, so you
don't need Go or Node. It asks one question (which reader finds your promises: your Claude Code subscription,
Ollama, an API key, or decide later) and starts the background services. Then it opens
http://127.0.0.1:8765/welcome, where you link WhatsApp and Telegram. It never uses sudo. Run the same line
again to update. Your data and your reader are kept. `~/.soloyolo/app/uninstall.sh` removes it and keeps your data
(`--purge` deletes that too). Without questions: `curl -fsSL … | SOLOYOLO_READER=later bash`. Every setting is
listed at the top of `install.sh`. Details: `docs/RUNNING-DAILY.md`.

### Developing

From the repository root:

```bash
pip install -r spike/requirements.txt && python -m spike demo
```

```bash
(cd connectord && go test ./...)
```

```bash
(cd site && npm install && npm run dev)
```

```bash
bash scripts/test-install.sh   # install.sh against a fake release, nothing started
```

A release is cut by pushing a tag (`git tag v0.1.0 && git push origin v0.1.0`). `.github/workflows/release.yml`
builds connectord for macOS and Linux (arm64 and amd64) and the web app, then attaches them with `SHA256SUMS`.

## The next decision

Run the spike on your own last 90 days of messages (`spike/README.md`, "How to judge the result"). If it finds
real promises you'd forgotten, wire `connectord` to the spike's viewer. If it doesn't, the thesis needs rethinking
before more plumbing gets built.
