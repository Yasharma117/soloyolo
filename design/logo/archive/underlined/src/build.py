"""Underlined you (soloyolo), round 3: regenerates every deliverable in this concept folder. Deterministic, self-contained.
    python3 src/build.py            # everything
    python3 src/build.py --no-gif   # skip the slow GIF renders
You (a solid orb) rest on your word (the app's promise underline). The line gives under your weight; it starts with a
round pen-down and ends in a tapered pen flick. Round-1 / round-2 outputs are kept in r1/ and r2/."""
import sys, os, math, json, io, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, HERE)
from kit import *
from mark3 import *
import homescreen as hs

# ---------------------------------------------------------------- the mark (1024 grid; tuned in explorations/r3)
# Breaks the 600 longest-side standard on purpose: at 600 the mark was only 350 tall and read as a dot over a dash at
# 29 px. Now ~700 x 436, stroke 96 (2.7 px at 29), orb 340, a 28-unit moat (0.29 stroke) between orb and line.
MASTER = dict(x0=208, x1=828, y0=590, w=96, w_end=70, taper=0.38, r=170, sink=0, moat=28, ocx=511, dip=70, half=300,
              lift=50, xl=600, lp=2.4, xs=300, drop0=0)
# hinted cut for <= 40 px: wider moat (1.1 px at 29) and a blunter flick so neither closes up nor vanishes
SMALL = dict(MASTER, moat=40, w_end=80, r=164)
GROUNDS = ('cream', 'amber')
S, PNGD, M, CHK, LK = (f'{ROOT}/{d}' for d in ('svg', 'png', 'motion', 'check', 'lockups'))
PAGE_CREAM, PAGE_NIGHT = T['paper50'], T['night0']

P_MASTER = place(MASTER); P_SMALL = place(SMALL)

def sch_for(mode):
    return dict(light_cream=scheme('cream'), light_amber=scheme('amber'), dark=scheme('night'),
                clear=scheme('clear_night'), tinted=scheme('black'))[mode]

def icon(mode, small=False, size=1024, **kw):
    s, (dx, dy) = (SMALL, P_SMALL) if small else (MASTER, P_MASTER)
    return svg(s, sch_for(mode), dx=dx, dy=dy, size=size, **kw)

def far_radius(s, P):
    im = png(svg(s, dict(bg=None, orb='#000', line=('#000', '#000')), dx=P[0], dy=P[1]), 512); a = im.split()[-1].load()
    return max((math.hypot(x * 2 + 1 - 512, y * 2 + 1 - 512) for y in range(512) for x in range(512) if a[x, y] > 20), default=0)

def save(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w').write(text)

# ---------------------------------------------------------------- honest ground test (ROUND3: >= 1.8:1 at 40 px)
def _lum(c):
    c = [v / 255 for v in c[:3]]; c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def _cr(a, b):
    a, b = _lum(a), _lum(b); return (max(a, b) + 0.05) / (min(a, b) + 0.05)

def ground_test(mode, size=40):
    """Per element at `size` px (hinted cut): pixel-by-pixel contrast of the element's colour against the ground under it.
    Reports the median and the share of the element's pixels below 1.8:1."""
    sch = sch_for(mode); s, (dx, dy) = (SMALL, P_SMALL) if size <= 40 else (MASTER, P_MASTER)
    full = png(svg(s, sch, dx=dx, dy=dy), size).load()
    bg = png(svg(s, sch, parts=('bg',), dx=dx, dy=dy), size).load()
    out = {}
    for part in ('line', 'orb'):
        a = png(svg(s, dict(bg=None, orb='#000', line=('#000', '#000')), parts=(part,), dx=dx, dy=dy), size).split()[-1].load()
        crs = sorted(_cr(full[x, y], bg[x, y]) for y in range(size) for x in range(size) if a[x, y] > 200)
        if not crs: continue
        out[part] = dict(median=round(crs[len(crs) // 2], 2), worst=round(crs[0], 2), share_below_1_8=round(sum(c < 1.8 for c in crs) / len(crs), 2))
    out['pass'] = all(v['share_below_1_8'] <= 0.1 for v in out.values() if isinstance(v, dict))
    return out

# ---------------------------------------------------------------- static
def build_static():
    for d in (S, PNGD, f'{S}/icon-composer', f'{S}/small', f'{PNGD}/ladder'): os.makedirs(d, exist_ok=True)
    info = {}
    for mode in ('light_cream', 'light_amber', 'dark', 'clear', 'tinted'):
        name = 'ios-' + mode.replace('_', '-')
        sv = icon(mode); save(f'{S}/{name}.svg', sv); png(sv, 1024).save(f'{PNGD}/{name}_1024.png')
        if mode != 'clear': save(f'{S}/small/{name}_small.svg', icon(mode, small=True))
    # Icon Composer layers: background, the word, you (light and night colours)
    dx, dy = P_MASTER
    for g in ('cream', 'amber', 'night'):
        save(f'{S}/icon-composer/0_background_{g}.svg', svg(MASTER, scheme(g), parts=('bg',)))
    for g, tag in (('clear', 'light'), ('clear_night', 'night')):
        save(f'{S}/icon-composer/1_underline_{tag}.svg', svg(MASTER, scheme(g), parts=('line',), dx=dx, dy=dy))
        save(f'{S}/icon-composer/2_orb_{tag}.svg', svg(MASTER, scheme(g), parts=('orb',), dx=dx, dy=dy))
    for g in GROUNDS:
        for sz in (180, 120, 87, 80, 60, 58, 48, 40, 29):
            png(icon(f'light_{g}', small=sz <= 40), sz).save(f'{PNGD}/ladder/ios-light-{g}_{sz}.png')
    for sz in (60, 40, 29):
        png(icon('dark', small=sz <= 40), sz).save(f'{PNGD}/ladder/ios-dark_{sz}.png')
        png(icon('tinted', small=sz <= 40), sz).save(f'{PNGD}/ladder/ios-tinted_{sz}.png')
    m = metrics(MASTER, *P_MASTER); info['master'] = m
    info['end_angle_deg'] = round(end_angle(MASTER), 1)
    info['stroke_px_at_29'] = round(MASTER['w'] * 29 / 1024, 2); info['moat_px_at_29'] = dict(master=round(MASTER['moat'] * 29 / 1024, 2), small=round(SMALL['moat'] * 29 / 1024, 2))
    # Android adaptive: farthest ink at r 288 of 312.9 (ROUND3: 280-295)
    far = far_radius(MASTER, P_MASTER); ka = 288 / far
    fg = svg(MASTER, scheme('clear'), parts=('line', 'orb'), dx=dx, dy=dy, k=ka)
    mono = svg(MASTER, MONO, parts=('line', 'orb'), dx=dx, dy=dy, k=ka)
    bg = svg(MASTER, scheme('cream'), parts=('bg',))
    save(f'{S}/android_foreground.svg', fg); save(f'{S}/android_background.svg', bg); save(f'{S}/android_monochrome.svg', mono)
    for sz in (432, 1024):
        png(fg, sz).save(f'{PNGD}/android_foreground_{sz}.png'); png(bg, sz).save(f'{PNGD}/android_background_{sz}.png')
        png(mono, sz).save(f'{PNGD}/android_monochrome_{sz}.png')
    info['android'] = dict(scale=round(ka, 3), far_r=round(far * ka, 1), stroke=round(MASTER['w'] * ka, 1),
                           safe_fg=safe_zone_check(fg), safe_mono=safe_zone_check(mono))
    # Android 12 splash: 1152 canvas, farthest ink at 336 of the 384 circle (ROUND3: <= 345)
    ks = 336 * 1024 / 1152 / far
    sp = svg(MASTER, scheme('clear'), parts=('line', 'orb'), dx=dx, dy=dy, k=ks)
    save(f'{S}/android12_splash.svg', sp.replace('width="1024" height="1024"', 'width="1152" height="1152"'))
    png(sp, 1152).save(f'{PNGD}/android12_splash_1152.png')
    info['splash_far_px_at_1152'] = round(far * ks * 1152 / 1024, 1)
    # iOS / Expo launch mark: mark only, transparent, tight viewBox
    bb = m['bbox']; pad = 8; vw, vh = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    vb = f'{bb[0]-pad} {bb[1]-pad} {vw} {vh}'
    for g, nm in (('clear', 'launch_mark'), ('clear_night', 'launch_mark_night')):
        save(f'{S}/{nm}.svg', svg(MASTER, scheme(g), parts=('line', 'orb'), dx=dx, dy=dy, vb=vb)
             .replace('width="1024" height="1024"', f'width="{vw}" height="{vh}"'))
    info['far_radius'] = round(far, 1)
    info['ground_test_40px'] = {g: ground_test(f'light_{g}') for g in GROUNDS}
    info['ground_test_40px']['dark'] = ground_test('dark')
    return info

# ---------------------------------------------------------------- motion model (shared by Lottie and CSS)
def ease_out(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def ease_in(t): t = min(max(t, 0), 1); return t * t
def settle(t): return 1 + 0.2 * math.exp(-4 * t) * math.cos(2.5 * math.pi * t)    # 1.2 -> ~0.95 -> 1 (exactly 1 at t=1)

def orb_y(k):
    """Orb centre while it rides the line (touching the unloaded line at k=0)."""
    s = MASTER; return line_y(s, s['ocx'], k) - s['w'] / 2 - s['r'] + s['sink'] * max(0.0, k)

TIMING = dict(reveal=dict(N=90, DRAW=24, FALL0=16, LAND=40, GIVE=5, SETTLE=84),     # 1.5 s
              splash=dict(N=50, DRAW=16, FALL0=0, LAND=22, GIVE=5, SETTLE=48))      # 0.83 s

def timeline(kind, dy):
    """Per frame (60 fps): (trim 0..1, dip_k, orb_cy in mark space). The orb falls in from above the tile at full
    opacity (no fade, no ghost), touches the unloaded line, and the line reaches its deepest give 80 ms (5 frames) later."""
    t = TIMING[kind]; N = t['N']; top = -MASTER['r'] - 24 - dy     # fully above the tile's top edge
    rest0 = orb_y(0.0); out = []
    for f in range(N + 1):
        tr = ease_out(f / t['DRAW'])
        if f <= t['FALL0']: out.append((tr, 0.0, top)); continue
        if f <= t['LAND']: out.append((tr, 0.0, top + (rest0 - top) * ease_in((f - t['FALL0']) / (t['LAND'] - t['FALL0'])))); continue
        if f <= t['LAND'] + t['GIVE']:
            k = 1.2 * ease_out((f - t['LAND']) / t['GIVE']); out.append((tr, k, orb_y(k))); continue
        if f < t['SETTLE']:
            k = settle((f - t['LAND'] - t['GIVE']) / (t['SETTLE'] - t['LAND'] - t['GIVE'])); out.append((tr, k, orb_y(k))); continue
        out.append((1.0, 1.0, orb_y(1.0)))
    return out

# ---------------------------------------------------------------- Lottie
def hexc(h):
    from lottie import Color
    return Color(int(h[1:3], 16) / 255, int(h[3:5], 16) / 255, int(h[5:7], 16) / 255)

def bez_closed(poly):
    from lottie import NVector
    from lottie.objects.bezier import Bezier
    b = Bezier(); n = len(poly)
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        tx, ty = (p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6
        b.add_point(NVector(round(p1[0], 2), round(p1[1], 2)), NVector(-tx, -ty), NVector(tx, ty))
    b.close(); return b

def build_lottie(kind, ground='cream'):
    from lottie import objects, NVector
    from lottie.objects.properties import GradientColors
    sch = scheme(ground); s = MASTER; dx, dy = P_MASTER
    states = timeline(kind, dy); N = len(states) - 1
    an = objects.Animation(N, 60); an.width = an.height = 1024; an.name = f'soloyolo underlined {kind} {ground}'
    an.in_point = 0; an.out_point = N + 1        # op is exclusive: frame N (the static mark) must be shown
    def grad(shape, a, b, p0, p1):
        shape.colors = GradientColors([(0, hexc(a)), (1, hexc(b))]); shape.start_point.value = NVector(*p0); shape.end_point.value = NVector(*p1)
    bl = objects.ShapeLayer(); bl.name = 'ground'; bl.in_point = 0; bl.out_point = N + 1
    g = bl.add_shape(objects.Group()); r_ = g.add_shape(objects.Rect()); r_.position.value = NVector(512, 512); r_.size.value = NVector(1024, 1024)
    grad(g.add_shape(objects.GradientFill()), sch['bg'][0], sch['bg'][1], (0, 0), (0, 1024))
    layer = objects.ShapeLayer(); layer.name = 'mark'; layer.in_point = 0; layer.out_point = N + 1
    layer.transform.position.value = NVector(dx, dy); layer.transform.anchor_point.value = NVector(0, 0)
    an.add_layer(layer); an.add_layer(bl)          # add_layer puts later layers below
    # you (top), then the moat (a disc in the ground's own gradient, in layer space so it lines up with the ground), then the word
    go = layer.add_shape(objects.Group()); go.name = 'you'
    eo = go.add_shape(objects.Ellipse()); eo.size.value = NVector(2 * s['r'], 2 * s['r'])
    go.add_shape(objects.Fill(hexc(sch['orb'])))
    gm = layer.add_shape(objects.Group()); gm.name = 'moat'
    em = gm.add_shape(objects.Ellipse()); q = s['r'] + s['moat']; em.size.value = NVector(2 * q, 2 * q)
    grad(gm.add_shape(objects.GradientFill()), sch['bg'][0], sch['bg'][1], (0, -dy), (0, 1024 - dy))
    gl = layer.add_shape(objects.Group()); gl.name = 'word'
    pl = gl.add_shape(objects.Path()); pl.name = 'underline'
    lx0, lx1 = line_extent(s)
    grad(gl.add_shape(objects.GradientFill()), sch['line'][0], sch['line'][1], (lx0, 0), (lx1, 0))
    shapes = [tuple(tuple(round(c, 2) for c in p) for p in outline(s, k, tr)) for tr, k, _ in states]
    pos = [(s['ocx'], round(cy, 2)) for _, _, cy in states]
    def emit(vals, add):
        for f, v in enumerate(vals):
            if f in (0, N) or v != vals[f - 1] or v != vals[f + 1]: add(f, v)
    t = TIMING[kind]; keep = set(range(0, N + 1, 2)) | {t['DRAW'], t['LAND'], t['LAND'] + t['GIVE'], t['SETTLE'], N}
    emit(shapes, lambda f, v: pl.shape.add_keyframe(f, bez_closed(v)) if f in keep else None)   # every 2nd frame: linear in between
    emit(pos, lambda f, v: (eo.position.add_keyframe(f, NVector(*v)), em.position.add_keyframe(f, NVector(*v))))
    return an

def round_json(path):
    def r(o):
        if isinstance(o, float): return round(o, 2)
        if isinstance(o, list): return [r(x) for x in o]
        if isinstance(o, dict): return {k: r(v) for k, v in o.items()}
        return o
    d = json.load(open(path)); json.dump(r(d), open(path, 'w'), separators=(',', ':'))

def lottie_frames(an, size):
    from lottie.exporters.svg import export_svg
    ims = []
    for f in range(int(an.in_point), int(an.out_point)):
        buf = io.BytesIO(); export_svg(an, buf, f, pretty=False)
        ims.append(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=buf.getvalue(), output_width=size, output_height=size))).convert('RGB'))
    return ims

def write_gif(frames, path, hold_ms=1000):
    pick = frames[::2] if (len(frames) - 1) % 2 == 0 else frames[::2] + [frames[-1]]
    out = [im.convert('P', palette=Image.ADAPTIVE, colors=255) for im in pick]
    dur = [30 if i % 3 else 40 for i in range(len(out))]; dur[-1] = hold_ms
    out[0].save(path, save_all=True, append_images=out[1:], duration=dur, loop=0, optimize=False, disposal=1)

# ---------------------------------------------------------------- CSS-animated SVG
def reveal_css_svg(ground):
    """Self-contained loop (reveal + equal hold). Static attributes are the final frame, so prefers-reduced-motion (and any
    renderer without CSS animation) shows the finished mark. The line's draw and give use CSS `d: path()` (Chromium, Firefox);
    Safari keeps the final line and still plays the drop. In this file the moat is a ground-gradient disc that moves with the
    orb (shown only from contact on, so its gradient offset never shows against the open ground)."""
    s = MASTER; sch = scheme(ground); dx, dy = P_MASTER
    st = timeline('reveal', dy); N = len(st) - 1; T_ALL = 2 * N / 60
    pc = lambda f: f'{f / 60 / T_ALL * 100:.2f}%'
    cx, cy = orb_centre(s); t = TIMING['reveal']
    frames = sorted(set(list(range(0, t['DRAW'] + 1, 2)) + list(range(t['LAND'], t['SETTLE'] + 1, 2)) + [t['DRAW'], t['SETTLE']]))
    word_kf = ''.join(f'{pc(f)}{{d:path("{closed_d(outline(s, st[f][1], st[f][0]))}")}}' for f in frames) + f'100%{{d:path("{closed_d(outline(s))}")}}'
    you_frames = [t['FALL0']] + list(range(t['FALL0'] + 2, t['LAND'], 2)) + list(range(t['LAND'], t['SETTLE'] + 1, 2)) + [t['SETTLE']]
    you_kf = f'0%{{transform:translateY({st[0][2] - cy:.1f}px)}}' + ''.join(f'{pc(f)}{{transform:translateY({st[f][2] - cy:.1f}px)}}' for f in sorted(set(you_frames))) + '100%{transform:none}'
    moat_kf = f'0%,{pc(t["LAND"] - 1)}{{opacity:0}}{pc(t["LAND"])},100%{{opacity:1}}'
    css = (f'@media (prefers-reduced-motion: no-preference){{'
           f'#word{{animation:word {T_ALL:.2f}s linear infinite both}}@keyframes word{{{word_kf}}}'
           f'#you,#moat{{animation:drop {T_ALL:.2f}s linear infinite both}}@keyframes drop{{{you_kf}}}'
           f'#moat{{animation:drop {T_ALL:.2f}s linear infinite both,moat {T_ALL:.2f}s step-end infinite both}}@keyframes moat{{{moat_kf}}}}}')
    q = s['r'] + s['moat']
    poly = outline(s); lx0, lx1 = line_extent(s)
    defs = (lg('bg', sch['bg'][0], sch['bg'][1], 0, 0, 0, 1) + lgu('line', sch['line'][0], sch['line'][1], lx0, 0, lx1, 0)
            + lgu('moatg', sch['bg'][0], sch['bg'][1], 0, -dy, 0, 1024 - dy))
    body = (f'<style>{css}</style><rect width="1024" height="1024" fill="url(#bg)"/><g transform="translate({dx:.2f} {dy:.2f})">'
            f'<path id="word" d="{closed_d(poly)}" fill="url(#line)"/>'
            f'<circle id="moat" cx="{cx:.1f}" cy="{cy:.1f}" r="{q:.1f}" fill="url(#moatg)"/>'
            f'<circle id="you" cx="{cx:.1f}" cy="{cy:.1f}" r="{s["r"]:.1f}" fill="{sch["orb"]}"/></g>')
    return wrap(body, defs, 1024)

def build_motion(default_ground, gifs=True):
    os.makedirs(M, exist_ok=True)
    from lottie.exporters.core import export_lottie
    from lottie import objects
    res = {}
    jobs = [('reveal', default_ground, 'reveal'), ('splash', default_ground, 'splash'), ('reveal', 'night', 'reveal-night')]
    if default_ground == 'amber': jobs.append(('reveal', 'amber', 'reveal-amber'))
    for kind, ground, name in jobs:
        an = build_lottie(kind, ground); export_lottie(an, f'{M}/{name}.json'); round_json(f'{M}/{name}.json')
        res[name] = dict(frames=int(an.out_point), seconds=round(an.out_point / 60, 3), kb=round(os.path.getsize(f'{M}/{name}.json') / 1024, 1))
        if gifs:
            an2 = objects.Animation.load(json.load(open(f'{M}/{name}.json')))     # render from the saved file
            fr = lottie_frames(an2, 480); write_gif(fr, f'{M}/{name}.gif')
            if name == 'reveal':
                for i in (6, 24, 32, 40, 45, 90): fr[i].save(f'{M}/reveal_f{i:03d}.png')
            static = png(icon({'cream': 'light_cream', 'amber': 'light_amber', 'night': 'dark'}[ground]), 480).convert('RGB')
            diff = [abs(a - b) for a, b in zip(fr[-1].tobytes(), static.tobytes())]
            res[name]['final_vs_static'] = dict(max=max(diff), mean=round(sum(diff) / len(diff), 3))
    save(f'{M}/reveal.svg', reveal_css_svg(default_ground))
    return res

# ---------------------------------------------------------------- home-screen check
def build_check():
    os.makedirs(CHK, exist_ok=True); out = {}
    for name, mode, dark in (('light-cream', 'light_cream', False), ('light-amber', 'light_amber', False), ('dark', 'dark', True)):
        for sc in (1, 3):
            im = hs.mock([('soloyolo', png(icon(mode, small=sc == 1), 60 * sc))], scale=sc, dark=dark)
            p = f'{CHK}/homescreen-{name}-{sc}x.png'; im.save(p); out[f'{name}-{sc}x'] = p
    return out

# ---------------------------------------------------------------- lockups
def wordmark_mod():
    sys.path.insert(0, '/home/user/logo2/wordmark'); sys.path.insert(0, '/home/user/logo2/wordmark/src')
    for attempt in (0, 1):
        try:
            import importlib, wordmark, lockup
            importlib.reload(wordmark); importlib.reload(lockup)
            return lockup
        except Exception as e:
            print('wordmark import failed:', e)
            if attempt == 0: time.sleep(60)
    return None

def tile_icon(mode, pid):
    """lockup icon callable: the full app tile (rounded) at x, y, size."""
    inner = icon(mode, pid=pid).split('>', 1)[1].rsplit('</svg>', 1)[0]
    def f(x, y, size):
        r = 1024 * IOS_CORNER
        return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">'
                f'<clipPath id="{pid}clip"><rect width="1024" height="1024" rx="{r:.1f}"/></clipPath>'
                f'<g clip-path="url(#{pid}clip)">{inner}</g></svg>')
    return f

def mark_icon(ground, pid):
    """lockup icon callable: the mark alone (no tile), drawn into the 1024 square at x, y, size."""
    dx, dy = P_MASTER
    inner = svg(MASTER, scheme(ground), parts=('line', 'orb'), dx=dx, dy=dy, pid=pid).split('>', 1)[1].rsplit('</svg>', 1)[0]
    return lambda x, y, size: f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">{inner}</svg>'

def build_lockups():
    lk = wordmark_mod()
    if lk is None: return 'skipped: wordmark import failed twice'
    os.makedirs(LK, exist_ok=True); xh = 100; res = {}
    bb = metrics(MASTER, *P_MASTER)['bbox']
    # ROUND3 tile rule: never a tile on a page of its own colour. Cream page -> the amber tile. Night page -> the dark tile
    # only if it separates from the page (it does not: its bottom stop IS the page colour), else the tileless mark.
    night_tile_sep = min(_cr(tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)), tuple(int(PAGE_NIGHT[i:i + 2], 16) for i in (1, 3, 5))) for c in NIGHT)
    jobs = [('cream', PAGE_CREAM, INK, 'tile', 'light_amber', ''), ('cream', PAGE_CREAM, INK, 'mark', 'cream', '-tileless'),
            ('night', PAGE_NIGHT, BONE, 'tile' if night_tile_sep >= 1.2 else 'mark', 'dark' if night_tile_sep >= 1.2 else 'night', '')]
    for page_name, page, ink, how, mode, suffix in jobs:
        for kind in ('horizontal', 'stacked'):
            pid = f'{kind[0]}{page_name[0]}{how[0]}_'
            fn = lk.horizontal if kind == 'horizontal' else lk.stacked
            if how == 'tile':
                kw = dict(icon=tile_icon(mode, pid), **(dict(tile_ratio=2.0, gap_ratio=0.8) if kind == 'horizontal' else dict(tile_ratio=3.4, gap_ratio=1.0)))
            else:
                kw = dict(icon=mark_icon(mode, pid), mark_stroke=MASTER['w'], mark_bbox=tuple(bb),
                          gap_ratio=0.8 if kind == 'horizontal' else 1.0)
            body, w, h = fn('mono', xh, ink, **kw)
            pad = xh * 1.0
            W_, H_ = w + 2 * pad, h + 2 * pad
            doc = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W_:.2f} {H_:.2f}" width="{W_:.0f}" height="{H_:.0f}">'
                   f'<title>soloyolo</title><rect width="100%" height="100%" fill="{page}"/>'
                   f'<g transform="translate({pad:.2f} {pad:.2f})">{body}</g></svg>')
            name = f'lockup-{kind}-{page_name}{suffix}'
            save(f'{LK}/{name}.svg', doc)
            Image.open(io.BytesIO(cairosvg.svg2png(bytestring=doc.encode(), output_width=int(W_ * 2)))).save(f'{LK}/{name}.png')
            res[name] = dict(size=(round(W_), round(H_)), how=how)
    res['night_tile_vs_page_contrast'] = round(night_tile_sep, 2)
    return res

# ---------------------------------------------------------------- sheet + hero
def build_sheet(info, mo, default_ground):
    W_, H_ = 1720, 1060; sh = Image.new('RGB', (W_, H_), T['paper50']); d = ImageDraw.Draw(sh)
    def paste(im, x, y): im = im.convert('RGBA'); sh.paste(im, (x, y), im)
    def label(t, x, y, c=T['paper700'], sz=16, b=False): d.text((x, y), t, fill=c, font=font(sz, b))
    dmode = f'light_{default_ground}'
    label('Underlined you', 56, 36, T['paper900'], 44, True)
    label('You, on your word: the line gives under your weight; round pen-down, tapered pen-lift flick.', 56, 94, sz=20)
    y = 140; x = 56
    for mode, lab in ((dmode, f'iOS light, {default_ground} (default)'), ('dark', 'iOS dark'), ('tinted', 'iOS tinted')):
        paste(squircle(png(icon(mode), 280)), x, y); label(lab, x, y + 288); x += 310
    comp = png(open(f'{S}/android_background.svg').read(), 420); comp.alpha_composite(png(open(f'{S}/android_foreground.svg').read(), 420))
    paste(android_preview(comp), x + 6, y); label('Android, circle mask', x + 6, y + 288)
    them = Image.new('RGBA', (420, 420), T['marigold50']); m = png(open(f'{S}/android_monochrome.svg').read(), 420)
    col = Image.new('RGBA', (420, 420), T['marigold900']); col.putalpha(m.split()[-1]); them.alpha_composite(col)
    paste(android_preview(them), x + 316, y); label('Android, themed', x + 316, y + 288)
    y2 = 470
    label('Ladder: 180 / 60 master, 40 / 29 hinted cut (moat 40), one colour spec', 56, y2, T['paper900'], 17, True)
    xx = 56
    for g in GROUNDS:
        for sz in (180, 60, 40, 29):
            im = squircle(Image.open(f'{PNGD}/ladder/ios-light-{g}_{sz}.png').convert('RGBA')); paste(im, xx, y2 + 30 + (180 - sz)); xx += sz + 16
        xx += 18
    for sz in (60, 40, 29):
        im = squircle(Image.open(f'{PNGD}/ladder/ios-dark_{sz}.png').convert('RGBA')); paste(im, xx, y2 + 30 + (180 - sz)); xx += sz + 16
    label(f'Reveal {mo.get("reveal", {}).get("seconds", "?")} s: draw, fall, land, give (+80 ms), settle', 1010, y2, T['paper900'], 17, True)
    fx = 1010
    for i in (6, 24, 32, 40, 45, 90):
        fp = f'{M}/reveal_f{i:03d}.png'
        if os.path.exists(fp):
            im = squircle(Image.open(fp).convert('RGBA').resize((104, 104), Image.LANCZOS)); paste(im, fx, y2 + 106)
            label(f'{i / 60:.2f} s', fx + 30, y2 + 216, T['paper500'], 13)
        fx += 114
    y3 = 740
    label('Both grounds', 56, y3, T['paper900'], 17, True)
    paste(squircle(png(icon('light_cream'), 130)), 56, y3 + 30); paste(squircle(png(icon('light_amber'), 130)), 200, y3 + 30)
    label('cream' + (' (default)' if default_ground == 'cream' else ''), 56, y3 + 166, sz=14)
    label('amber' + (' (default)' if default_ground == 'amber' else ''), 200, y3 + 166, sz=14)
    label('Lockups (mono wordmark; amber tile on cream, tileless on night)', 370, y3, T['paper900'], 17, True)
    def lk_img(nm, w=None, h=None):
        p = f'{LK}/{nm}.png'
        if not os.path.exists(p): return None
        im = Image.open(p).convert('RGBA'); k = (w / im.size[0]) if w else (h / im.size[1])
        return im.resize((int(im.size[0] * k), int(im.size[1] * k)), Image.LANCZOS)
    for i, nm in enumerate(('lockup-horizontal-cream', 'lockup-horizontal-night')):
        im = lk_img(nm, w=300)
        if im: paste(im, 370, y3 + 34 + i * 112)
    lx = 686
    for nm in ('lockup-stacked-cream', 'lockup-stacked-night'):
        im = lk_img(nm, h=150)
        if im: paste(im, lx, y3 + 34); lx += im.size[0] + 12
    label('Home screen at 1x (shown 2x)', 1130, y3, T['paper900'], 17, True)
    hs1 = Image.open(f'{CHK}/homescreen-light-{default_ground}-1x.png'); c = hs1.crop((124, 118, 394, 224))
    c = c.resize((c.size[0] * 2, c.size[1] * 2), Image.NEAREST); paste(c, 1130, y3 + 34)
    am = info['master']
    label(f"master: {am['w']} x {am['h']} of 1024, ink {am['cover']*100:.1f}%, optical centre {am['optical']}, stroke 96 -> 70 flick at "
          f"{info['end_angle_deg']} deg, orb {2*MASTER['r']}, moat {MASTER['moat']}; Android far r {info['android']['far_r']} / 312.9", 56, H_ - 40, T['paper500'], 14)
    sh.save(f'{ROOT}/sheet.png')

def build_hero(default_ground):
    W_, H_ = 1600, 900; im = Image.new('RGBA', (W_, H_), T['paper50'])
    a = squircle(png(icon(f'light_{default_ground}'), 360)); b = squircle(png(icon('dark'), 360))
    gap = 80; x0 = (W_ - 2 * 360 - gap) // 2; y0 = 120
    # presentation only (not in the icon art): a soft contact shadow, because the cream tile's top stop is the page colour
    from PIL import ImageFilter
    sh = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for x in (x0, x0 + 360 + gap): sd.rounded_rectangle([x + 6, y0 + 16, x + 354, y0 + 372], radius=int(360 * IOS_CORNER), fill=(22, 21, 15, 34))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    im.alpha_composite(a, (x0, y0)); im.alpha_composite(b, (x0 + 360 + gap, y0))
    lp = f'{LK}/lockup-horizontal-cream.svg'
    if os.path.exists(lp):
        doc = open(lp).read()
        lw = 560; lk = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=doc.encode(), output_width=lw))).convert('RGBA')
        im.alpha_composite(lk, ((W_ - lk.size[0]) // 2, y0 + 360 + 70))
    im.convert('RGB').save(f'{ROOT}/hero.png')

if __name__ == '__main__':
    for d in (S, PNGD, M, CHK, LK): shutil.rmtree(d, ignore_errors=True)   # no stale files from earlier builds
    info = build_static(); print('static', json.dumps(info, default=str))
    gt = info['ground_test_40px']
    # ROUND3: amber is the set default unless the mark fails on amber even after fixing; then keep cream.
    default_ground = 'amber' if gt['amber']['pass'] else 'cream'
    info['default_ground'] = default_ground
    bg = svg(MASTER, scheme(default_ground), parts=('bg',))
    save(f'{S}/android_background.svg', bg)
    for sz in (432, 1024): png(bg, sz).save(f'{PNGD}/android_background_{sz}.png')
    chk = build_check(); print('check', chk)
    lk = build_lockups(); print('lockups', lk)
    mo = build_motion(default_ground, gifs='--no-gif' not in sys.argv); print('motion', mo)
    build_sheet(info, mo, default_ground); build_hero(default_ground)
    json.dump(dict(static=info, motion=mo, lockups=lk), open(f'{ROOT}/src/last_build.json', 'w'), indent=1, default=str)
