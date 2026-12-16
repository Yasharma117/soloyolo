# soloyolo logo concepts

Six original app-icon concepts for soloyolo, each taken through three rounds of refinement and cold review, plus a monoline wordmark.
Nothing here is wired into the app: `mobile/app.json` and `mobile/assets/` are untouched. This folder is for choosing a direction.

| Concept | Idea | Default light ground |
|---|---|---|
| [wink](wink/) | The o of the name, a check for "got it", and the promise underline as the mouth. | cream (amber also ships) |
| [cheer](cheer/) | A Y for yolo: one person, arms up, and the arms are a tick. | cream (amber also ships) |
| [pulled](pulled/) | A round bubble (the o) with one promise pulled out through its side. | amber |
| [loop](loop/) | One thread round an o, like a string on your finger, throwing a small sun. | amber |
| [underlined](underlined/) | You (an orb) resting on your promise underline, which gives under your weight. | cream |
| [one](one/) | A few messages as dots, and the one that is yours grown into the sun, underlined. | cream |

Recommendation: **wink**, runner-up **cheer**. Both cold reviewers ranked wink first in rounds 2 and 3.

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
