# Running soloyolo in the cloud

This is the owner's checklist for the cloud service: one VM, one domain, a hosted model, and phones that pair
with an invite code instead of a Mac on the same Wi-Fi. The design is in [CLOUD.md](CLOUD.md) and the
connector protocol in [PROTOCOL.md](PROTOCOL.md). Nothing here runs until you do the steps marked **You**.

## What runs

Four containers from one image (`deploy/Dockerfile`), started by `deploy/docker-compose.yml`:

| Container | What it does |
|---|---|
| `caddy` | HTTPS for your domain (certificates from Let's Encrypt), sends `/v1/connector/*` to the hub and the rest to the API |
| `hub` | `connectord hub`: takes chat events from connectors over SCP/1 and writes them into each person's store |
| `api` | `python -m spike cloud serve`: the app's API, invites, consent, sign-in per phone |
| `reader` | `python -m spike cloud watch`: reads each person's changed chats once they go quiet, sends only what's new to the model, logs counts and cost |

Each person has a folder under the `data` volume (`/srv/soloyolo/users/<person>/`) with their own store,
phone tokens, connector tokens and usage counts. People never see each other's data.

Where chats come from, by default: each person runs `connectord --server https://<your domain>` on their
own computer (on a Mac this also covers iMessage), with a connector token you give them. With
`SOLOYOLO_CLOUD_HOLDS_KEYS=1` the server links WhatsApp and Telegram itself, so testers need no computer at
all. It then holds their keys, and does so only behind the four safeguards in
[Holding WhatsApp keys safely](#holding-whatsapp-keys-safely): it refuses to link without them.

## Your steps, in order

1. **VM.** Ubuntu 24.04 or Debian 12 with 2 GB of memory or more and a public address. If the server will
   hold WhatsApp keys, it must be a **confidential VM** (AMD SEV-SNP or Intel TDX): see
   [Where to run it](#where-to-run-it). If it won't, any VM does (CLOUD.md compares Oracle's free tier with a
   $12 a month box). Turn on the provider's disk encryption either way.
2. **Domain.** Point an A record (and AAAA if the VM has IPv6) for a name like `soloyolo.example.com` at the
   VM. Caddy needs ports 80 and 443 open to get its certificate.
3. **Prepare the VM.** Make an SSH key pair just for deploys on your own computer
   (`ssh-keygen -t ed25519 -f soloyolo-deploy -N ""`), copy `deploy/provision.sh` to the VM and run
   `sudo bash provision.sh deploy "$(cat soloyolo-deploy.pub)"`. It installs Docker, makes the `deploy`
   user and turns on the firewall for SSH, HTTP and HTTPS. Then on your computer run
   `ssh-keyscan <vm address>` for the known-hosts line.
4. **Model account.** Make a DeepInfra account (or any OpenAI-compatible host), **set a monthly spending
   cap** in its billing settings, and make an API key.
5. **Key service** (only if the server holds keys). Pick one, from
   [the options below](#the-key-service), and set it up. Sign-up and cost are yours; nothing here creates it.
6. **GitHub settings** (repository, Settings, Secrets and variables, Actions):

   | Kind | Name | Value |
   |---|---|---|
   | Secret | `DEPLOY_HOST` | the VM's address |
   | Secret | `DEPLOY_USER` | `deploy` |
   | Secret | `DEPLOY_SSH_KEY` | the whole private key file `soloyolo-deploy` |
   | Secret | `DEPLOY_KNOWN_HOSTS` | the `ssh-keyscan` output |
   | Secret | `SOLOYOLO_LLM_KEY` | the model host's API key |
   | Variable | `DOMAIN` | `soloyolo.example.com` |
   | Variable | `SOLOYOLO_LLM_URL` | optional; default `https://api.deepinfra.com/v1/openai` |
   | Variable | `SOLOYOLO_LLM_MODEL` | the model id, once scoring picks one |
   | Variable | `SOLOYOLO_COUNCIL` | optional, for two models: `reader=<id>,checker=<id>@none` |
   | Variable | `SOLOYOLO_GEMMA_26B`, `SOLOYOLO_GEMMA_31B` | optional; the host's exact ids, for scoring |
   | Variable | `SOLOYOLO_CLOUD_HOLDS_KEYS` | `0` (default) or `1`, see decisions |
   | Variable | `SOLOYOLO_KEY_SERVICE` | needed with `1`: `gcpkms:projects/…/cryptoKeys/…`, `https://keys.example.com` or `vault+https://…` |
   | Secret | `SOLOYOLO_KEY_SERVICE_TOKEN` | only for `https://` (connectord keyservice) |
   | Secret | `VAULT_TOKEN` | only for `vault+https://` |
   | Variable | `SOLOYOLO_KEEP_CONTEXT` | `0` (default), see decisions |
   | Variable | `SOLOYOLO_RETAIN_DAYS` | `60` (default), the backstop |
   | Variable | `SOLOYOLO_REQUIRE_CONFIDENTIAL` | leave unset; `0` only for a test box with made-up accounts |

   Until the four `DEPLOY_` secrets and `DOMAIN` exist, the deploy workflow skips with a notice. Without
   `SOLOYOLO_LLM_KEY` the server still runs, and the reader uses the built-in rules, which send nothing out.
7. **Score the models.** Actions, "Score hosted models", Run workflow. It sends only the 30 made-up eval
   chats and costs a few cents. The table in the run's summary shows precision, recall, tokens and dollars
   per 1,000 chats for 26B, 31B and two pairings. Set `SOLOYOLO_LLM_MODEL` (or `SOLOYOLO_COUNCIL`) from it.
   The default ids in `spike/eval/hosted.py` are guesses: check the host's model list and set the
   `SOLOYOLO_GEMMA_*` variables if they differ.
8. **Deploy.** Every green CI run on `main` deploys. To deploy now: Actions, "Deploy", Run workflow. It
   checks `https://<domain>/healthz` at the end.
9. **Consent text.** Pairing stays closed (the app gets a 503) until a consent file exists. Rewrite
   `deploy/consent.draft.md` in your words as `consent.md`, then copy it in from your computer:
   `ssh deploy@<vm> 'cd ~/soloyolo && docker compose exec -T api sh -c "cat > /srv/soloyolo/consent.md"' < consent.md`.
   Changing the file changes its version, and phones pairing after that are asked to agree again.
10. **Add people.** On the VM, in `~/soloyolo`:

   ```
   docker compose exec api python -m spike cloud add-user asha
   docker compose exec api python -m spike cloud invite asha
   docker compose exec api python -m spike cloud connector-token asha --name "Asha's Mac"
   ```

   The invite is an 8-character code, good for 7 days and one phone. The connector token goes on their
   computer, in `SOLOYOLO_CONNECTOR_TOKEN` or the file `connector-token` in connectord's data folder. It is
   shown once; the server keeps only its hash. Then, on that computer:

   ```
   connectord --server https://<domain> link --phone 919800000000   # WhatsApp: prints a code to type in WhatsApp
   connectord --server https://<domain> link --network imessage     # a Mac with Full Disk Access
   connectord --server https://<domain> sync                        # afterwards: keeps sending new messages
   ```
11. **Watch it.** `docker compose exec api python -m spike cloud users` lists people with message counts,
    phones, connectors and the last 30 days of model use; `... cloud usage --days 7` gives counts and cost.
    Counts only: no message text is logged.

## Holding WhatsApp keys safely

A linked WhatsApp device can read every chat, so whoever holds its keys can too. When the server links
accounts itself, four layers stand between those keys and anyone else:

1. **A confidential VM.** On AMD SEV-SNP or Intel TDX the VM's memory is encrypted by the CPU with a key the
   host never sees, so the provider's staff, a compromised host or a memory dump get ciphertext. The server
   checks this at start and before every link (`/dev/sev-guest`, `/dev/tdx_guest`, CPU flags; the deploy
   workflow asks the VM itself, since containers can't see those devices) and refuses to link otherwise.
2. **Sealed keys.** WhatsApp's device store never touches the disk in plain form: connectord keeps it in
   memory and writes only an AES-256-GCM copy (`<account>.keys.sealed`, saved every 15 seconds when it
   changed). Each file has its own data key, and that key is stored only *wrapped* by the key service, bound
   to the person (`<domain>/<person>/whatsapp/<account>`). connectord unwraps it once at start and keeps it
   in memory. Telegram's session is sealed the same way. A copied disk or backup is useless without the key
   service. Code: `connectord/internal/seal`.
3. **Keep less.** The reader blanks the text of every message it has read, keeping only the lines an item
   came from (`SOLOYOLO_KEEP_CONTEXT=0`). Unread text waits for the reader, and anything older than the
   reader's 60-day window goes regardless (`SOLOYOLO_RETAIN_DAYS`). Stolen data is then mostly a list of
   items, not chat history.
4. **A kill switch.** Settings in the app has **Disconnect WhatsApp**: the server logs the device out (it
   disappears from the phone's Linked devices), wipes the sealed keys and the account, and keeps syncing
   anything else. If WhatsApp can't be reached, the keys are wiped anyway and the app says to remove
   soloyolo under WhatsApp, Settings, Linked devices. That screen works without the server too, and testers
   should know it: you say so in the consent text.

What these don't cover, plainly:

- **The token next to the data.** With `https://` or `vault+https://` the key service's token sits in the
  VM's `.env`. Someone with the disk *and* that file can ask the key service to unwrap. Limit it with the
  key service's address allowlist (`--allow <VM address>`), its unwrap rate limit and its log, which shows
  every unwrap. With `gcpkms:` there is no token on disk at all: the VM asks Google's metadata server for a
  short-lived token as its own service account, so a copied disk can't call KMS. That is why Google Cloud
  KMS is the recommended option.
- **You.** The owner can still log in to the VM while it runs and read memory from inside it. Confidential
  computing protects against the host, not against root in the guest. Testers are trusting you; the consent
  text should say so.
- **No attestation yet.** The key service unwraps for anyone with the token (or the VM identity). The
  stronger version releases keys only to a VM whose SEV-SNP or TDX report proves what it runs. Not built.

### The key service

| Option | `SOLOYOLO_KEY_SERVICE` | Credential on the VM | Notes |
|---|---|---|---|
| Google Cloud KMS | `gcpkms:projects/P/locations/L/keyRings/R/cryptoKeys/K` | none (the VM's service account) | Recommended on Google Cloud. Give the VM's service account `roles/cloudkms.cryptoKeyEncrypterDecrypter` on that one key and nothing else. |
| `connectord keyservice` | `https://keys.example.com` | `SOLOYOLO_KEY_SERVICE_TOKEN` | On a **different** machine (even a small non-confidential one). `connectord keyservice --key /var/lib/soloyolo-keys/master.key --new-key`, then run it with `--allow <VM address> --tls-cert … --tls-key …`. Back the master key up offline: lose it and every sealed key is gone (testers relink). |
| Vault or OpenBao transit | `vault+https://vault.example.com/transit/soloyolo` | `VAULT_TOKEN` | If you already run one. Use a token limited to encrypt and decrypt on that key. |
| A local file | `file:/path/master.key` | the key itself | Development only: the key sits beside the data it protects. |

### Where to run it

Prices here come only from the pages linked, read on December 15, 2026 (some from copies dated October and
November); anything else is marked unverified. Base VM
prices weren't read, so the totals are unverified.

| Host | Confidential option | Near India? | Extra for confidential | Read from |
|---|---|---|---|---|
| Google Cloud | AMD SEV-SNP on N2D | asia-southeast1 (Singapore); not asia-south1 | $0.0027502 per vCPU hour and $0.0003686 per GiB hour on top of the VM price: about $0.0084 an hour, roughly $6 a month, for 2 vCPU and 8 GiB | [supported configurations](https://docs.cloud.google.com/confidential-computing/confidential-vm/docs/supported-configurations), [pricing](https://cloud.google.com/confidential-computing/confidential-vm/pricing) |
| Google Cloud | Intel TDX on C3 or C4 | C3 in asia-south1-b (Mumbai) | $0.0033982 per vCPU hour and $0.0004555 per GiB hour on top; C3's smallest size is unverified | same pages |
| AWS | AMD SEV-SNP on m6a, c6a, r6a (`.large` and up) | shared tenancy only in US East (Ohio) and Europe (Ireland) | 10% of the instance's on-demand rate (none on Dedicated Hosts) | [AWS SEV-SNP guide](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/sev-snp.html) |
| Azure | AMD SEV-SNP, DCasv5 (smallest DC2as_v5: 2 vCPU, 8 GiB) | regions unverified | unverified (the page links only the calculator) | [DCasv5 series](https://learn.microsoft.com/azure/virtual-machines/dcasv5-dcadsv5-series) |
| IONOS | AMD SEV-SNP | Frankfurt only | unverified | [IONOS confidential VM](https://docs.ionos.com/cloud/compute-services/confidential-computing-vm) |

The pick, if the server holds keys: **Google Cloud, `n2d-standard-2` with SEV-SNP in asia-southeast1, and
Cloud KMS in the same project.** It is the one place with a confidential VM near India, a small size, and a
key service that leaves no credential on the disk. If chats must stay in India, C3 with TDX in asia-south1-b
is the option, at a larger size. Either way: no live migration, so expect a reboot during host maintenance,
and connectord unseals again at start.

## Leaving and deleting

A tester can disconnect WhatsApp from the app at any time (above). `docker compose exec api python -m spike
cloud delete-user asha` removes their whole folder: store, phone and connector tokens, sealed keys and their
usage log. Run their Disconnect first if the server holds their keys, or ask them to remove soloyolo under
WhatsApp's Linked devices. Backups don't exist yet (below), so there is nothing else to roll off.

## Open decisions (yours)

The code defaults to the more private choice for each, and each is one setting:

- **Holding WhatsApp keys** is decided: yes, behind the four safeguards. It stays off (`0`) until you set
  `1` on a confidential VM with a key service.
- **Which key service** (Google Cloud KMS recommended) and **which host and region** (Singapore with SEV-SNP,
  or Mumbai with TDX if chats must stay in India).
- **How much read text to keep** (`SOLOYOLO_KEEP_CONTEXT`, default 0). With 0 the reader sees only new
  messages plus the lines open items came from, so a reply like "done, sent it" to something said days ago
  may be missed. 10 keeps the last ten read lines per chat for context, at the cost of keeping them.
- **The consent wording**, and whether a lawyer reviews it.
- **Which model**, once the scoring run is in.

## Not built yet

- Backups of the `data` volume (CLOUD.md suggests nightly, encrypted, 30 days).
- Monitoring beyond the health check at deploy time.
- Disk encryption inside the VM (use the provider's; the keys that matter are sealed anyway).
- Key release on attestation (see above).
