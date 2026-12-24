# soloyolo connector protocol, version 1 (SCP/1)

Written 15 December 2026. This is how a **connector** (the program logged in to a messaging network as you) hands
what it sees to a **hub** (the server that keeps your soloyolo store). It is the event stream `connectord` already
had on stdio (`BUILD-WITHOUT-BEEPER.md` section 1, `connectord/internal/adapter`), put on the network with
authentication, acknowledgement and a version number.

It is deliberately small. It is **not federation**: there is one hub per deployment, hubs never talk to each other,
and nothing here addresses rooms, servers or other people's accounts. Matrix exists to let independent servers
share rooms; a personal CRM has one owner per store and needs none of that.

```
 Mac (iMessage, optional WhatsApp)            cloud VM
 ┌──────────────────────────────┐            ┌────────────────────────────────────────────┐
 │ connectord --server URL sync │──HTTPS────►│ Caddy ─► connectord hub ─► users/<id>/     │
 └──────────────────────────────┘  SCP/1     │                              soloyolo.db   │
                                              │ connectord --server http://hub sync ──┘    │
                                              │   (WhatsApp, Telegram, per person,         │
                                              │    only if the operator allows it)         │
                                              └────────────────────────────────────────────┘
```

Every connector speaks SCP/1, including the ones on the server, so the hub is the only writer of a person's store
from the networks. Implementations: the client is `connectord --server` (`internal/relay/client.go`), the hub is
`connectord hub` (`internal/protocol/hub.go`).

## 1. Transport

- HTTPS, except to a hub on the same machine (`http://127.0.0.1`). A connector refuses a plain `http://` URL to
  any other host.
- Every request is `POST`, body `application/json`, UTF-8, at most **8 MiB**.
- Every request carries `Authorization: Bearer <connector token>` and `Soloyolo-Protocol: 1`.
- Base path `/v1/connector/`. The version is in the path **and** the header, so a proxy can route by path and the
  hub can refuse a client it doesn't understand before reading the body.

## 2. Identity and tokens

A **person** is one soloyolo user (one tester), one folder on the hub: `users/<person>/`. Person ids match
`^[a-z0-9][a-z0-9-]{0,31}$`.

A **connector token** is a random 32-byte secret, shown once when it is made and stored only as its SHA-256 hash, in
`users/<person>/connector-tokens.json`:

```json
{"tokens": [{"id": "a1b2c3d4", "name": "Yash's Mac", "hash": "<sha256 hex>",
             "networks": ["imessage"], "created": 1765800000}]}
```

- The token alone picks the person. A connector never says whose store it writes to, so it cannot write anyone
  else's.
- `networks`, when not empty, is the only networks this token may send. A Mac relay's token is made with
  `--networks imessage`, so a leaked Mac token can't inject WhatsApp messages.
- Tokens are separate from the app's device tokens: a connector token can write events and nothing else; it can't
  read a single item back.
- Revoking is deleting the entry. The hub rereads the files within seconds.

Make one with `python -m spike cloud connector-token <person> --name "My Mac" --networks imessage`.

## 3. Messages

### 3.1 `POST /v1/connector/hello`

Sent when a connector starts, and again whenever its accounts change (a new link). Tells the hub which accounts
this connector runs, so the app can show them.

```json
{"protocol": 1,
 "connector": {"name": "connectord", "version": "0.4.0", "platform": "darwin/arm64"},
 "accounts": [{"id": "imessage-1", "network": "imessage", "remote_user": "+14155550101"}]}
```

Reply `200`:

```json
{"protocol": 1, "person": "yash", "max_batch": 500, "max_bytes": 8388608}
```

The connector must not send batches larger than `max_batch` events or `max_bytes` bytes. `person` is echoed so a
human reading logs can tell which folder a token points at; the connector does nothing else with it.

### 3.2 `POST /v1/connector/events`

The stream itself, in batches.

```json
{"protocol": 1, "seq": 42,
 "events": [
   {"account": "imessage-1",
    "event": {"kind": "message", "network": "imessage", "remote_id": "p:0/9F2C…", "chat_id": "+14155550123",
              "sender": "+14155550123", "from_me": false, "time": "2026-12-15T09:30:00Z",
              "text": "Can you send me the deck by Friday?", "name": "Rohan"}}]}
```

`event` is exactly `adapter.Event` (`connectord/internal/adapter/adapter.go`):

| Field | Type | Meaning |
|---|---|---|
| `kind` | string | one of `message`, `edit`, `reaction`, `read`, `logged_out`, `call`, `contact` |
| `network` | string | `imessage`, `whatsapp`, `telegram`, `slack`, ... |
| `remote_id` | string | the network's id for the message; with `network`, the dedupe key |
| `chat_id` | string | the 1:1 chat's other party (an address on that network) |
| `sender` | string | who sent it, `""` when `from_me` |
| `from_me` | bool | you sent it |
| `time` | RFC 3339 | when it was sent |
| `text` | string | the text; a call is `"[call]"` |
| `name` | string | a display name, when the network gives one |
| `history` | bool | part of a backfill, not live |
| `group`, `group_name` | string | set only for group messages: kept as evidence, never as a source of items |
| `saved`, `email` | bool, string | contact events: the name is from your address book; the person's email |

Reply `200`:

```json
{"acked": 42, "stored": 1, "duplicates": 0, "ignored": 0}
```

- **At least once.** A connector keeps each event in a local outbox until a batch containing it is acked, and
  sends it again after any failure. The hub dedupes on `(network, remote_id)`, so a repeat is counted under
  `duplicates`, never stored twice.
- `seq` increases by batch. The hub echoes it as `acked`; the connector deletes everything up to that batch.
  Order across batches is not required, and the hub keeps no per-connector sequence state.
- `ignored` counts events the hub dropped on purpose: a kind it doesn't store yet (`edit`, `reaction`, `read`), or a
  network the token may not send. They are acked, not retried.
- An event that can't be parsed fails the whole batch with `422`; the connector should log it and drop that one
  event, since retrying won't fix it.

### 3.3 `POST /v1/connector/status`

How an account is doing. Latest wins; not queued, not retried beyond the next status.

```json
{"protocol": 1, "account": "whatsapp-1", "state": "logged_out", "error": "", "history": 0,
 "time": "2026-12-15T09:31:00Z"}
```

`state` is one of `connected`, `syncing`, `logged_out`, `error`. The hub writes it to
`users/<person>/connector-status.json`, which the app's status screen reads. `logged_out` means the person has to
link that account again.

## 4. Errors

| Status | Meaning | Connector does |
|---|---|---|
| `400` | malformed JSON, or `protocol` missing | log, drop the batch's bad event, continue |
| `401` | no token, or not a token the hub knows | stop sending; back off to 10 minutes; log once |
| `403` | the token may not do this | as 401 |
| `413` | batch too large | halve the batch and retry |
| `422` | an event failed validation | drop that event, resend the rest |
| `426` | the hub doesn't speak this protocol version; the body is `{"supported": [1]}` | stop; log what to upgrade |
| `429` | slow down; `Retry-After` seconds | wait that long |
| `5xx`, network error | the hub is down | retry with backoff: 2 s doubling to 60 s |

Error bodies are `{"error": "<plain words>"}`.

## 5. Versioning

- `protocol` is an integer. A change that an older reader could misread (a field changing meaning, a required field
  added) is a new version: `/v2/connector/`, `Soloyolo-Protocol: 2`. A hub may serve several versions at once.
- Additive changes stay in version 1: new optional fields, new event kinds, new reply fields. **Readers ignore
  fields they don't know**, and a hub ignores (acks under `ignored`) kinds it doesn't store.
- The hub answers `426` with the versions it supports. There is no negotiation round: the connector knows one
  version and either it is supported or it isn't.

## 6. Privacy rules for implementations

- The hub logs counts only: events in, stored, duplicates, ignored, per person. Never text, names or addresses.
- A connector in `--server` mode keeps no message text after the hub acks it: its local state is accounts, the ids
  it has seen (to dedupe), and the outbox.
- Connector tokens and device tokens are stored as hashes only.

## 7. Reserved for later versions

- **Commands down** (send a message, relink, backfill one chat): the hub would hold a queue per connector that
  the connector long-polls with `POST /v1/connector/commands`. Not in v1, because nothing in the app sends yet.
- **Edits, reactions and read receipts** are already valid kinds; the store doesn't keep them, so the hub acks
  them as `ignored`.
- **Media**: captions only, as on the Mac.
