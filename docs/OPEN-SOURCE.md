# Open source plan

soloyolo goes open core. The engine is free for anyone to run on their own machine. A hosted version, with
nothing to install, is the paid product for people who won't run a server. Plausible, n8n and Home Assistant
work this way.

## Why

- **Privacy is the product.** An app that reads private chats is easier to trust when anyone can read the code
  and run it so that no message ever leaves their own machine.
- **It costs nothing per user.** Self-hosters pay for their own reading: free on their own Mac, their Claude
  subscription, or about $0.30 to $0.60 a month with their own API key (`docs/CLOUD.md`).
- **The ban risk is spread out.** Each person links their own WhatsApp from their own machine. There is no
  single company server holding everyone's sessions for WhatsApp to shut down.
- **Contributors can add networks.** A bridge for a new network is a self-contained piece of work
  (`connectord/internal/<network>`, or a file in `extension/`).

What it costs: the self-hosted audience is technical people, and support is harder because every setup is
different. The hosted version is still the path for everyone else.

## What is open, and what is not

| Part | Open | Notes |
|---|---|---|
| `connectord/` (WhatsApp, Telegram, iMessage) | Yes | |
| `spike/` (server, readers, council, eval harness) | Yes | |
| `extension/` (LinkedIn, Instagram, X) | Yes | Instagram and X stay off by default |
| `mobile/` and `packages/design-system/` | Yes | Prebuilt APK and iOS build published from this repo |
| Eval cases (`spike/eval/`) | Yes, if synthetic | Anything written from real chats stays private |
| Hosted service (accounts, billing, multi-user servers) | No | Separate private repo, built on the open engine |
| The soloyolo name and icon | No | Forks pick their own name |

## Licence

**AGPL-3.0** for the engine. Anyone can run it, change it and self-host it. A company that offers it as a
hosted service must publish its changes, which stops a closed competing service built on our work. MIT would
allow that.

- `packages/design-system/` and `extension/` could be MIT so others can reuse them freely. That's optional.
- Dependencies fit: whatsmeow is MPL-2.0 and gotd is MIT, both compatible with AGPL. The audit below checks
  the rest.
- Outside contributions come under a short contributor licence agreement (or a DCO sign-off plus a
  licence grant), so the hosted version can keep using contributed code. Decide this before the first
  outside pull request, because it can't be added afterwards.

## Setting it up as a user

The target: one pasted line, then everything else in the browser and on the phone.

1. **Install.** On a Mac or a Linux machine (a spare laptop, a Raspberry Pi, a free Oracle VM):

   ```bash
   curl -fsSL https://raw.githubusercontent.com/Yasharma117/soloyolo/main/install.sh | bash
   ```

   This downloads a prebuilt connectord and app (no Go or Node needed), makes a Python environment, asks
   one question (which reader to use), starts the background services and opens the setup page. Python 3.10
   or newer is the only thing the person needs to already have. Running the line again updates soloyolo.
2. **Link chats in the browser.** The setup page (`/welcome`) already links WhatsApp with a pairing code,
   links Telegram, pairs the browser extension and runs the first reading pass.
3. **Pair the phone.** Install the APK (Android) or the TestFlight/App Store build (iOS), then scan a QR code
   on the setup page with the phone's camera. The app opens already connected. The phone reaches the
   server over Tailscale, or over home Wi-Fi when both are on it (`docs/PHONE.md`).

The reader choices at install:

| Choice | Cost | Needs |
|---|---|---|
| Claude Code subscription | Included in the subscription | `claude` installed and logged in |
| Local models (Ollama) | Free | 16 GB of memory; reads only while the machine is awake |
| API key (OpenRouter, DeepInfra, any OpenAI-compatible service) | About $0.30 to $0.60 a month | A key |
| Decide later | Free | Uses the simple built-in reader until a model is set |

## The phone app

- **Android:** a signed APK attached to every GitHub release (`.github/workflows/mobile.yml`), with its
  SHA-256 checksum. People allow installs from unknown sources once. Later: F-Droid, then Play Store.
- **iOS:** built with EAS and published by the owner's Apple Developer account. TestFlight's public link
  first (up to 10,000 testers, builds expire after 90 days), then the App Store. App Review needs to try
  an app that normally needs a self-hosted server, so the app keeps its demo mode and the review notes
  explain it. Steps: `docs/MOBILE-RELEASE.md`.
- One app works for both self-hosted and hosted users: it asks for a server address, or is handed one by
  the QR code.

## Before the repo goes public

A gate, not a suggestion. Nothing is made public until all of these are done:

1. **History audit.** No keys, session files, real phone numbers, real names or real message text in any
   commit. If the history has any, publish a fresh repo from a cleaned snapshot instead of rewriting this
   one.
2. **Licence files.** `LICENSE` at the root, a licence header policy, and `NOTICE` crediting whatsmeow,
   gotd and others.
3. **No personal defaults.** Nothing in code or docs points at the owner's numbers, paths or accounts.
4. **A README for strangers:** what it does, the one-line install, the privacy model, the ban risk of
   unofficial WhatsApp clients, and what each network can and can't read.
5. **`SECURITY.md`** with a private way to report vulnerabilities. This app holds message history, so this
   matters more than usual.
6. **`CONTRIBUTING.md`:** how to run tests, the eval set, the commit style, and the contributor agreement.

## Phases

1. **Done or in progress:** the plan (this file), the one-line installer, phone pairing, APK builds in CI,
   iOS build config, the history audit.
2. **Before launch:** the debounce and delta reading changes (`docs/CLOUD.md`), which also make local
   reading about 10 times lighter; the gate above; a first tagged release (`v0.1.0`) with binaries and the APK.
3. **Launch:** make the repo public, a short demo video, and posts where self-hosters gather (r/selfhosted,
   Hacker News Show HN, the Home Assistant and Tailscale communities).
4. **After launch:** the hosted version as the paid tier with the 30-day trial (`docs/CLOUD.md`), with
   the same app on both. Community bridges get reviewed against a short checklist: read-only, no logins
   stored in plain text, fixtures only, never run against a real account in CI.

## Risks

| Risk | What we do |
|---|---|
| WhatsApp bans unofficial clients | Say so plainly in the README. Link only as a companion device. Never send messages automatically. |
| Someone ships a closed hosted copy | AGPL |
| A fork leaks people's data | Out of our control. Our own builds are signed and checksummed so people can tell them apart. |
| Support load | Issue templates that ask for the installer log, plus `soloyolo doctor`-style checks in the setup page |
| Real chat data slips into a commit | Fixtures are synthetic by rule, and a CI check rejects `*.db`, session files and things that look like keys |
