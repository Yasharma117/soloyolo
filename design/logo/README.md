# soloyolo logo

**Wink is soloyolo's icon** (picked Dec 24, 2026). It is wired into the app on this branch:
- `mobile/assets/icon.png`, `icon-dark.png`, `icon-tinted.png`: the iOS icon in light, dark and tinted (from `wink/png/`).
- `mobile/assets/android-icon-*.png`: the Android adaptive icon (cream background, foreground, themed monochrome).
- `mobile/assets/splash-icon*.png`: the launch screen mark, drawn at 240 pt on paper (night in dark mode) by expo-splash-screen.
- `LaunchWink` in the design system: the app's first frame is the same mark in the same place, so the native launch screen
  hands over invisibly. Once it has gone, the mark winks once (the check drops flat onto the lid line and folds back up)
  and fades into the first screen. Reduce Motion skips the wink.
- `Mark` and `Lockup` in the design system draw the mark and the mark-plus-wordmark from the same paths (`components/Brand/paths.ts`).

The other five concepts are kept in `archive/` as they were. Below is how the six compared.

| Concept | Idea | Default light ground |
|---|---|---|
| [wink](wink/) | The o of the name, a check for "got it", and the promise underline as the mouth. | cream (amber also ships) |
| [cheer](archive/cheer/) | A Y for yolo: one person, arms up, and the arms are a tick. | cream (amber also ships) |
| [pulled](archive/pulled/) | A round bubble (the o) with one promise pulled out through its side. | amber |
| [loop](archive/loop/) | One thread round an o, like a string on your finger, throwing a small sun. | amber |
| [underlined](archive/underlined/) | You (an orb) resting on your promise underline, which gives under your weight. | cream |
| [one](archive/one/) | A few messages as dots, and the one that is yours grown into the sun, underlined. | cream |

Both cold reviews ranked wink first and cheer second.

## What each concept folder holds
- `sheet.png`: the whole concept on one page; `hero.png`: default and dark icon with the lockup.
- `svg/`, `png/`: iOS light (cream and amber), dark, transparent dark, tinted, Icon Composer layers, small-size cut (40 px and below),
  Android adaptive foreground/background/monochrome (432 and 1024), Android 12 splash (1152), iOS launch mark.
- `motion/`: `reveal.json` (Lottie, 1.2-2.0 s), `splash.json` (Lottie, under 1 s), GIFs rendered from the Lottie, `reveal.svg` (CSS, with a reduced-motion final frame).
- `lockups/`: horizontal and stacked lockups with the wordmark, on cream and night.
- `NOTES.md`: final spec numbers, what changed, weak spots. `src/`: the generators.

## Wordmark
`wordmark/`: monoline lowercase "soloyolo" (primary), a Newsreader serif version for editorial use (font under the OFL, licence in `wordmark/font/OFL.txt`),
an optional joined promise underline under "olo", and a write-on animation in `wordmark/motion/`.

## Process
`process/` holds the briefs for each round and every cold review (`process/reviews/r1`, `r2`), including mocked home screens.

## Rebuilding
The generators were written in a scratch workspace and use absolute paths under `/home/user/logo2/` (shared kit in `kit/`).
To rebuild, copy this folder to that path (or update the paths) and run `python3 <concept>/src/build.py`. Needs Python 3 with
cairosvg, Pillow, fonttools, and python-lottie 0.7.2.

## Not verified
No browser or device was available: the Lottie files were checked only with python-lottie's renderer, and the CSS-animated SVGs only by their static frame.
