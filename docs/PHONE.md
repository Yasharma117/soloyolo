# soloyolo on your phone

The phone app talks to the soloyolo server you run yourself (`python -m spike serve`, on your Mac or a small
Linux box). Out of the box that server only listens on the computer itself. To use the app on your phone, start
it with `--phone` and pair the phone once.

## 1. Pick a private route: Tailscale (recommended)

[Tailscale](https://tailscale.com) gives your computer and your phone private addresses that reach each other
from anywhere, at home or not, without opening anything to the internet. It's free for personal use.

1. Install Tailscale on the computer that runs soloyolo and log in.
2. Install the Tailscale app on your phone and log in with the same account. Leave it switched on.
3. Start soloyolo:

   ```sh
   python -m spike serve --phone
   ```

   It finds the computer's Tailscale address (100.x.y.z) and says so:
   `Your phone reaches this computer over Tailscale at http://100.101.102.103:8765.`

If you installed with the one-line installer, the server already runs in the background: turn phone mode on
there instead of starting another one. Re-run the install line with `--phone` (`... | bash -s -- --phone`), or
add `SOLOYOLO_PHONE=1` to `~/.soloyolo/env` and restart it:
`launchctl kickstart -k gui/$(id -u)/com.soloyolo.serve`. `SOLOYOLO_PHONE_URL` and `SOLOYOLO_PHONE_BIND` in the same
file stand for `--url` and `--bind`. `SOLOYOLO_PHONE=0` turns it off.

## Or: your home Wi-Fi

Without Tailscale, `--phone` uses the computer's address on your local network. It works while the phone is on
the same Wi-Fi, and nowhere else. Everyone on that Wi-Fi can reach the server, so the device token (below) is
what keeps your messages yours. On a Mac, allow incoming connections when macOS asks.

If soloyolo picks the wrong address, give the one your phone should use:

```sh
python -m spike serve --phone --url http://192.168.1.20:8765
```

`--bind` sets the address it listens on (default `0.0.0.0`, every interface).

## 2. Pair the phone

You need a QR code from the server and the phone's own camera.

- `serve --phone` prints a QR code in the terminal when it starts.
- In a browser on the computer, open http://127.0.0.1:8765, then Sources, Set up. The **Phone** card has
  **Show code**.
- `python -m spike phone` prints a fresh one while the server runs.

Point the phone's camera at the code and tap the link. It opens soloyolo, which connects at once. No camera?
In the app, open Connect (it opens by itself the first time; later, Sources, Your soloyolo) and type the address
and code shown under the QR code.

**A hosted soloyolo instead of your computer** (docs/DEPLOY.md): in Connect, type its `https://` address and the
8-character invite code its owner gave you. The app shows the server's consent text; tap **Agree and connect**.
A build made with `EXPO_PUBLIC_SOLOYOLO_CLOUD_URL` fills in the address for you.

## How pairing works

- The QR code is a link: `soloyolo://pair?url=<server address>&code=<one-time code>`.
- The code is 8 characters, works once, expires after 10 minutes, and stops working after 5 wrong tries. Showing
  a new code cancels the old one.
- The app sends the code to `/api/phone/pair` and gets back a device token: 32 random bytes. The app keeps it in
  the phone's Keychain (iOS) or Keystore (Android) and sends it as `Authorization: Bearer <token>` on every
  request.
- The server keeps only a SHA-256 hash of each token, with the phone's name and when it was last seen, in
  `phone-devices.json` next to your store (readable only by you).
- In the browser on the computer itself (`127.0.0.1`), nothing changes: no token, same checks as before. Any
  request that isn't from the computer itself, including one relayed by a proxy, needs a token for every
  `/api` path, and gets nothing else. A phone can't make pairing codes or pair other phones.

## Revoke a phone

- In the browser on the computer: Set up, Phone, tap the phone, **Disconnect**.
- Or in the terminal:

  ```sh
  python -m spike phone --list
  python -m spike phone --revoke <id>     # or --revoke all
  ```

The phone stops getting answers at once, and the app asks to connect again. On the phone itself, Sources, Your
soloyolo, **Disconnect phone** forgets the server there.

## Plain HTTP, and HTTPS through Tailscale

The connection is plain HTTP. Over Tailscale that's fine: Tailscale encrypts everything between your devices.
On Wi-Fi, others on the network could read the traffic, which is another reason to use Tailscale.

For HTTPS with a name instead of an IP address, put [`tailscale serve`](https://tailscale.com/kb/1312/serve) in
front and tell soloyolo the name:

```sh
tailscale serve --bg 8765
python -m spike serve --phone --bind 127.0.0.1 --url https://<computer>.<tailnet>.ts.net
```

Requests that come through the proxy still need a device token, even though they reach soloyolo over loopback.
