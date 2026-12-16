# Live local test: your Mac, your real chats, your phone

One sitting, about an hour. soloyolo runs on your Mac, reads your WhatsApp and iMessage there, and your
Android phone talks to it over Tailscale. Your messages stay on the Mac.

Each step says how far it has been checked:

- **Tested** means run end to end in a Linux container on made-up data (Dec 15), with the Mac parts
  simulated (`SOLOYOLO_OS=Darwin`, `DRY_RUN=1`, the serve job started the way launchd starts it).
- **Emulator** means the phone app's Maestro flows on the CI Android emulator.
- **Not tested** means it needs your Mac or your phone and nobody has run it yet.

## 0. Before you start

| What | Why | Status |
|---|---|---|
| Python 3.10+ (`python3 --version`; else `brew install python`) | runs the server | Tested |
| Go (`brew install go`) | no release is published, so the installer builds connectord (WhatsApp) itself | Tested |
| Node (`brew install node`) | builds the setup page; without it you get the old page, which can't link WhatsApp or pair a phone | Tested |
| Claude Code, logged in (`claude` runs) | only if you want Claude to read your chats (sends chat text to Anthropic). Otherwise pick "Decide later" | Not tested on the Mac |
| Tailscale on the Mac and the phone, same account, both on | the phone reaches the Mac anywhere | Not tested |

Install Tailscale **before** soloyolo: the server picks its address when it starts. If you add Tailscale
later, restart it: `launchctl kickstart -k gui/$(id -u)/com.soloyolo.serve`.

## 1. Install on the Mac, with phone mode on

After the live-test PR merges into main:

```sh
curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/main/install.sh | bash -s -- --phone
```

Before it merges, the same from the branch:

```sh
curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/claude/live-local-test/install.sh | SOLOYOLO_REF=claude/live-local-test bash -s -- --phone
```

It clones the code into `~/.soloyolo/app`, builds connectord with Go and the setup page with Node (a few
minutes), makes `~/.soloyolo/venv`, asks which reader to use, starts five background agents and opens
http://127.0.0.1:8765/welcome. **Tested** (dry run: files, agents and env written; launchd loading itself
not tested). macOS shows "Background item added" once; that's expected.

If macOS asks whether Python may accept incoming connections, allow it: that's the phone's way in.
**Not tested.**

## 2. Link WhatsApp

On the setup page: Link WhatsApp, type your number with country code (91...). The page shows an
8-character code. On the phone: WhatsApp, Settings, Linked devices, Link a device, **Link with phone number
instead**, type the code. History syncs for a few minutes. **Not tested**: it needs your number and your
phone, so nothing here asked WhatsApp for a code.

Check: `tail -f ~/.soloyolo/logs/serve.log` stays quiet of errors; the setup page says linked.

## 3. Read iMessage

iMessage is a one-time read from the terminal, not a background job yet.

1. System Settings, Privacy & Security, **Full Disk Access**: turn on Terminal (or the terminal you use).
   Quit and reopen it.
2. Run:

   ```sh
   cd ~/.soloyolo/app && ~/.soloyolo/venv/bin/python -m spike --db ~/.soloyolo/soloyolo.db ingest --days 60
   ```

   It prints `read N messages ..., M new`. Run it again later to pick up new messages; it skips ones it has.
   Without Full Disk Access it now says so instead of a traceback. **Tested** on a made-up chat.db; **not
   tested** on your real one. People show as phone numbers or emails until a WhatsApp contact with the same
   number merges them.

## 4. Find the promises

On the setup page (or Today), **Read with Claude** or **Read on Mac**. It reads the 15 busiest chats that
changed. After that a pass runs every 30 minutes on its own. **Tested** with the built-in reader on made-up
data; Claude reader **not tested** on the Mac.

## 5. Install the phone app (Android)

1. On GitHub, open the run of **Mobile (Android APK)** named in the PR (it's built from the bug-fix branch,
   PR #4), sign in, download the artifact. It arrives as a zip; unzip it to get the `.apk`.
2. Send the `.apk` to the phone (Drive, Quick Share, a cable) and open it. Allow installs from that app
   when Android asks.
3. If an older soloyolo is on the phone and Android refuses with "package conflicts", uninstall the old
   one first.

**Emulator** for the app itself (17 of 18 flows pass on PR #4); install on your phone **not tested**.

## 6. Pair the phone

1. On the Mac, setup page, **Phone** card, **Show code**. Or in a terminal:
   `cd ~/.soloyolo/app && ~/.soloyolo/venv/bin/python -m spike --db ~/.soloyolo/soloyolo.db phone`
2. Point the phone's camera at the QR. It opens soloyolo and connects. No camera link? In the app, Connect,
   type the address and the 8-character code shown under the QR.
3. The code works once, for 10 minutes.

**Tested**: code, pairing from another address, and every screen's data with the token (Today, People,
a person, a thread, All, Week, Insight, Status, Setup). **Emulator**: the QR's link opens the app's Connect
screen ("Pairing link" flow). Over Tailscale on your phone **not tested**.

On the same Wi-Fi without Tailscale it also works, but anyone on that Wi-Fi can reach the server (they
still need the token), and it stops when you leave home.

## 7. Optional: the notification listener

A second, small app that reads message notifications (Telegram, Instagram, Slack, LinkedIn, X, SMS and
WhatsApp) and sends them to the Mac. You don't need it for WhatsApp, which step 2 already syncs.

1. Download the artifact from the **Android listener APK** run in the PR and install it like step 5.
2. Android 13+ greys out notification access for sideloaded apps: Settings, Apps, soloyolo listener,
   ⋮ menu, **Allow restricted settings**.
3. Open the listener. Address: your Mac's Tailscale name, e.g. `http://yash-mac.tail1234.ts.net:8765`
   (Tailscale admin page or the Tailscale app shows it). An IP address won't work: this app only allows
   plain HTTP to `ts.net` names.
4. Get a fresh code (step 6.1), type it in the code box, **Pair**. It should say "Paired with your Mac: yes".
5. **Grant notification access**, then **Don't optimise battery**.

**Tested**: the Mac side (pairing with a code, the upload endpoint, one-time codes dropped, a repeat batch
adds nothing). The listener's new pairing code in Kotlin is built by CI only; on your phone **not tested**.
Uploads wait about a minute after a message, then retry until the Mac answers.

## 8. What to check

- [ ] Setup page says WhatsApp is linked and syncing.
- [ ] Today on the phone shows items within a few minutes of the first read.
- [ ] A person's page opens with their thread; marking Done, Not needed and Still on sticks after a refresh.
- [ ] Swipe to done on a person's page leaves a normal row with Undo in the toast (PR #4 fix).
- [ ] Long-press on a Today card opens the menu (PR #4 fix; still flaky on the emulator).
- [ ] Turn the phone's Wi-Fi off: over mobile data with Tailscale on, the app still loads.
- [ ] Send yourself a test message on Telegram (if you use the listener): it appears within a few minutes.
- [ ] Note anything wrong with a screenshot and the time it happened.

Logs: `~/.soloyolo/logs/{serve,connectord,watch}.log`. They hold names and item lines, so treat them like
the store.

## 9. Undo everything

```sh
~/.soloyolo/app/uninstall.sh --purge      # agents, code, venv and all data (keys, store, logs)
```

Then:

- WhatsApp on the phone: Linked devices, the soloyolo device, **Log out**. Deleting the Mac's keys
  doesn't unlink it.
- Full Disk Access: turn Terminal back off if you only turned it on for this.
- Phone: uninstall soloyolo and the listener. To cut a phone off without uninstalling:
  `python -m spike --db ~/.soloyolo/soloyolo.db phone --revoke all`.
- Tailscale stays unless you remove it.

To keep soloyolo but stop the phone reaching it: re-run the install line with `SOLOYOLO_PHONE=0` instead of
`--phone`.
