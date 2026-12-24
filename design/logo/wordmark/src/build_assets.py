"""Builds svg/, png/, lockups-preview.png, sheet.png and motion/ for the soloyolo wordmark.
Run: python3 src/build_assets.py [outdir]   (outdir defaults to the wordmark folder this src/ sits in)"""
import sys, os, io
SRC = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(SRC)
sys.path.insert(0, ROOT); sys.path.insert(0, SRC)
import cairosvg
from PIL import Image
import wordmark as WM, lockup, mono, motion
from geom import transform, bbox, centreline_d
D = sys.argv[1] if len(sys.argv) > 1 else ROOT
INK, BONE, PAPER, NIGHT = '#16150f', '#f6f4ef', '#f6f4ef', '#0e0d0b'
CREAM = ('#fff8ef', '#f3eadd'); NIGHTG = ('#26241f', '#0e0d0b')
for sub in ('svg', 'png', 'motion'): os.makedirs(f'{D}/{sub}', exist_ok=True)

def to_png(svg, path=None):
    b = cairosvg.svg2png(bytestring=svg.encode())
    if path: open(path, 'wb').write(b)
    return Image.open(io.BytesIO(b))

def label(x, y, t, col='#8a857a', size=16, weight='normal'):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" fill="{col}">{t}</text>'

def vgrad(i, a, b):
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'

# ---------------------------------------------------------------- svg/
CAP = 200
import json
for style in ['mono', 'serif']:
    for name, col in [('ink', INK), ('bone', BONE)]:
        open(f'{D}/svg/wordmark-{style}-{name}.svg', 'w').write(WM.svg_doc(style, col, CAP, pad=0))
        open(f'{D}/svg/wordmark-{style}-{name}-underline.svg', 'w').write(WM.svg_doc(style, col, CAP, pad=0, underline=True))
for name, col in [('ink', INK), ('bone', BONE)]:
    open(f'{D}/svg/wordmark-mono-{name}-underline-detached.svg', 'w').write(
        WM.svg_doc('mono', col, CAP, pad=0, underline=True, underline_form='detached'))
    open(f'{D}/svg/wordmark-mono-vy-{name}.svg', 'w').write(WM.svg_doc('mono', col, CAP, pad=0, y_form='v'))
json.dump(WM.MASTER, open(f'{D}/svg/MASTER.json', 'w'), indent=1)
# stroke source (centrelines in writing order, joined tail last) for motion work: same placement as the outlined mono
G = motion.geometry(WM.info('mono', CAP)['x_height'], form='joined')
m = G['m']
paths = [f'<path d="{centreline_d(c)}" fill="none" stroke="{INK}" stroke-width="{G["sw"]:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
         for c in G['strokes'] + [G['ul']['chain']]]
W_, H_ = G['width'], m['height']
open(f'{D}/svg/wordmark-mono-strokes.svg', 'w').write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_:.2f} {H_:.2f}" width="{W_:.0f}" height="{H_:.0f}">'
    f'<title>soloyolo (centreline strokes in writing order, joined underline last, for animation)</title>'
    f'<g transform="translate(0 {m["ascender"]:.2f})">{"".join(paths)}</g></svg>')

# ---------------------------------------------------------------- png/
for style in ['mono', 'serif']:
    for size_name, cap in [('64', 64), ('240', 240)]:
        for bgn, bg, col in [('light', PAPER, INK), ('dark', NIGHT, BONE)]:
            to_png(WM.svg_doc(style, col, cap, bg=bg), f'{D}/png/wordmark-{style}-{bgn}-cap{size_name}.png')
    for bgn, bg, col in [('light', PAPER, INK), ('dark', NIGHT, BONE)]:
        to_png(WM.svg_doc(style, col, 240, bg=bg, underline=True), f'{D}/png/wordmark-{style}-{bgn}-cap240-underline.png')
        if style == 'mono':
            to_png(WM.svg_doc(style, col, 240, bg=bg, underline=True, underline_form='detached'),
                   f'{D}/png/wordmark-{style}-{bgn}-cap240-underline-detached.png')
    for name, col in [('ink', INK), ('bone', BONE)]:
        to_png(WM.svg_doc(style, col, 480, pad=0), f'{D}/png/wordmark-{style}-{name}-cap480-transparent.png')

# ---------------------------------------------------------------- placeholder icons
def tile_icon(fill='#e8a317'):
    def f(x, y, size):
        k = size / 1024
        return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})"><rect width="1024" height="1024" rx="229" fill="{fill}"/>'
                f'<circle cx="512" cy="512" r="260" fill="none" stroke="#16150f" stroke-width="80"/></g>')
    return f
def ring_icon(col):
    """Tileless placeholder mark: a ring of stroke 80 inside the 600-unit box."""
    def f(x, y, size):
        k = size / 1024
        return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})">'
                f'<circle cx="512" cy="512" r="260" fill="none" stroke="{col}" stroke-width="80"/></g>')
    return f

def clear_box(x, y, w, h, c, col):
    return f'<rect x="{x-c:.1f}" y="{y-c:.1f}" width="{w+2*c:.1f}" height="{h+2*c:.1f}" fill="none" stroke="{col}" stroke-dasharray="6 5" stroke-width="1.2"/>'

# ---------------------------------------------------------------- lockups-preview.png
AMBER_TILE = '#e8a317'
def preview():
    PW = 2480; parts = []; y = 70; maxx = [0]
    parts.append(label(60, 46, 'soloyolo lockups, round 3 (master wordmark, stroke 0.17 x-height). Placeholder icon: amber tile with an 80/1024 ring; tileless: the ring alone. Dashed box = clear space (1 x-height).', '#16150f', 21))
    xh = 64
    for bgname, bg, col in [('light', PAPER, INK), ('dark', NIGHT, BONE)]:
        hb, hw, hh = lockup.horizontal('mono', xh, col, icon=tile_icon())
        sb, sw, sh = lockup.stacked('mono', xh, col, icon=tile_icon())
        nb, nw, nh = lockup.horizontal('mono', xh, col, icon=ring_icon(AMBER_TILE), mark_stroke=80)
        ub, uw, uh = lockup.horizontal('mono', xh, col, icon=tile_icon(), underline=True)
        db, dw, dh = lockup.horizontal('mono', xh, col, icon=tile_icon(), underline=True, underline_form='detached')
        rowh = sh + 2 * xh + 190
        parts.append(f'<rect x="0" y="{y}" width="{PW}" height="{rowh}" fill="{bg}"/>')
        tc = BONE if bgname == 'dark' else '#16150f'
        parts.append(label(60, y + 34, f'Monoline, {bgname}', tc, 19))
        ox, oy = 60 + xh, y + 60 + xh
        parts.append(clear_box(ox, oy, hw, hh, xh, '#c7a35a')); parts.append(f'<g transform="translate({ox} {oy})">{hb}</g>')
        parts.append(label(ox - xh, oy + hh + xh + 22, 'horizontal: tile 2.0 xh, gap 0.8 xh', '#8a857a', 13))
        oy2 = oy + hh + 2 * xh + 44
        parts.append(clear_box(ox, oy2, nw, nh, xh, '#c7a35a')); parts.append(f'<g transform="translate({ox} {oy2})">{nb}</g>')
        parts.append(label(ox - xh, oy2 + nh + xh + 22, 'tileless: mark stroke = letter stroke (0.17 xh), gap 0.8 xh from the ink', '#8a857a', 13))
        sx = ox + hw + 3 * xh
        parts.append(clear_box(sx, oy, sw, sh, xh, '#c7a35a')); parts.append(f'<g transform="translate({sx} {oy})">{sb}</g>')
        parts.append(label(sx - xh, oy + sh + xh + 22, 'stacked: tile 3.4 xh, gap 1.0 xh', '#8a857a', 13))
        ux = sx + sw + 3 * xh
        parts.append(clear_box(ux, oy, uw, uh, xh, '#c7a35a')); parts.append(f'<g transform="translate({ux} {oy})">{ub}</g>')
        parts.append(label(ux - xh, oy + uh + xh + 22, 'hero: the y runs on as the promise underline (joined, default)', '#8a857a', 13))
        oy3 = oy + uh + 2 * xh + 44
        parts.append(clear_box(ux, oy3, dw, dh, xh, '#c7a35a')); parts.append(f'<g transform="translate({ux} {oy3})">{db}</g>')
        parts.append(label(ux - xh, oy3 + dh + xh + 22, 'hero option: detached underline (0.12 xh at 0.30 xh)', '#8a857a', 13))
        tx = ux + uw + 3 * xh; ty = oy
        for i, sxh in enumerate([22, 11, 8]):
            b2, w2, h2 = lockup.horizontal('mono', sxh, col, icon=tile_icon())
            parts.append(f'<g transform="translate({tx} {ty})">{b2}</g>')
            parts.append(label(tx, ty + h2 + 18, f'x-height {sxh}px, master (ratio {WM.MASTER["ratio"]})', '#8a857a', 13))
            maxx[0] = max(maxx[0], tx + max(w2, 260) + 60)
            ty += h2 + 44
        y += rowh
    PW = int(max(PW, maxx[0]))
    parts = [p_.replace('width="2480"', f'width="{PW}"') for p_ in parts]
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}" height="{y}"><rect width="100%" height="100%" fill="#ffffff"/>{"".join(parts)}</svg>'
to_png(preview(), f'{D}/lockups-preview.png')

# ---------------------------------------------------------------- motion/
MOTION = motion.export_all(f'{D}/motion')
json.dump(MOTION, open(f'{D}/motion/report.json', 'w'), indent=1)

# ---------------------------------------------------------------- metrics (for the sheet and NOTES)
import metrics
MET = metrics.all_metrics()
json.dump(MET, open(f'{D}/svg/metrics.json', 'w'), indent=1)

# ---------------------------------------------------------------- sheet.png (1720 wide)
import base64
def embed(im, x, y, w, h):
    b = io.BytesIO(); im.save(b, 'PNG')
    return f'<image x="{x:.1f}" y="{y}" width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}"/>'

def sheet():
    SW_, parts, defs = 1720, [], [vgrad('cream', *CREAM), vgrad('night', *NIGHTG)]
    # 1. hero on cream and on night (joined underline)
    parts.append(f'<rect x="0" y="0" width="{SW_}" height="250" fill="url(#cream)"/>')
    parts.append(f'<rect x="860" y="0" width="{SW_-860}" height="250" fill="url(#night)"/>')
    parts.append(label(30, 30, 'soloyolo wordmark, round 3', '#16150f', 18, 'bold'))
    for x0, col in [(70, INK), (930, BONE)]:
        xh = 76; m = WM.info('mono', x_height_px=xh, underline=True)
        g, w, h = WM.wordmark('mono', col, None, x_height_px=xh, underline=True)
        parts.append(f'<g transform="translate({x0 + (720 - w) / 2:.1f} {(250 - h) / 2 + 6 + m["ascender"]:.1f})">{g}</g>')
    # 2. glyph details: s, y, o with guides
    y0 = 250; parts.append(f'<rect x="0" y="{y0}" width="{SW_}" height="290" fill="{PAPER}"/>')
    k = 0.24; base = y0 + 30 + mono.ASC * k
    gx = 60; from geom import to_d
    for ch in ['s', 'Y', 'o']:
        gl = mono.GLYPHS[ch](); bx0, by0, bx1, by1 = bbox(gl['fill'])
        fills = [transform(f, k, gx - bx0 * k, base) for f in gl['fill']]
        parts.append(f'<path d="{to_d(fills)}" fill="{INK}"/>')
        for kind, c, wdt in gl['centre']:
            parts.append(f'<path d="{centreline_d(transform(c, k, gx - bx0 * k, base))}" fill="none" stroke="#ff7b02" stroke-width="1.3"/>')
        gx += (bx1 - bx0) * k + 60
    for v, t in [(0, 'baseline'), (190, '0.38 xh'), (500, 'x-height'), (730, 'l')]:
        yy = base - v * k
        parts.append(f'<line x1="40" x2="{gx-20:.0f}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#9ec6e8" stroke-width="1"/>')
        parts.append(label(gx - 14, yy + 4, t, '#7a9bb8', 11))
    notes = [f's: spine {MET["s_spine_deg"]} deg, {MET["s_spine_xh"]} xh thick at its middle (body 0.165 xh)',
             f'y: bowl tapers into the stem at 0.38 xh',
             f'peak ink density (window 2 strokes): o {MET["density"]["o"]}, y crotch {MET["density"]["y_crotch"]},',
             f'y hook {MET["density"]["y_hook"]}, s {MET["density"]["s"]}',
             f'ink gaps s-o / o-l / o-y (x-height): {MET["gaps_xh"]["so"]} / {MET["gaps_xh"]["ol"]} / {MET["gaps_xh"]["oY"]}',
             f'stroke 0.17 xh; at an 8 px x-height = {MET["px8"]["stroke"]} px, o counter {MET["px8"]["o_counter"]} px']
    for j, t in enumerate(notes):
        parts.append(label(700, y0 + 52 + 22 * j, t, '#6b675e', 13))
    lx = 1210; ly = y0 + 34
    parts.append(label(lx, ly, f'master at every size (w/h {WM.MASTER["ratio"]})', '#16150f', 14, 'bold'))
    ly += 20
    for xh in [30, 20, 14, 11, 8]:
        mm = WM.info('mono', x_height_px=xh); g, w, h = WM.wordmark('mono', INK, None, x_height_px=xh)
        parts.append(f'<g transform="translate({lx} {ly + mm["ascender"]:.1f})">{g}</g>')
        parts.append(label(lx + w + 14, ly + mm['ascender'], f'xh {xh}px', '#8a857a', 12))
        ly += h + 9
    # 3. lockups on cream and night
    y1 = 540; parts.append(f'<rect x="0" y="{y1}" width="860" height="230" fill="url(#cream)"/>')
    parts.append(f'<rect x="860" y="{y1}" width="860" height="230" fill="url(#night)"/>')
    for x0, col in [(40, INK), (900, BONE)]:
        xh = 30
        hb, hw, hh = lockup.horizontal('mono', xh, col, icon=tile_icon())
        nb, nw, nh = lockup.horizontal('mono', xh, col, icon=ring_icon(AMBER_TILE), mark_stroke=80)
        sb, sw, sh = lockup.stacked('mono', 24, col, icon=tile_icon())
        parts.append(f'<g transform="translate({x0} {y1 + 26})">{hb}</g>')
        parts.append(f'<g transform="translate({x0} {y1 + 26 + hh + 30})">{nb}</g>')
        parts.append(f'<g transform="translate({x0 + 820 - sw - 20:.1f} {y1 + 14})">{sb}</g>')
        parts.append(label(x0, y1 + 220, 'tile 2.0 / gap 0.8 · tileless: mark stroke = 0.17 xh · stacked: tile 3.4 / gap 1.0', '#8a857a', 12))
    # 4. write-on frames (rendered from the Lottie)
    an = motion.build('joined'); y2 = 770
    frames = [10, 34, 60, 70, 80, 98]
    fw = SW_ / 6; fh = round(fw * motion.CH / motion.CW)
    for i, f in enumerate(frames):
        parts.append(embed(motion.frame_png(an, f, int(fw)), i * fw, y2, fw, fh))
        parts.append(label(i * fw + 10, y2 + 18, f'{f/60:.2f}s', '#a8a399', 12))
    H = y2 + fh
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{SW_}" height="{H}">'
            f'<defs>{"".join(defs)}</defs><rect width="100%" height="100%" fill="#fff"/>{"".join(parts)}</svg>')
to_png(sheet(), f'{D}/sheet.png')

# ---------------------------------------------------------------- hero.png (1600 x 900 on paper)
def hero():
    W_, H_ = 1600, 900
    xh1 = 150; m1 = WM.info('mono', x_height_px=xh1); g1, w1, h1 = WM.wordmark('mono', INK, None, x_height_px=xh1)
    xh2 = 96; m2 = WM.info('mono', x_height_px=xh2, underline=True); g2, w2, h2 = WM.wordmark('mono', INK, None, x_height_px=xh2, underline=True)
    gap = 120; top = (H_ - (h1 + gap + h2)) / 2
    parts = [f'<rect width="{W_}" height="{H_}" fill="{PAPER}"/>',
             f'<g transform="translate({(W_ - w1) / 2:.1f} {top + m1["ascender"]:.1f})">{g1}</g>',
             f'<g transform="translate({(W_ - w2) / 2:.1f} {top + h1 + gap + m2["ascender"]:.1f})">{g2}</g>']
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}" height="{H_}">{"".join(parts)}</svg>'
to_png(hero(), f'{D}/hero.png')
print('ok', MOTION)
