# Releasing the phone app

The app in `mobile/` ships two ways:

- **Android**: an APK attached to every GitHub release, built by `.github/workflows/mobile.yml`. Anyone can
  install it; no Play Store needed.
- **iOS**: through TestFlight or the App Store, built with Expo's EAS (or Xcode) by whoever holds the Apple
  Developer account.

Either way, the app talks to a soloyolo server you run yourself. Without one it shows a demo with made-up
people.

## Install the Android app

1. Open the [latest release](https://github.com/Yasharma117/soloyolo/releases/latest) on your phone and
   download `soloyolo-<version>.apk`.
2. Open the file. Android asks to allow installs from this source (your browser or Files app): turn on
   **Allow from this source**, go back, and tap **Install**. You can turn the setting off again afterwards.
3. Optional, but worth it: check the file is the one we built. Each APK has a `.sha256` file next to it.
   On a computer:

   ```bash
   sha256sum -c soloyolo-<version>.apk.sha256        # Linux
   shasum -a 256 -c soloyolo-<version>.apk.sha256    # macOS
   ```

   It should print `OK`. The release APK is signed with soloyolo's key; Android refuses an update signed
   with a different key, so later versions install over this one only if they come from the same place.

An APK whose name ends in `-debugkey` was signed with the public debug key, for testing. Don't install it
as your everyday copy: the real release can't update over it (you'd have to uninstall first, losing the
app's settings).

## Cut a release (owner)

```bash
git tag v0.2.0
git push origin v0.2.0
```

The tag runs `mobile.yml`: it builds the APK, creates the GitHub release for the tag if `release.yml`
hasn't already, and uploads `soloyolo-0.2.0.apk` and `soloyolo-0.2.0.apk.sha256` to it. The version name
comes from the tag; the Android `versionCode` is `100 + the workflow run number`, so it always goes up.

You can also run the workflow by hand (**Actions → Mobile (Android APK) → Run workflow**); that build is
only uploaded as a workflow artifact, not to a release.

### Signing key (once)

The release keystore lives outside the repo, at `~/.soloyolo-signing/` on the owner's Mac
(`release.p12`, a PKCS12 keystore with alias `soloyolo`; the password is in `README.txt` there). CI reads it
from four repository secrets. Set them once:

```bash
gh secret set ANDROID_KEYSTORE_BASE64  -R Yasharma117/soloyolo < ~/.soloyolo-signing/release.p12.base64
gh secret set ANDROID_KEYSTORE_PASSWORD -R Yasharma117/soloyolo < ~/.soloyolo-signing/keystore-password.txt
gh secret set ANDROID_KEY_ALIAS        -R Yasharma117/soloyolo < ~/.soloyolo-signing/key-alias.txt
gh secret set ANDROID_KEY_PASSWORD     -R Yasharma117/soloyolo < ~/.soloyolo-signing/keystore-password.txt
```

Until they're set, CI signs with the debug key and names the APK `-debugkey`. Back the directory up
somewhere safe: if the key is lost, nobody can ship an update that installs over existing copies.

Signing is wired by `mobile/plugins/with-release-signing.js`, an Expo config plugin, because
`npx expo prebuild` regenerates `mobile/android` on every build (that folder is gitignored; the repo-root
`android/` folder is a different app, the notification listener). To build a signed APK on your own
machine (needs Java 17 and the Android SDK):

```bash
cd mobile
npx expo prebuild --platform android --clean
SOLOYOLO_KEYSTORE_FILE=~/.soloyolo-signing/release.p12 \
SOLOYOLO_KEYSTORE_PASSWORD="$(cat ~/.soloyolo-signing/keystore-password.txt)" \
SOLOYOLO_KEY_ALIAS=soloyolo \
SOLOYOLO_KEY_PASSWORD="$(cat ~/.soloyolo-signing/keystore-password.txt)" \
  ./android/gradlew -p android assembleRelease
```

## iOS: TestFlight and the App Store (owner)

You need the Apple Developer account and, for EAS, a free Expo account. `mobile/eas.json` has three
profiles: `development` (a simulator build with the dev client; run `npx expo install expo-dev-client`
first), `preview` (internal distribution to registered devices) and `production` (App Store / TestFlight,
build number bumped automatically on EAS's side).

### Once

1. In [App Store Connect](https://appstoreconnect.apple.com) → **Apps → +**, create the app with bundle ID
   `dev.soloyolo.app` (register the ID under Certificates, Identifiers & Profiles first if it isn't
   offered). Note the app's **Apple ID** (a number, under App Information) and your **Team ID** (top right
   of [developer.apple.com/account](https://developer.apple.com/account)).
2. Put them in `mobile/eas.json` under `submit.production.ios`, replacing the `REPLACE_WITH_...`
   placeholders (`appleId` is your Apple account email, `ascAppId` the app's number, `appleTeamId` the
   team ID).
3. Log in and link the project (this writes an `extra.eas.projectId` into `app.json`; commit it):

   ```bash
   cd mobile
   npx eas-cli login
   npx eas-cli init
   ```

### Each release

```bash
cd mobile
npx eas-cli build -p ios --profile production   # EAS creates the certificate and provisioning profile for you
npx eas-cli submit -p ios --latest              # uploads the build to App Store Connect
```

The build shows up in **TestFlight** after Apple processes it (10–30 minutes). The export-compliance
question is already answered (`ITSAppUsesNonExemptEncryption = false` in `app.json`; the app only uses
HTTPS).

- **Internal testers** (up to 100 people on your App Store Connect team) can install right away.
- **TestFlight public link**: add an External testing group, enable the public link, and anyone with it
  can install (up to 10,000 testers). The first build for external testers goes through a short Beta App
  Review. Builds expire after 90 days, so keep shipping.
- **App Store**: fill in the listing, screenshots and privacy answers, pick the build and **Submit for
  Review**.

**App Review and the self-hosted server.** Reviewers can't run your server, and an app that shows nothing
without one is often rejected (guideline 2.1, "app completeness"). soloyolo already falls back to a demo
with made-up people when no server is reachable: make sure that demo is reachable from the first screen,
and in **App Review Information → Notes** write something like:

> soloyolo is open source and connects to a server the user runs on their own computer
> (github.com/Yasharma117/soloyolo). Without a server the app runs in demo mode with sample data, which
> shows every feature. No account or sign-in is needed.

TestFlight public links get a lighter review than the App Store, so they are the easier path for an
open-source, self-hosted audience.

### Limits of EAS's free tier

Expo's free plan includes a small monthly allowance of builds (around 15 iOS builds a month, on the
low-priority queue, so a build can wait a while). `eas submit` is free. If that's not enough, build on
your Mac with Xcode instead:

```bash
cd mobile
npx expo prebuild -p ios --clean
open ios/soloyolo.xcworkspace
```

In Xcode select your team under **Signing & Capabilities**, pick **Any iOS Device**, bump the build
number, then **Product → Archive → Distribute App → App Store Connect**. The upload lands in TestFlight
like an EAS build. (`mobile/ios` is regenerated by prebuild and gitignored.)
