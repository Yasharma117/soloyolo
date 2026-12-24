"""Regenerates every Wink r3 deliverable: python3 src/build.py (from anywhere). About 3 minutes. Deterministic: it reads
only kit/, wordmark/ (imported at build time) and this folder's src/. Round-1/2 outputs in r1/ and r2/ are not touched."""
import sys, os, io, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import *
import wink_mark as MK
import wink_motion as MO_
from PIL import Image, ImageDraw
from lottie.exporters.core import export_lottie
from lottie.parsers.tgs import parse_tgs
from lottie.exporters.cairo import export_png
from lottie import objects
from lottie.nvector import NVector as V

S = f'{ROOT}/svg'; P = f'{ROOT}/png'; MO = f'{ROOT}/motion'; LK = f'{ROOT}/lockups'; CK = f'{ROOT}/check'
for d in (S, P, MO, LK, CK, f'{S}/icon-composer', f'{S}/android', f'{P}/android', f'{P}/small'): os.makedirs(d, exist_ok=True)
def save(path, s): open(path, 'w').write(s); return s
G = MK.master(); GS = MK.small()
REPORT = dict(master=MK.measure(G), small=MK.measure(GS), wordmark_import=MK.WORDMARK_OK,
              o_from_wordmark=dict(rx=MK.O_RX, ry=MK.O_RY, aspect=round(MK.O_ASPECT, 4), stroke=MK.O_SW))
EXT = MK.extent(G)
K_ANDROID = round(288 / EXT, 4)   # set rule: farthest ink at 288 of 312.9 on the 1024 108dp layer
K_SPLASH = round(340 / EXT, 4)    # set rule: <= 345 of 384 on the 1152 (288dp) canvas

# ---------- iOS ----------
DEFAULT = 'light-cream'   # amber fails the 1.8:1 rule on the mouth (see NOTES); cream holds 2.1:1
IOS = {'light-cream': 'cream', 'light-amber': 'amber', 'dark': 'dark', 'tinted': 'tinted'}
for nm, m in IOS.items():
    s = save(f'{S}/ios-{nm}.svg', MK.icon(m, G)); png(s, 1024).convert('RGB').save(f'{P}/ios-{nm}-1024.png')
s = save(f'{S}/ios-dark-transparent.svg', MK.icon('dark', G, bg=False)); png(s, 1024).save(f'{P}/ios-dark-transparent-1024.png')
for m in ('cream', 'amber', 'dark'):
    bd, bgr = MK.bg_svg(m); save(f'{S}/icon-composer/{m}-0-background.svg', wrap(bgr, bd))
for m in ('cream', 'dark', 'tinted'):   # amber uses the cream foreground layers (same ink and gradient)
    save(f'{S}/icon-composer/{m}-1-eyes.svg', MK.icon(m, G, bg=False, layers=('eyes',)))
    save(f'{S}/icon-composer/{m}-2-grin.svg', MK.icon(m, G, bg=False, layers=('grin',)))
for nm, m in IOS.items():
    s = save(f'{S}/small-{nm}.svg', MK.icon(m, GS))
    for px in (29, 40, 58, 80, 87, 120): png(s, px).convert('RGB').save(f'{P}/small/small-{nm}-{px}.png')

# ---------- Android adaptive ----------
fg = save(f'{S}/android/fg.svg', MK.icon('cream', G, bg=False, k=K_ANDROID))
fgd = save(f'{S}/android/fg-dark.svg', MK.icon('dark', G, bg=False, k=K_ANDROID))
bgs = {}
for m, nm in (('cream', 'bg'), ('amber', 'bg-amber'), ('dark', 'bg-dark')):
    bd, bgr = MK.bg_svg(m); bgs[nm] = save(f'{S}/android/{nm}.svg', wrap(bgr, bd))
mono = save(f'{S}/android/mono.svg', MK.icon('mono', G, bg=False, k=K_ANDROID))
for px in (432, 1024):
    for nm, s in (('fg', fg), ('mono', mono), ('fg-dark', fgd), *bgs.items()): png(s, px).save(f'{P}/android/{nm}-{px}.png')
SAFE = {nm: safe_zone_check(s, 1024) for nm, s in (('fg', fg), ('fg-dark', fgd), ('mono', mono))}
SAFE.update(k=K_ANDROID, mark_extent_px=round(EXT * K_ANDROID, 1), safe_radius_px=round(ANDROID_SAFE_R, 1))

# ---------- Splash / launch ----------
def splash_svg(mode):
    defs, eyes, grin = MK.parts(mode, G, pfx='s')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1152 1152" width="1152" height="1152"><defs>{defs}</defs>'
            f'<g transform="translate(576 576) scale({K_SPLASH}) translate(-512 -512)">{eyes}{grin}</g></svg>')
def outside(svg_str, n, r):
    im = png(svg_str, n); a = im.split()[-1].load(); out = tot = 0
    for y in range(0, n, 2):
        for x in range(0, n, 2):
            if a[x, y] > 20: tot += 1; out += math.hypot(x - n / 2, y - n / 2) > r
    return out / max(tot, 1)
for m, nm in (('cream', 'light'), ('dark', 'dark')):
    s = save(f'{S}/splash-android12-{nm}.svg', splash_svg(m)); png(s, 1152).save(f'{P}/splash-android12-{nm}-1152.png')
SAFE.update(splash_k=K_SPLASH, splash_outside_192dp=outside(splash_svg('cream'), 1152, 384), splash_extent_px=round(EXT * K_SPLASH, 1))
save(f'{S}/launch-mark.svg', MK.icon('cream', G, bg=False)); save(f'{S}/launch-mark-dark.svg', MK.icon('dark', G, bg=False))
REPORT['android'] = SAFE

# ---------- Motion ----------
def frame(an, f, px=1024):
    b = io.BytesIO(); export_png(an, b, f); b.seek(0); im = Image.open(b).convert('RGBA')
    return im if im.size[0] == px else im.resize((px, px), Image.LANCZOS)
def gif_from_lottie(an, path, px=480, hold_ms=1000, bg=None):
    """Each frame from python-lottie's own renderer, real 60fps timing (30/40/30 ms cadence on 2-frame steps)."""
    an.width = an.height = px; k = 100 * px / 1024
    for l in an.layers: l.transform.scale.value = V(k, k)
    if bg:
        bl = objects.ShapeLayer(); bl.add_shape(objects.Rect(V(512, 512), V(1024, 1024))); bl.add_shape(objects.Fill(MO_.col(bg)))
        bl.transform.scale.value = V(k, k); bl.in_point = 0; bl.out_point = an.out_point; an.add_layer(bl)
    frames = []
    for f in range(0, int(an.out_point) + 1, 2):
        b = io.BytesIO(); export_png(an, b, f); b.seek(0)
        frames.append(Image.open(b).convert('RGB').quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    dur = [(30, 40, 30)[i % 3] for i in range(len(frames))]; dur[-1] = hold_ms
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=dur, loop=0, disposal=1, optimize=False)
for nm, tm, bgflag in (('reveal', MO_.REVEAL, True), ('splash', MO_.SPLASH, False)):
    export_lottie(MO_.build(tm, 'cream', bg=bgflag, name=nm), f'{MO}/{nm}.json')
    export_lottie(MO_.build(tm, 'dark', bg=bgflag, name=nm + '-dark'), f'{MO}/{nm}-dark.json')
gif_from_lottie(parse_tgs(f'{MO}/reveal.json'), f'{MO}/reveal.gif')
gif_from_lottie(parse_tgs(f'{MO}/reveal-dark.json'), f'{MO}/reveal-dark.gif')
export_lottie(MO_.build(MO_.REVEAL, 'amber', bg=True, name='reveal-amber'), f'{MO}/reveal-amber.json')
gif_from_lottie(parse_tgs(f'{MO}/reveal-amber.json'), f'{MO}/reveal-amber.gif')
gif_from_lottie(parse_tgs(f'{MO}/splash.json'), f'{MO}/splash.gif', bg=T['paper50'], hold_ms=600)
save(f'{MO}/reveal.svg', MO_.css_svg('cream')); save(f'{MO}/reveal-dark.svg', MO_.css_svg('dark'))
save(f'{MO}/splash.svg', MO_.css_svg('cream', tm=MO_.SPLASH, cycle=1.6))
def mad(a, b, n=256):
    a = a.convert('RGB').resize((n, n), Image.LANCZOS); b = b.convert('RGB').resize((n, n), Image.LANCZOS)
    return sum(abs(p - q) for x, y in zip(a.getdata(), b.getdata()) for p, q in zip(x, y)) / (n * n * 3)
an = parse_tgs(f'{MO}/reveal.json')
REPORT['reveal_end_vs_static_mad'] = round(mad(frame(an, MO_.REVEAL['end']), png(MK.icon('cream', G), 1024)), 3)
an = parse_tgs(f'{MO}/reveal-dark.json')
REPORT['reveal_dark_end_vs_static_mad'] = round(mad(frame(an, MO_.REVEAL['end']), png(MK.icon('dark', G), 1024)), 3)
an = parse_tgs(f'{MO}/reveal-amber.json')
REPORT['reveal_amber_end_vs_static_mad'] = round(mad(frame(an, MO_.REVEAL['end']), png(MK.icon('amber', G), 1024)), 3)
REPORT['motion_ms'] = {k: [round(f * 1000 / 60) for f in v] if isinstance(v, tuple) else round(v * 1000 / 60)
                       for k, v in MO_.REVEAL.items()}
REPORT['splash_ms'] = round(MO_.SPLASH['end'] * 1000 / 60)
# blink audit: frames around the cut, to look at (no frame may show the open eye and the check together)
an = parse_tgs(f'{MO}/reveal.json'); b0 = MO_.REVEAL['blink'][0]
strip = Image.new('RGB', (12 * 170, 190), T['paper50'])
for i, f in enumerate(range(b0 - 1, b0 + 23, 2)):
    t = squircle(frame(an, f).resize((160, 160), Image.LANCZOS)); strip.paste(t, (i * 170 + 5, 5), t)
    ImageDraw.Draw(strip).text((i * 170 + 50, 168), f'{f} f', font=font(14), fill=T['paper700'])
strip.save(f'{CK}/blink-frames.png')

# ---------- Lockups (mono wordmark + wordmark/src/lockup.py, both imported at build time) ----------
# r3 tile rule: never a tile on a page of its own colour. Cream page (#f6f4ef): the amber tile. Night page (#0e0d0b):
# the dark tile only if it separates from the page; it does not (#26241f -> #0e0d0b on #0e0d0b), so the tileless
# bone mark. Horizontal tile 2.0 xh / gap 0.8 xh; stacked 3.4 / 1.0. Tileless horizontal: mark stroke = letter stroke
# (0.16 xh, lockup.py's rule); tileless stacked: the mark at its size inside the 3.4 xh tile (stroke 0.27 xh).
LOCK = {}
def _cr(a, b):
    def L(h):
        h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        v = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    la, lb = L(a), L(b); return (max(la, lb) + .05) / (min(la, lb) + .05)
PAGE = dict(cream=T['paper50'], night=T['night0'])
REPORT['lockup_tile_vs_page'] = dict(amber_tile_top_on_cream=round(_cr(T['amber200'], PAGE['cream']), 2),
                                     dark_tile_top_on_night=round(_cr(T['night100'], PAGE['night']), 2),
                                     dark_tile_bottom_on_night=round(_cr(T['night0'], PAGE['night']), 2))
if MK.WORDMARK_OK:
    sys.path.insert(0, '/home/user/logo2/wordmark/src')
    import lockup as LU
    def tile_icon(mode, pfx):
        def f(x, y, size):
            k = size / 1024; defs, eyes, grin = MK.parts(mode, G, pfx=pfx)
            bd, bgr = MK.bg_svg(mode, pfx=pfx)
            return (f'<defs>{defs}{bd}<clipPath id="{pfx}c"><rect width="1024" height="1024" rx="{1024*IOS_CORNER:.1f}"/></clipPath></defs>'
                    f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})"><g clip-path="url(#{pfx}c)">{bgr}</g>{eyes}{grin}</g>')
        return f
    def bare_icon(mode, pfx):
        def f(x, y, size):
            k = size / 1024; defs, eyes, grin = MK.parts(mode, G, pfx=pfx)
            return f'<defs>{defs}</defs><g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})">{eyes}{grin}</g>'
        return f
    def doc(body, w, h, bg, pad):
        W, H = w + 2 * pad, h + 2 * pad
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.2f} {H:.2f}" width="{W:.0f}" height="{H:.0f}">'
                f'<title>soloyolo</title><rect width="{W:.2f}" height="{H:.2f}" fill="{bg}"/><g transform="translate({pad:.2f} {pad:.2f})">{body}</g></svg>')
    bb = REPORT['master']['bbox']; XH = 120
    STACK_STROKE = G['sw'] * LU.LETTER_STROKE * 1024 / (G['sw'] * 3.4)   # the mark as drawn in a 3.4 xh tile
    for ground, ink in (('cream', T['paper900']), ('night', '#f6f4ef')):
        for kind in ('horizontal', 'stacked'):
            fn = LU.horizontal if kind == 'horizontal' else LU.stacked
            pfx = f'L{kind[0]}{ground[0]}'
            if ground == 'cream':      # amber tile on the cream page
                kw = dict(tile_ratio=2.0, gap_ratio=0.8) if kind == 'horizontal' else dict(tile_ratio=3.4, gap_ratio=1.0)
                variants = ((f'{kind}-cream', dict(icon=tile_icon('amber', pfx), **kw)),
                            (f'{kind}-cream-no-tile', dict(icon=bare_icon('cream', pfx + 'n'), mark_bbox=bb,
                                                           mark_stroke=G['sw'] if kind == 'horizontal' else STACK_STROKE)))
            else:                      # tileless bone mark on the night page
                variants = ((f'{kind}-night', dict(icon=bare_icon('dark', pfx), mark_bbox=bb,
                                                   mark_stroke=G['sw'] if kind == 'horizontal' else STACK_STROKE)),)
            for key, kw in variants:
                body, w, h = fn('mono', XH, ink, **kw)
                s = save(f'{LK}/{key}.svg', doc(body, w, h, PAGE[ground], XH)); LOCK[key] = s
                Image.open(io.BytesIO(__import__('cairosvg').svg2png(bytestring=s.encode()))).convert('RGB').save(f'{LK}/{key}.png')
else:
    print('lockups skipped: wordmark import failed twice')

# ---------- Contrast at 40 px: every element against the ground under it (set rule >= 1.8:1) ----------
def _lum(p):
    v = [c / 255 for c in p[:3]]; v = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
def element_contrast(mode, n=40, bins=6):
    full = png(MK.icon(mode, G), n).convert('RGB').load()
    bd, bgr = MK.bg_svg(mode); ground = png(wrap(bgr, bd), n).convert('RGB').load(); out = {}
    for layer in ('eyes', 'grin'):
        a = png(MK.icon(mode, G, bg=False, layers=(layer,)), n).split()[-1].load()
        px = [(x, y) for y in range(n) for x in range(n) if a[x, y] > 200]
        x0 = min(p[0] for p in px); x1 = max(p[0] for p in px) + 1; worst = 99; worst_bin = None
        for i in range(bins):
            sel = [p for p in px if x0 + (x1 - x0) * i / bins <= p[0] < x0 + (x1 - x0) * (i + 1) / bins]
            if not sel: continue
            lf = sum(_lum(full[p]) for p in sel) / len(sel); lg_ = sum(_lum(ground[p]) for p in sel) / len(sel)
            c = (max(lf, lg_) + .05) / (min(lf, lg_) + .05)
            if c < worst: worst, worst_bin = c, i
        out[layer] = dict(min=round(worst, 2), at_bin=f'{worst_bin + 1}/{bins} from left')
    return out
REPORT['contrast_40px'] = {m: element_contrast(m) for m in ('cream', 'amber', 'dark')}

# ---------- Home-screen check (simple PIL mock with neighbour tiles, after the reviewer's) ----------
def neighbour(kind, n):
    """Generic stand-ins for neighbour apps (shapes and colours only)."""
    im = Image.new('RGBA', (n, n)); d = ImageDraw.Draw(im); u = n / 60
    bgc = dict(msg='#34c759', mail='#1a8cff', cal='#ffffff', mailw='#ffffff', note='#ffffff', amz='#ffffff', music='#191414',
               pin='#ff7f1e', slack='#4a154b', black='#000000', grey='#8e8e93', figma='#1e1e1e')[kind]
    d.rectangle([0, 0, n, n], fill=bgc)
    if kind in ('msg',): d.ellipse([12*u, 14*u, 48*u, 42*u], fill='white'); d.polygon([(16*u, 46*u), (20*u, 36*u), (28*u, 40*u)], fill='white')
    if kind == 'mail': d.rectangle([13*u, 19*u, 47*u, 41*u], outline='white', width=max(1, int(4*u))); d.line([(13*u, 19*u), (30*u, 32*u), (47*u, 19*u)], fill='white', width=max(1, int(4*u)))
    if kind == 'cal': d.text((n/2, 15*u), 'WED', font=font(max(5, int(8*u)), True), fill='#ff3b30', anchor='mm'); d.text((n/2, 36*u), '16', font=font(max(8, int(22*u)), True), fill='black', anchor='mm')
    if kind == 'mailw': d.rectangle([14*u, 20*u, 46*u, 40*u], outline='#ea4335', width=max(1, int(4*u))); d.line([(14*u, 20*u), (30*u, 31*u), (46*u, 20*u)], fill='#ea4335', width=max(1, int(4*u)))
    if kind == 'note': d.rectangle([0, 0, n, 12*u], fill='#ffd60a'); [d.line([(10*u, y*u), (50*u, y*u)], fill='#c7c7cc', width=max(1, int(1.5*u))) for y in (24, 32, 40)]
    if kind == 'amz': d.text((n/2, 26*u), 'a', font=font(max(8, int(26*u)), True), fill='#232f3e', anchor='mm'); d.arc([16*u, 22*u, 44*u, 46*u], 30, 150, fill='#ff9900', width=max(1, int(3*u)))
    if kind == 'music': d.ellipse([10*u, 10*u, 50*u, 50*u], fill='#1ed760'); [d.arc([18*u, (18+i*7)*u, 42*u, (40+i*7)*u], 200, 340, fill='#191414', width=max(1, int(3*u))) for i in range(3)]
    if kind == 'pin': d.ellipse([20*u, 12*u, 40*u, 32*u], fill='white'); d.polygon([(21*u, 26*u), (39*u, 26*u), (30*u, 46*u)], fill='white')
    if kind == 'slack': [d.rectangle([x*u, 14*u, (x+5)*u, 46*u], fill='#ecb22e') for x in (22, 33)]; [d.rectangle([14*u, y*u, 46*u, (y+5)*u], fill='#36c5f0') for y in (22, 33)]
    if kind == 'black': d.text((n/2, n/2), 'Go', font=font(max(8, int(20*u)), True), fill='white', anchor='mm')
    if kind == 'grey': d.ellipse([12*u, 12*u, 48*u, 48*u], fill='#3a3a3c'); d.ellipse([22*u, 22*u, 38*u, 38*u], fill='#8e8e93')
    if kind == 'figma': [d.ellipse([22*u, y*u, 38*u, (y+12)*u], fill=c) for y, c in ((10, '#f24e1e'), (24, '#a259ff'), (38, '#0acf83'))]
    return squircle(im)

def homescreen(ours, dark, scale, path, label):
    """ours: svg string of our icon. 4 x 4 grid, our icon at row 3 col 4 with the white 'a'-with-smile tile below it."""
    s = scale; W, H = 375 * s, 560 * s
    top = (34, 120, 200) if not dark else (28, 26, 32); bot = (150, 190, 250) if not dark else (8, 8, 12)
    wp = Image.new('RGB', (1, 256)); [wp.putpixel((0, i), tuple(int(top[c] + (bot[c] - top[c]) * i / 255) for c in range(3))) for i in range(256)]
    if not dark: wp = Image.new('RGB', (1, 256)); [wp.putpixel((0, i), tuple(int(a + (b - a) * i / 255) for a, b in zip((206, 226, 214), (168, 196, 250)))) for i in range(256)]
    im = wp.resize((W, H)).convert('RGBA'); d = ImageDraw.Draw(im)
    d.text((32 * s, 18 * s), '9:41', font=font(15 * s, True), fill='black' if not dark else 'white')
    grid = [['msg', 'mail', 'cal', 'note'], ['music', 'pin', 'slack', 'black'], ['mailw', 'grey', 'figma', 'OURS'], ['msg', 'note', 'mail', 'amz']]
    names = dict(msg='Messages', mail='Mail', cal='Calendar', note='Notes', music='Music', pin='Maps', slack='Slack', black='Go',
                 mailw='Mail 2', grey='Settings', figma='Figma', amz='Shop', OURS='soloyolo')
    if dark: names.update(cal='Calendar')
    n = 60 * s
    for r, row in enumerate(grid):
        for c, k in enumerate(row):
            x = int((27 + c * 87) * s); y = int((60 + r * 100) * s)
            t = squircle(png(ours, n)) if k == 'OURS' else neighbour(k, n)
            if dark and k != 'OURS':
                t = Image.blend(t.convert('RGBA'), Image.new('RGBA', t.size, (0, 0, 0, 255)), 0.15); t.putalpha(neighbour(k, n).split()[-1])
            im.alpha_composite(t, (x, y))
            d.text((x + n / 2, y + n + 7 * s), names[k], font=font(int(11 * s)), fill='white', anchor='mm')
    d.text((W / 2, H - 22 * s), label, font=font(int(10 * s)), fill='white', anchor='mm')
    im.convert('RGB').save(path); return im
HS = {}
for scale in (1, 3):
    for nm, mode, dark in (('light-cream', 'cream', False), ('light-amber', 'amber', False), ('dark', 'dark', True)):
        HS[(nm, scale)] = homescreen(MK.icon(mode, G), dark, scale, f'{CK}/homescreen-{nm}-{scale}x.png', f'wink r3, {nm}, {scale}x')

# ---------- Sheet ----------
def tile(svg_str, n): return squircle(png(svg_str, 1024).resize((n, n), Image.LANCZOS))
def comp(a, b): o = a.copy(); o.alpha_composite(b); return o
sh = Image.new('RGB', (1720, 1000), T['paper50']); d = ImageDraw.Draw(sh)
d.text((48, 30), 'Wink, round 3', font=font(40, True), fill=T['paper900'])
d.text((48, 84), 'Left eye: the wordmark o, opened (counter 43% of its width). Right eye: a check of the same height, "got it". Mouth: the promise underline, level.', font=font(19), fill=T['paper700'])
lab = lambda t, xx, yy, f=16: d.text((xx, yy), t, font=font(f), fill=T['paper700'])
x = 48; y = 130
for nm, l in (('light-cream', 'iOS light, cream (default)'), ('light-amber', 'iOS light, amber'), ('dark', 'iOS dark'), ('tinted', 'iOS tinted')):
    t = tile(MK.icon(IOS[nm], G), 228); sh.paste(t, (x, y), t); lab(l, x, y + 236); x += 250
A = comp(png(bgs['bg'], 1024), png(fg, 1024)); AC = android_preview(A).resize((190, 190), Image.LANCZOS)
th = lambda s: s.replace('#ffffff', '#3a2b10')
AT = android_preview(comp(png(wrap('<rect width="1024" height="1024" fill="#fbf1dc"/>'), 1024), png(th(mono), 1024))).resize((190, 190), Image.LANCZOS)
ADK = android_preview(comp(png(bgs['bg-dark'], 1024), png(fgd, 1024)), 'squircle').resize((190, 190), Image.LANCZOS)
for im, l in ((AC, 'Android'), (ADK, 'Android dark'), (AT, 'Android themed')):
    sh.paste(im, (x, y + 38), im); lab(l, x, y + 236); x += 214
# size ladder (cream and night; amber is in the last row)
y2 = 450; x = 48; d.text((x, y2 - 40), '60 / 40 / 29 pt, 1x and @2x (<=40 pt: small cut)', font=font(17, True), fill=T['paper900'])
for m in ('cream', 'dark'):
    xx = x; yb = y2 + 120
    for px in (60, 40, 29):
        g = G if px > 40 else GS; t = squircle(png(MK.icon(m, g), px)); sh.paste(t, (xx, yb - px), t); xx += px + 16
    xx += 18
    for px in (120, 80, 58):
        g = G if px > 80 else GS; t = squircle(png(MK.icon(m, g), px)); sh.paste(t, (xx, yb - px), t); xx += px + 14
    y2 += 140
# motion strip
an = parse_tgs(f'{MO}/reveal.json'); x = 690; y3 = 450
d.text((x, y3 - 40), 'Reveal 1.6 s: two o\'s open, the right one closes to a line, the line folds (250 ms) into the check, the underline draws', font=font(15, True), fill=T['paper900'])
for f in (12, 31, 34, 38, 42, 47, 62, 96):
    t = squircle(frame(an, f).resize((118, 118), Image.LANCZOS)); sh.paste(t, (x, y3), t); lab(f'{int(round(f * 1000 / 60))} ms', x + 30, y3 + 124, 14); x += 128
R_ = REPORT['master']
d.text((690, y3 + 160), f"ink: o {R_['o']}  check {R_['tick']} ({R_['tick_over_o']:.2f}x)  mouth {R_['grin']}  |  cover {R_['cover']*100:.1f}%  |  bbox {R_['w']}x{R_['h']}, centre {R_['bbox_c']}, ink centroid {R_['centroid']}", font=font(14), fill=T['paper500'])
C4 = REPORT['contrast_40px']
d.text((690, y3 + 204), f"contrast at 40 px, weakest sixth of each element: cream eyes {C4['cream']['eyes']['min']} mouth {C4['cream']['grin']['min']}  |  amber eyes {C4['amber']['eyes']['min']} mouth {C4['amber']['grin']['min']}  |  dark eyes {C4['dark']['eyes']['min']} mouth {C4['dark']['grin']['min']}", font=font(14), fill=T['paper500'])
d.text((690, y3 + 182), f"Android fg extent {SAFE['mark_extent_px']} of 312.9 (overflow {SAFE['fg']:.3f}); splash extent {SAFE['splash_extent_px']} of 384; reveal end vs static MAD {REPORT['reveal_end_vs_static_mad']}", font=font(14), fill=T['paper500'])
d.text((-999, -999), f"Android fg safe-zone overflow {SAFE['fg']:.3f} (mono {SAFE['mono']:.3f}); splash outside 192dp {SAFE['splash_outside_192dp']:.3f}; reveal end vs static MAD {REPORT['reveal_end_vs_static_mad']}", font=font(14), fill=T['paper500'])
# row 3: grounds, lockups, home-screen crop
y4 = 780; d.text((48, y4 - 34), 'Both grounds; lockups (amber tile on cream 2.0 xh / gap 0.8, stacked 3.4 / 1.0; tileless bone mark on night); 1x home-screen crop', font=font(17, True), fill=T['paper900'])
x = 48
for m in ('cream', 'amber'):
    t = squircle(png(MK.icon(m, G), 120)); sh.paste(t, (x, y4), t); t = squircle(png(MK.icon(m, G), 60)); sh.paste(t, (x + 30, y4 + 132), t); x += 136
x += 10
def lk(key): return Image.open(io.BytesIO(__import__('cairosvg').svg2png(bytestring=LOCK[key].encode()))).convert('RGB')
if LOCK:
    for key in ('horizontal-cream', 'horizontal-night'):
        im = lk(key); w = 360; im = im.resize((w, int(im.size[1] * w / im.size[0])), Image.LANCZOS); sh.paste(im, (x, y4)); x += w + 14
    for key in ('stacked-cream', 'stacked-night'):
        im = lk(key); h = 196; im = im.resize((int(im.size[0] * h / im.size[1]), h), Image.LANCZOS); sh.paste(im, (x, y4)); x += im.size[0] + 14
else:
    lab('lockups skipped: wordmark import failed', x, y4 + 40); x += 600
hs = HS[(DEFAULT, 1)]; crop = hs.crop((27 + 87 * 2 - 12, 60 + 100 * 2 - 10, 375, 60 + 100 * 4 - 14))
sh.paste(crop.convert('RGB'), (x + 6, y4)); lab('1x', x + 6, y4 + crop.size[1] + 4, 13)
sh.save(f'{ROOT}/sheet.png')

# ---------- Hero: 1600 x 900 on #f6f4ef; default iOS icon and dark icon at 360 px, the horizontal lockup under them ----------
hero = Image.new('RGB', (1600, 900), '#f6f4ef')
# the hero page is #f6f4ef, the cream tile's own top colour, so the tile rule puts the amber icon here (see NOTES)
for i, m in enumerate(('amber', 'dark')):
    t = squircle(png(MK.icon(m, G), 1440).resize((360, 360), Image.LANCZOS)); hero.paste(t, (800 - 360 - 40 + i * 440, 150), t)
if LOCK:
    s_ = LOCK['horizontal-cream']; W0 = float(s_.split('viewBox="0 0 ')[1].split(' ')[0])
    lw = 560; im = Image.open(io.BytesIO(__import__('cairosvg').svg2png(bytestring=s_.encode(), output_width=int(lw * 1.3)))).convert('RGB')
    im = im.resize((lw, int(im.size[1] * lw / im.size[0])), Image.LANCZOS); hero.paste(im, (800 - lw // 2, 610 - im.size[1] // 2 + 60))
hero.save(f'{ROOT}/hero.png')

json.dump(REPORT, open(f'{ROOT}/check/report.json', 'w'), indent=1, default=str)
json.dump(SAFE, open(f'{P}/android/safe_zone.json', 'w'), indent=1)
if __name__ == '__main__':
    print(json.dumps(REPORT, indent=1, default=str))
