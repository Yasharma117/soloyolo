# Underlined you (round 3)

**Mark.** You (an orb) rest on your promise underline, which gives under you and ends in a pen flick.

**Spec (1024).** 703 x 436, ink 14.3%, optical centre (512.1, 512.0). Stroke 96 tapering to 70, end at 27°. Orb 340, centred on the line. Moat 28; 40 in the hinted cut for 40 px and below. Android far radius 288; splash 336/384. Reveal 1.52 s, splash 0.85 s; the end frame matches the icon.

**Changed**
- Scaled up past the 600 standard: at 600 x 350 it read as a dot over a dash at 29 px (fix 1).
- The orb sits centred over a ground moat, so the dip shows (fix 2).
- The line is a filled outline, so the flick can taper (fix 3).
- The orb is solid #ff7b02, #fbc157 on night (ROUND3 rule).
- The orb falls in at full opacity; the give peaks 80 ms after contact.
- Lockups: amber tile on cream. Night is tileless, since the dark tile's bottom matches the page.

**Default: cream.** Contrast at 40 px:
- Cream: line 2.43, orb 2.22, nothing below 1.8.
- Amber: orb 1.59, line 1.73 (61% below 1.8).

**Rejected**
- Tinted line #b0: kept ROUND3's 160.
- o–l spacing: wordmark's job.

**Weak spots**
- The tangerine orb reads as sun over water more than "you"; round 2's ink orb was more distinctive.
- The amber-tile lockup fails 1.8 at small sizes.
- reveal.svg is untested in a browser.
