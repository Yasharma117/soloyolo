# End-to-end flows (Maestro)

Twenty-eight flows that walk every screen, tab, swipe, sheet and state of the phone app, and screenshot each.
They run on the built-in demo (no soloyolo server needed), so the same names and promises show every time.

| Flow | What it covers |
|---|---|
| 01_connect | First launch: the Connect screen, form validation, an unreachable server, Try the demo, relaunch |
| 02_today | Cards, swipe left (Done), swipe right (Not needed) and the why sheet, insight, empty state |
| 03_people | List, muted people hidden, search with and without matches |
| 04_person | Promises, Timeline, About, snooze sheet, mute and unmute, Who they know |
| 05_all_open | Every filter, swipes on live and quiet rows, Skip on the why sheet |
| 06_sources | Stats, Review rows, appearance, privacy, muted people, design system, Every screen |
| 07_same_person | Merge with Undo, keep as two, empty list |
| 08_this_week | The weekly review |
| 09_setup | Read chats, link Telegram chats, extension token, read an export |
| 10_setup_new | Link WhatsApp by phone number and code |
| 11_every_state | Every row of the in-app Every screen list: loading, empty and error states, results |
| 12_deep_link | The pairing link from the QR code, and an unknown link |
| 13_dark_mode | Dark mode on every tab, a person and a sheet, and that it survives a relaunch |
| 14_still_on | The Still on? card on Today: Skip, Still on, It's done |
| 15_mute_cancel | Mute, then Cancel closes the dialog and leaves the chat unmuted |
| 16_person_swipe_done | On a person's page, swipe a promise done, then Undo brings it back |
| 17_today_undo | On Today, swipe a card done, then the toast's Undo brings it back |
| 18_today_hold | On Today, hold a card for its menu, then Snooze a day |
| 20_jump_to_message | A card's quote opens the Timeline at that message; Show me on a done one lands on the message that closed it |
| 21_today_snooze_week | On Today, hold a card and snooze it a week; the person's page says when it comes back |
| 23_track_this | Hold a Timeline message, track it as your promise, and it joins Promises |
| 24_private_note | A private note on About saves as you type and is there when you come back |
| 25_second_snooze | Snoozing something snoozed before asks Still on or let it go; Let it go marks it not needed |
| 28_settled_suggestion | A repeat of something already done says when you did it; Show me and Still open; a voice note in the Timeline |
| 29_merge_with | Same person as… on a person's page: search, confirm, back out, merge and Undo |

## In CI

`.github/workflows/mobile-e2e.yml` builds a release APK (x86_64) and runs the flows on an Android 14 emulator
for every PR that touches `mobile/` or `packages/`, and on main. Screenshots, `report.xml` and Maestro's logs
are in the run's `maestro-results` artifact; the run's summary lists each flow.

## On your own phone

1. Install Maestro on your computer: `curl -fsSL "https://get.maestro.mobile.dev" | bash`
2. On the phone, turn on Developer options and USB debugging, plug it in, and accept the prompt. `adb devices` should list it.
3. Install the app (an APK from the Mobile (Android APK) workflow, or `adb install soloyolo.apk`).
4. From the repo root: `mobile/.maestro/run.sh` (or `mobile/.maestro/run.sh path/to/app.apk` to install first).
   One flow: `maestro test mobile/.maestro/02_today.yaml`.

Each flow clears the app's data first, so a phone that was paired with your soloyolo has to pair again after a run.
Only one device should be connected, or set `ANDROID_SERIAL`.
