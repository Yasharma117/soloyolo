# loop — cold review (r1)

**Verdict:** a pleasant pen flourish that needs its caption. It reads as a script "Q" with a dot, or a ping-pong paddle and ball, not as a string tied round a finger. The one crossing, which carries the whole idea, is drawn wrong.

| recognition | ownability | meaning | craft | motion |
|---|---|---|---|---|
| 6 | 4 | 4 | 4 | 6 |

## 3 biggest problems

1. **The crossing is broken.** At 1024, the cut end of the descending loop stroke (≈430,630) touches the bottom curve at a point, so there is no gap at all. The under-gap on the stub side (≈340–380,670–710) is a thin, uneven sliver with a bump on its edge. At 60 px the crossing fills in and the "tied" reading is lost. Fix: give a symmetric gap of 0.5× stroke (32 px at the 64 master) on both sides of the over-strand, cut square to the under-strand's direction, and make the stub and the descending stroke share one exact axis.
2. **The weight jumps across sizes.** The master stroke is 64/1024 (6.25%), which is only 3.75 px at 60. The small drawing uses 100, so 60 looks spidery next to a heavy 40. Fix: one master at about 88/1024 that holds down to 40, plus a 29-only drawing at 104 with the stub removed.
3. **Ownability and meaning.** Too many ends compete: the stub, the tail tip, two cut ends and the dot. With them, the mark reads as Q / paddle / magnifier. At 29, the loop plus tail even reads as a chat bubble. Fix: drop the lower-left stub entirely (start the thread at the crossing) so it reads as one stroke ending in a sun. Then make the loop clearly finger-sized and taller than wide (h/w ≈ 1.15).

## Keep

- The amber tile. It is the only concept here that separates strongly from both the #f6f4ef and #0e0d0b strips.
- The tangerine sun as the single colour event.
- The trim-path reveal idea, and an end frame that matches the icon (I measured a mean diff of 0.09/255).

## Small fixes

- Tinted: the sun renders at ~#b0b0b0 grey and reads as disabled. Make it full white, since it is the hero.
- Optical centre: the bbox centre sits about 30 px right of 512. Shift the mark left about 20 px.
- Reveal: it starts with the lone stub, and at 0.40 s the partial stroke reads as a **"?"**, which is the wrong message for a promise-keeper. Start the draw from the loop top, or begin at the crossing.
- Reveal: the under-gap flickers as a dash during the draw. Mask it, or open the gap only after the over-strand passes.
- The sun's "throw" travels only about 50 px. Either throw it properly from the tail tip with a 1.1 overshoot, or just pop it.
- Fit: the mark ignores the sun→lilac promise gradient and the orchid, so nothing ties it to the app UI. Consider a sun→lilac gradient on the tail's last third.
- Android fg radius is 110 of the 132 safe zone. That is fine; leave it.
