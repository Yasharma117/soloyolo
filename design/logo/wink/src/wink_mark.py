"""Wink r3 mark geometry (1024 grid). Every part is a stroke of one weight, round caps.
Left eye: the wordmark's o (same stroke, same centreline aspect, imported from wordmark/src/mono.py at build time).
Right eye: a check, sized by height: its ink box is the o's plus a small optical overshoot, vertex on the o's bottom line.
Mouth: the promise underline, level and symmetric: straight, with an 18 px lift at each end (no arc, no smirk)."""
import sys, math, io
sys.path.insert(0, '/home/user/logo2/kit'); from kit import *
sys.path.insert(0, '/home/user/logo2/wordmark')
def _import_wordmark():
    import importlib, time
    for attempt in (0, 1):                         # the wordmark is revised in parallel: retry once after a minute
        try:
            return importlib.import_module('wordmark'), importlib.import_module('mono')
        except Exception as e:                     # noqa
            print('wordmark import failed:', e, '(retrying in 60 s)' if attempt == 0 else '(giving up)')
            if attempt == 0: time.sleep(60)
    return None, None
WM, MONO = _import_wordmark()                      # wordmark.py puts wordmark/src (mono.py) on sys.path
WORDMARK_OK = WM is not None

# ---- the wordmark's o, in its own units (x-height 500, stroke MONO.SW). Fallback = values read on 2026-12-16.
O_RX = MONO.P['o_rx'] if MONO else 222.0                          # centreline half-width
O_RY = (MONO.XH / 2 + MONO.OV - MONO.H) if MONO else 219.0        # centreline half-height
O_ASPECT = O_RX / O_RY                                            # 222/219: the o is a hair wider than tall
O_SW = 80.0  # pinned to the icon stroke standard (wordmark moved to 0.17 x-height in round 3)

def ink_of(svg_body, n=1024):
    im = png(wrap(svg_body), n); a = im.split()[-1]
    return sum(a.getdata()) / 255 * (1024 / n) ** 2

def bbox_of(svg_body, n=1024):
    im = png(wrap(svg_body), n); return im.split()[-1].point(lambda v: 255 if v > 20 else 0).getbbox()

def centroid_of(svg_body, n=256):
    im = png(wrap(svg_body), n); a = im.split()[-1].load(); sx = sy = t = 0
    for y in range(n):
        for x in range(n):
            v = a[x, y]
            if v: sx += x * v; sy += y * v; t += v
    k = 1024 / n; return (sx / t + .5) * k, (sy / t + .5) * k

# ---------------------------------------------------------------- parts
def ring_svg(cx, cy, ry, sw, col, cls=''):
    rx = ry * O_ASPECT
    return f'<ellipse{cls} cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="none" stroke="{col}" stroke-width="{sw}"/>'

def tick_pts(vx, vy, L, ratio, a_s, a_l):
    """vertex (vx,vy); long arm length L at a_l deg above horizontal to the right; short arm ratio*L at a_s deg up-left."""
    Ls = ratio * L
    p0 = (vx - Ls * math.cos(math.radians(a_s)), vy - Ls * math.sin(math.radians(a_s)))
    p2 = (vx + L * math.cos(math.radians(a_l)), vy - L * math.sin(math.radians(a_l)))
    return p0, (vx, vy), p2

def d_tick(p): return 'M{:.2f} {:.2f} L{:.2f} {:.2f} L{:.2f} {:.2f}'.format(*p[0], *p[1], *p[2])

def path_svg(d, col, sw, cls=''):
    return (f'<path{cls} d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round"/>')

def grin_segs(x0, x1, y, lift, run, kind='tray'):
    """Centreline of the mouth as cubic segments [(p0,c1,c2,p3), ...].
    tray: straight, both ends lift by `lift` over `run` px (level + symmetric). pen: only the right end lifts.
    sag: one shallow symmetric arc with sagitta `lift` (for comparison)."""
    if kind == 'sag':
        k = 4 / 3 * lift
        return [((x0, y - lift), (x0 + (x1 - x0) * .28, y + k * .75 - lift * .0), (x1 - (x1 - x0) * .28, y + k * .75), (x1, y - lift))]
    segs = []
    if kind == 'tray':
        segs.append(((x0, y - lift), (x0 + run * .30, y - lift * .25), (x0 + run * .62, y), (x0 + run, y)))
        a = x0 + run
    else:
        a = x0
    b = x1 - run
    segs.append(((a, y), (a + (b - a) / 3, y), (a + 2 * (b - a) / 3, y), (b, y)))
    segs.append(((b, y), (x1 - run * .62, y), (x1 - run * .30, y - lift * .25), (x1, y - lift)))
    return segs

def d_segs(segs):
    s = 'M{:.2f} {:.2f}'.format(*segs[0][0])
    for _, c1, c2, p3 in segs: s += ' C{:.2f} {:.2f} {:.2f} {:.2f} {:.2f} {:.2f}'.format(*c1, *c2, *p3)
    return s

def seg_len(segs, n=60):
    L = 0
    for p0, c1, c2, p3 in segs:
        prev = p0
        for i in range(1, n + 1):
            t = i / n; u = 1 - t
            q = tuple(u**3*p0[j] + 3*u*u*t*c1[j] + 3*u*t*t*c2[j] + t**3*p3[j] for j in (0, 1))
            L += math.hypot(q[0] - prev[0], q[1] - prev[1]); prev = q
    return L

# ---------------------------------------------------------------- the solved face (r3)
def solve(R=94, sw=80, ratio=0.42, a_s=44, a_l=60, gap=64, check_dh=8, mouth_gap=96, mouth=600, grin='tray',
          lift=18, run=120, center=True, **_):
    """r3 geometry. R = the o's centreline half-height (half-width = R * O_ASPECT, the wordmark o's aspect).
    The check is sized by HEIGHT, not ink: its ink box is the o's ink box plus check_dh (split top/bottom, an optical
    overshoot for the pointed vertex and the cap), vertex centred on the o's bottom line. gap = horizontal clearance
    between the o's ink and the check's short-arm cap. mouth_gap = clear space from the eye row's ink bottom to the top
    of the mouth's level run. mouth = outer width of the mouth (caps included). center=True moves the mark so the mean
    of its ink-bbox centre and ink centroid is (512, 512)."""
    h = sw / 2; rx = R * O_ASPECT
    o_w = 2 * (rx + h); o_h = 2 * (R + h)
    t_h = o_h + check_dh
    L = (t_h - sw) / math.sin(math.radians(a_l))
    p = tick_pts(0, 0, L, ratio, a_s, a_l)
    tx0 = min(q[0] for q in p) - h; tx1 = max(q[0] for q in p) + h; t_w = tx1 - tx0
    row = o_w + gap + t_w
    ox = 512 - row / 2 + o_w / 2
    vy = R + h + check_dh / 2 - h                     # vertex: ink bottom = o ink bottom + check_dh/2
    t_off_x = 512 + row / 2 - tx1
    tick = tuple((q[0] + t_off_x, q[1] + vy) for q in p)
    gy = R + h + mouth_gap + h + lift * 0             # centreline of the mouth's level run
    segs = grin_segs(512 - mouth / 2 + h, 512 + mouth / 2 - h, gy, lift, run, grin)
    g = dict(sw=sw, ring=(ox, 0.0, R), tick=tick, grin=segs, L=L, gap=gap, row=row, o_w=o_w, o_h=o_h, t_h=t_h, t_w=t_w,
             counter_w=2 * rx - sw, counter_h=2 * R - sw)
    top = min(-o_h / 2, tick[2][1] - h); bot = max(gy + h, o_h / 2, tick[1][1] + h)
    g = move(g, 0, 512 - (top + bot) / 2)
    if center:
        for _ in range(2):
            m = measure(g); ax = (m['bbox_c'][0] + m['centroid'][0]) / 2; ay = (m['bbox_c'][1] + m['centroid'][1]) / 2
            g = move(g, 512 - ax, 512 - ay)
    return g

def move(g, dx, dy):
    g = dict(g)
    cx, cy, ry = g['ring']; g['ring'] = (cx + dx, cy + dy, ry)
    g['tick'] = tuple((x + dx, y + dy) for x, y in g['tick'])
    g['grin'] = [tuple((x + dx, y + dy) for x, y in s) for s in g['grin']]
    return g

def scale_about(g, k, cx=512, cy=512, sw=None):
    """uniform scale of the geometry about (cx,cy); stroke set separately (for the small cut)."""
    f = lambda x, y: (cx + (x - cx) * k, cy + (y - cy) * k)
    g = dict(g); x, y, ry = g['ring']; g['ring'] = (*f(x, y), ry * k)
    g['tick'] = tuple(f(*q) for q in g['tick']); g['grin'] = [tuple(f(*q) for q in s) for s in g['grin']]
    if sw: g['sw'] = sw
    return g

def parts_body(g, eye_col, grin_stroke, cls=False):
    k = lambda n: f' class="{n}"' if cls else ''
    cx, cy, ry = g['ring']; sw = g['sw']
    eyes = ring_svg(cx, cy, ry, sw, eye_col, k('eyeL')) + path_svg(d_tick(g['tick']), eye_col, sw, k('tick'))
    return eyes + path_svg(d_segs(g['grin']), grin_stroke, sw, k('grin'))

# ---------------------------------------------------------------- palettes (set standard)
PAL = {
    'cream':  dict(bg=('#f6f4ef', '#ebe4d6'), eye=T['paper900'], grin=(T['tangerine'], T['orchid'])),
    'amber':  dict(bg=(T['amber200'], T['amber400']), eye=T['paper900'], grin=(T['tangerine'], T['orchid'])),
    'dark':   dict(bg=(T['night100'], T['night0']), eye='#f6f4ef', grin=(T['sun'], T['lilac'])),
    'tinted': dict(bg=('#000000', '#000000'), eye='#ffffff', grin=('#a0a0a0', '#a0a0a0')),
    'mono':   dict(bg=None, eye='#ffffff', grin=('#ffffff', '#ffffff')),
}

def parts(mode, g, pfx='w', cls=False):
    """(defs, eyes_svg, grin_svg) without background."""
    p = PAL[mode]; a, b = p['grin']; x0 = g['grin'][0][0][0]; x1 = g['grin'][-1][3][0]
    defs = lgu(pfx + 'g', a, b, x0 - g['sw'] / 2, 0, x1 + g['sw'] / 2, 0) if a != b else ''
    gs = f'url(#{pfx}g)' if a != b else a
    body = parts_body(g, p['eye'], gs, cls)
    i = body.index('<path', body.index('<path') + 1)
    return defs, body[:i], body[i:]

def bg_svg(mode, pfx='w'):
    a, b = PAL[mode]['bg']
    if a == b: return '', f'<rect width="1024" height="1024" fill="{a}"/>'
    return lg(pfx + 'bg', a, b, 0, 0, 0, 1), f'<rect width="1024" height="1024" fill="url(#{pfx}bg)"/>'

def scaled(body, k, cx=512, cy=512):
    return body if k == 1 else f'<g transform="translate({cx} {cy}) scale({k}) translate(-512 -512)">{body}</g>'

def icon(mode, g, bg=True, k=1.0, layers=('eyes', 'grin'), pfx='w'):
    defs, eyes, grin = parts(mode, g, pfx)
    bd, bgr = bg_svg(mode, pfx) if bg and PAL[mode]['bg'] else ('', '')
    body = (eyes if 'eyes' in layers else '') + (grin if 'grin' in layers else '')
    return wrap(bgr + scaled(body, k), defs + bd)

def measure(g):
    """ink per part (px at 1024), cover, bbox, centroid."""
    cx, cy, ry = g['ring']; sw = g['sw']
    o = ink_of(ring_svg(cx, cy, ry, sw, '#000')); t = ink_of(path_svg(d_tick(g['tick']), '#000', sw))
    m = ink_of(path_svg(d_segs(g['grin']), '#000', sw))
    body = parts_body(g, '#000', '#000'); allink = ink_of(body)
    bb = bbox_of(body); c = centroid_of(body)
    return dict(o=round(o), tick=round(t), grin=round(m), tick_over_o=round(t / o, 3), cover=round(allink / 1024**2, 4),
                bbox=bb, w=bb[2] - bb[0], h=bb[3] - bb[1], bbox_c=((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2),
                centroid=(round(c[0], 1), round(c[1], 1)))

def extent(g, n=72):
    """max distance of any inked point from the centre (for Android safe zone)."""
    cx, cy, ry = g['ring']; h = g['sw'] / 2; rx = ry * O_ASPECT; d = 0
    for i in range(n):
        a = i / n * 2 * math.pi; d = max(d, math.hypot(cx + (rx + h) * math.cos(a) - 512, cy + (ry + h) * math.sin(a) - 512))
    for x, y in g['tick']: d = max(d, math.hypot(x - 512, y - 512) + h)
    for s in g['grin']:
        for x, y in (s[0], s[3]): d = max(d, math.hypot(x - 512, y - 512) + h)
    return d

# ---------------------------------------------------------------- the r3 master and the small cut
# chosen in explorations/r3 (variant D): o centreline ry 100 -> ink 283 x 280, counter 123 (43% of the eye's width);
# check 257 x 288 (ink box = o + 8), arms 45/62 deg, short:long 0.40; eye row 600 = the longest side; mouth 600 wide,
# lift 18 over 160 px. The mark is then moved so the mean of bbox centre and ink centroid is (512, 512).
MASTER_KW = dict(R=100, sw=80, gap=60, a_l=62, a_s=45, ratio=0.40, check_dh=8, mouth=600, mouth_gap=96, lift=18, run=160)
# <=40 pt: stroke 92 (2.6 px at 29 px), same proportions, counter 135 (42%), 3.8 px at 29 px
SMALL_KW = dict(R=112, sw=92, gap=66, a_l=62, a_s=45, ratio=0.40, check_dh=8, mouth=680, mouth_gap=100, lift=20, run=170)
_CACHE = {}
def master():
    if 'm' not in _CACHE: _CACHE['m'] = solve(**MASTER_KW)
    return _CACHE['m']
def small():
    if 's' not in _CACHE: _CACHE['s'] = solve(**SMALL_KW)
    return _CACHE['s']
