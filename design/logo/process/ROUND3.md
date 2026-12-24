# Round 3 brief: final polish (last pass before the owner chooses)

Read: /home/user/logo2/BRIEF.md (rules), ROUND2.md (standards still apply unless changed here), this file,
your concept's round-3 cold review /home/user/logo2/reviews/r2/<key>.md, the set review /home/user/logo2/reviews/r2/_set.md,
your own NOTES.md and src/. Look at /home/user/logo2/reviews/r2/homescreen-light-1x.png and homescreen-dark-1x.png.
Do NOT call any mcp__hearthbot__ tools. Write only in your own folder. Move round-2 outputs to r2/ first (svg png motion lockups check sheet.png NOTES.md), then rebuild fresh with src/build.py.
No new concept directions: polish what is there. Fix the review's top problems and the small fixes you agree with; reject in writing if you must.

## Set decisions (these override ROUND2 where they differ)
- Grounds: ship both ios-light-amber and ios-light-cream. Amber is the set default unless your review shows your mark fails on amber
  even after fixing; then say so and keep cream. Every element must hold >= 1.8:1 against the ground at 40 px, or be separated by a
  ground-coloured moat (knock-out) of >= 0.25 stroke.
- Colour rule for all six: the promise element (line/underline/tick when it is "the promise") is #ff7b02 -> #d15ff8 on light grounds and
  #fbc157 -> #e299ff on night. A sun/orb/head is SOLID #ff7b02 on light grounds and solid #fbc157 on night (no per-ground hue changes).
  Ink #16150f on light, bone #f6f4ef on night. Tinted: hero 255, secondary 160, on black; whatever is the hero must be the 255 element.
- Android adaptive: farthest ink radius 280-295 of 312.9 at 1024 (normalise; some marks are too small now). Splash: <= 345 of 384 at 1152.
- Optical centre within 8 px of (512,512) measured as the average of bbox centre and ink centroid.
- Lockups: never put a tile on a page of the same colour. On the cream page use the amber tile; on the night page use the dark tile
  with the mark only if it separates, otherwise the tileless bone mark. Gap 0.8 x-height (horizontal) / 1.0 (stacked) as before.
  Build lockups by importing /home/user/logo2/wordmark/wordmark.py and src/lockup.py at build time (the wordmark is being polished in
  parallel; the coordinator will re-run your build.py at the end, so make sure build.py is deterministic and self-contained).
- Motion: fix what the review says; reveal 1.2-2.0 s, splash < 1 s, end frame equals the static icon. Make reveal-amber if amber is default.
- sheet.png (1720 x ~1000) same layout as round 2. Also write hero.png: 1600x900, ground #f6f4ef, showing your default iOS icon at 360 px,
  the dark icon at 360 px, and the horizontal lockup underneath, generous whitespace, no text other than the lockup itself.
- NOTES.md under 250 words: final spec numbers, what changed this round, review points rejected, weak spots left.
Reply with a short report.
