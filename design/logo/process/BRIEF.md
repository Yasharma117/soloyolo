# soloyolo logo work: shared brief (round 1)

soloyolo is a local-first personal CRM. It reads your WhatsApp/iMessage threads, pulls out the promises and asks
("I'll send the deck Friday", "can you call Mum?") and reminds you to keep them. The name is fixed: solo (just you,
your own tool, nobody watching) + yolo (one life, go for it). The app ships Expo's default icon today.

Design language (from packages/design-system/src/tokens/index.ts, copied to /home/user/logo2/kit/tokens-from-repo.ts):
warm paper ground (paper50 #f6f4ef, cream gradient creamA #fff8ef -> creamB #f3eadd), night ground (#0e0d0b / #26241f),
ink #16150f, marigold accent (#e8a317, #f2b33d), the warm button gradient amber200 #fdd086 -> amber400 #fbad41,
"atoms" accents sun #fbc157, tangerine #ff7b02, orchid #d15ff8, lilac #e299ff, the sun->lilac gradient underline the app
draws under the owed words of a promise, two-tone avatar "orbs" per person, a dot-grid texture, radii up to 28 (cards)
and pills, Newsreader serif for headlines, platform sans for body. Warm, calm, editorial, a little playful.

## Rules for every agent
- Do NOT call any mcp__hearthbot__ tools. Do not touch git, GitHub, or /home/claude/soloyolo (read-only reference is fine).
- Original work only. Reference others for patterns, never copy a mark.
- Python: `import sys; sys.path.insert(0,'/home/user/logo2/kit'); from kit import *` gives tokens T, png(), squircle(),
  android_preview(), safe_zone_check(), lg()/lgu()/wrap(), font(). cairosvg + Pillow render SVG to PNG.
  python-lottie 0.7.2 is importable after `import kit` (it adds /opt/lottiepkg/lottie-0.7.2/lib to sys.path):
  `from lottie.parsers.svg import parse_svg_file; from lottie.exporters.core import export_lottie; from lottie.exporters.gif import export_gif`
  and `from lottie import objects` for keyframes (trim paths, transforms, opacity). Render the GIF FROM the Lottie, so the
  GIF proves the Lottie plays. No browser is available; do not try to install one or download one.
- Do not pip install anything else unless essential; never run downloaded code.
- Write only inside your own folder named below. Read anything under /home/user/logo2.
- Look at what you make: render PNGs and open them with the Read tool before calling anything done. Judge honestly.
- Keep NOTES.md short: what the mark means, what you changed and why (one line each), known weak spots.

## Icon geometry
- Master art on a 1024 square. iOS: no baked corners, shadows, blur or glow; the system masks and adds glass.
  Main content centred and optically balanced; typical glyph fills ~55-68% of the square.
- iOS appearances: light (default), dark (mark on dark ground or transparent bg variant), tinted (a grayscale,
  single-luminance version the system tints: supply white/grey art on black). Also export the art as separate layers
  (background + 1-2 foreground SVGs) ready for Icon Composer.
- Android adaptive: 108dp layers (render at 432px = xxxhdpi and at 1024). Everything in the foreground must sit inside the
  66dp safe circle (radius 312.9 at 1024; use safe_zone_check(), aim for 0.0). Background layer = full bleed.
  Monochrome layer for themed icons: single colour, same safe zone.
- Splash: Android 12+ splash icon (no icon background): 288dp canvas, mark inside the central 192dp circle
  (export 1152px PNG + SVG); plus a plain launch-screen mark SVG for iOS/Expo (mark only, transparent).
- Small sizes: check at 60, 40 and 29 px (iOS points) and 48px Android. Hint strokes/gaps so nothing clogs or vanishes.

## Motion
- A launch reveal of 1.2-2.0 s (for a launch film / first-run) AND a splash cut that finishes under 1000 ms.
- Start state may be empty; end state must be exactly the static mark. Easing: ease-out for entrances, a small overshoot
  only where it means something. Deliver: reveal.json (Lottie, 60fps, 1024x1024), reveal.gif (rendered from the Lottie,
  ~480px, looping with a 1 s hold on the final frame), splash.json + splash.gif, and reveal.svg (self-contained
  CSS-animated SVG that loops, with prefers-reduced-motion showing the final frame).
