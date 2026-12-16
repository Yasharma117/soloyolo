# Round 2 brief (art direction)

Read in this order: /home/user/logo2/BRIEF.md (rules still apply), this file, your concept's cold review
/home/user/logo2/reviews/r1/<key>.md, the set review /home/user/logo2/reviews/r1/_set.md, your own NOTES.md and src/.
Look at /home/user/logo2/reviews/r1/homescreen-light.png and homescreen-dark.png.
Do NOT call any mcp__hearthbot__ tools. Write only in your own concept folder. Keep src/build.py regenerating everything.
Keep round-1 outputs: move them to r1/ inside your folder first (mkdir r1 && move svg png motion sheet.png NOTES.md there), then rebuild fresh.

## Set standards (apply unless your review gives a strong reason not to; if you deviate, say why in NOTES.md)
- Grounds: ship BOTH cream (#fff8ef -> #f3eadd, vertical) and amber (#fdd086 -> #fbad41, vertical) iOS light variants;
  name them ios-light-cream and ios-light-amber, and say which you recommend as the default. Dark: #26241f -> #0e0d0b.
- Mark size: longest side 600 +/- 16 of 1024, optical centre within 8 px of (512,512), ink cover roughly 10-13%.
- Stroke: 80/1024 with round caps as the default for stroke marks (range 72-92 if the review asks), at least 2.5 px at 29 pt @1x.
- Promise gradient (left -> right along the stroke): on cream and amber #ff7b02 -> #d15ff8; on night #fbc157 -> #e299ff.
  Sun orbs: #fbc157 -> #ff7b02 at 135 deg. Use palette colours only.
- Dark: ink becomes bone #f6f4ef; secondary elements at least 45% bone. Ship a transparent-dark variant.
- Tinted: hero 255, secondary 160, on black.
- Small sizes: a hinted cut at <=40 px, judged on the home-screen test, not in isolation.

## New this round
1. Fix the 3 main problems in your review, plus the small fixes you agree with. Disagree in writing if you must.
2. Lockups with the wordmark: import /home/user/logo2/wordmark/wordmark.py (and wordmark/src/lockup.py if useful) AT BUILD TIME
   (it is being revised in parallel; import, don't copy). Make lockups/ with horizontal and stacked, mono wordmark, on cream and
   night, as SVG + PNG. Follow the set review's lockup rule: match strokes (tile 2.0 x-height, gap 0.8; stacked 3.4, gap 1.0).
   If the wordmark import fails at the moment you build, retry once after a minute, else skip and say so.
3. Home-screen check: render your iOS light (both grounds) and dark icon into a copy of the reviewer's home-screen idea
   (simple PIL mock with neighbour tiles) at 1x and 3x, save as check/homescreen-*.png and look at them.
4. Motion: fix what the review says; keep reveal 1.2-2.0 s and splash < 1 s; end frame must equal the static icon.
   Render GIFs from the Lottie as before. Also make motion/reveal-amber.json/.gif if amber is your recommended default.
5. sheet.png (1720 x ~1000): same layout as round 1 plus a row showing both grounds, the lockups, and a small 1x home-screen crop.
6. NOTES.md under 250 words: what changed and why, the review points you rejected and why, weak spots left.
Reply with a short report (what changed, review points addressed/rejected, weak spots).
