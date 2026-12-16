# Cheer (round 3)

**Spec (1024).** The mark is 433x600, optical centre (512,508). Stroke 80 everywhere. Head 184 (2.3x stroke), with 45 gaps to both arms. Fillets: crotch 40, shoulders 34. Ink 8.8%. The ≤40 px cut has stroke 92 and gap 56. Android: radius 288/312.9, 0% outside the safe zone. Splash: 330/384. Head: solid #ff7b02 on light, #fbc157 on night. Tinted: 255/160.

**Changed**
- The body is one outline: three equal capsules with tangent fillets. No notch, no bulge (explorations/r3/junction.png).
- The head sits on the bisector, so both gaps are equal.
- Android went from 228 to 288. The stem terminal is snapped to whole pixels at 48 px.
- Motion: the head rises 40 px while it scales. The fillets close after the tick settles. The end frame is within 27/255 of the static icon.
- The night lockup uses the bare bone mark, because the dark tile doesn't separate.

**Default: cream.** The head is 1.62:1 on amber, below the 1.8:1 rule. No moat helps, because the head only touches ground. Amber still ships. To flip the default, set `DEFAULT_OVERRIDE` in build.py.

**Rejected:** the gradient head and the tinted #c8 (ROUND3 overrides both), lockup gap 1.0 (ROUND3 keeps 0.8), and the "s" terminal, which belongs to the wordmark.

**Weak:** ownability, cream among white tiles, the small bare mark in night lockups, and the CSS SVG, checked only by a static render.
