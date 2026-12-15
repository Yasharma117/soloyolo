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
own computer (on a Mac this also covers iMessage), with a connector token you give them. The server holds
no WhatsApp or Telegram keys unless you set `SOLOYOLO_CLOUD_HOLDS_KEYS=1` (an open decision, below).

## Your steps, in order

1. **VM.** Any Ubuntu 24.04 or Debian 12 machine with 2 GB of memory and a public address (CLOUD.md
   compares Oracle's free tier with a $12 a month box). If the provider offers disk encryption, turn it on;
   this setup doesn't encrypt the volume itself.
2. **Domain.** Point an A record (and AAAA if the VM has IPv6) for a name like `soloyolo.example.com` at the
   VM. Caddy needs ports 80 and 443 open to get its certificate.
3. **Prepare the VM.** Make an SSH key pair just for deploys on your own computer
   (`ssh-keygen -t ed25519 -f soloyolo-deploy -N ""`), copy `deploy/provision.sh` to the VM and run
   `sudo bash provision.sh deploy "$(cat soloyolo-deploy.pub)"`. It installs Docker, makes the `deploy`
   user and turns on the firewall for SSH, HTTP and HTTPS. Then on your computer run
   `ssh-keyscan <vm address>` for the known-hosts line.
4. **Model account.** Make a DeepInfra account (or any OpenAI-compatible host), **set a monthly spending
   cap** in its billing settings, and make an API key.
5. **GitHub settings** (repository, Settings, Secrets and variables, Actions):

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
   | Variable | `SOLOYOLO_RETAIN_DAYS` | `60` (default), see decisions |

   Until the four `DEPLOY_` secrets and `DOMAIN` exist, the deploy workflow skips with a notice. Without
   `SOLOYOLO_LLM_KEY` the server still runs, and the reader uses the built-in rules, which send nothing out.
6. **Score the models.** Actions, "Score hosted models", Run workflow. It sends only the 30 made-up eval
   chats and costs a few cents. The table in the run's summary shows precision, recall, tokens and dollars
   per 1,000 chats for 26B, 31B and two pairings. Set `SOLOYOLO_LLM_MODEL` (or `SOLOYOLO_COUNCIL`) from it.
   The default ids in `spike/eval/hosted.py` are guesses: check the host's model list and set the
   `SOLOYOLO_GEMMA_*` variables if they differ.
7. **Deploy.** Every green CI run on `main` deploys. To deploy now: Actions, "Deploy", Run workflow. It
   checks `https://<domain>/healthz` at the end.
8. **Consent text.** Pairing stays closed (the app gets a 503) until a consent file exists. Rewrite
   `deploy/consent.draft.md` in your words as `consent.md`, then copy it in from your computer:
   `ssh deploy@<vm> 'cd ~/soloyolo && docker compose exec -T api sh -c "cat > /srv/soloyolo/consent.md"' < consent.md`.
   Changing the file changes its version, and phones pairing after that are asked to agree again.
9. **Add people.** On the VM, in `~/soloyolo`:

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
10. **Watch it.** `docker compose exec api python -m spike cloud users` lists people with message counts,
    phones, connectors and the last 30 days of model use; `... cloud usage --days 7` gives counts and cost.
    Counts only: no message text is logged.

## Leaving and deleting

`docker compose exec api python -m spike cloud delete-user asha` removes their folder: store, phone and
connector tokens, any keys and their usage log. Also ask them to log the linked device out in WhatsApp if
the server held their keys. Backups don't exist yet (below), so there is nothing else to roll off.

## Open decisions (yours)

The code defaults to the more private choice for each, and each is one setting:

- **Holding WhatsApp or Telegram keys on the server** (`SOLOYOLO_CLOUD_HOLDS_KEYS`, default `0`). With `0`,
  testers need their own computer running connectord, which is the "no Mac" goal only half met. With `1`,
  you hold everyone's linked device and can read their chats.
- **How long message text is kept** (`SOLOYOLO_RETAIN_DAYS`, default 60). Older text is blanked each day,
  except lines a reminder points to.
- **The consent wording**, and whether a lawyer reviews it.
- **Which model**, once the scoring run is in.

## Not built yet

- Backups of the `data` volume (CLOUD.md suggests nightly, encrypted, 30 days).
- Monitoring beyond the health check at deploy time.
- Disk encryption inside the VM (use the provider's).
