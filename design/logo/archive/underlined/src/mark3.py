"""Round-3 geometry for 'Underlined you': a pen underline (round pen-down cap, tapered pen-lift flick) that gives under
a solid orb. The line is a FILLED outline built here (so the flick can taper 96 -> 70); the same outline is keyed in the
Lottie and in the CSS SVG, so the end frame equals the static icon. The orb is separated from the line by a
ground-coloured moat (knock-out) >= 0.25 stroke. Everything is in 1024 units."""
import math, sys
sys.path.insert(0, '/home/user/logo2/kit')
from kit import *

INK, BONE = T['paper900'], '#f6f4ef'
CREAM = ('#f6f4ef', '#ebe4d6')                     # set review: one cream for icons and lockups
AMBER, NIGHT = (T['amber200'], T['amber400']), (T['night100'], T['night0'])
LINE_LIGHT = (T['tangerine'], T['orchid'])          # the promise, on light grounds
LINE_NIGHT = (T['sun'], T['lilac'])                 # the promise, on night
ORB_LIGHT, ORB_NIGHT = T['tangerine'], T['sun']      # solid orb (ROUND3 colour rule)

def bump(u):
    return 0.5 + 0.5 * math.cos(math.pi * u) if abs(u) < 1 else 0.0

def centerline(s, dip_k=1.0, n=240):
    pts = []
    for k in range(n):
        t = k / (n - 1); x = s['x0'] + (s['x1'] - s['x0']) * t
        y = s['y0'] + s['dip'] * dip_k * bump((x - s['ocx']) / s['half'])
        if x > s['xl']:
            v = (x - s['xl']) / (s['x1'] - s['xl']); y -= s['lift'] * v ** s['lp']
        if x < s['xs']:   # pen-down end sits a touch low, so the stroke starts on the baseline of a word, not mid-air
            v = (s['xs'] - x) / (s['xs'] - s['x0']); y += s['drop0'] * v ** 2
        pts.append((x, y))
    return pts

def line_y(s, x, dip_k=1.0):
    c = centerline(s, dip_k, n=600)
    for i in range(len(c) - 1):
        if c[i][0] <= x <= c[i + 1][0]:
            t = (x - c[i][0]) / (c[i + 1][0] - c[i][0]); return c[i][1] + (c[i + 1][1] - c[i][1]) * t
    return c[-1][1]

def orb_centre(s, dip_k=1.0):
    """Orb rests on the line at ocx; `sink` > 0 presses its bottom into the line's top surface."""
    return s['ocx'], line_y(s, s['ocx'], dip_k) - s['w'] / 2 - s['r'] + s['sink'] * max(0.0, dip_k)

def end_angle(s):
    c = centerline(s, n=600); (xa, ya), (xb, yb) = c[-6], c[-1]
    return math.degrees(math.atan2(ya - yb, xb - xa))

# ------------------------------------------------------------------ the tapered outline
M_SIDE, M_CAP = 30, 7      # fixed vertex count (Lottie path keyframes need it constant)

def _resample(pts, L_to, m):
    """m points evenly spaced by arc length from 0 to L_to along pts."""
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + math.dist(pts[i - 1], pts[i]))
    out, j = [], 0
    for k in range(m):
        d = L_to * k / (m - 1)
        while j < len(acc) - 2 and acc[j + 1] < d: j += 1
        seg = acc[j + 1] - acc[j] or 1e-9; t = min(1, max(0, (d - acc[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t, d))
    return out, acc[-1]

def half_width(s, d, L):
    """Uniform w/2, then a smooth taper to w_end/2 over the last `taper` of the full length (the pen lifting)."""
    t0 = L * (1 - s['taper'])
    if d <= t0: return s['w'] / 2
    u = (d - t0) / (L - t0); u = u * u * (3 - 2 * u)
    return (s['w'] + (s['w_end'] - s['w']) * u) / 2

def outline(s, dip_k=1.0, trim=1.0):
    """Closed polygon of the line drawn up to `trim` (0..1 of its length). Constant vertex count."""
    c = centerline(s, dip_k)
    full_L = sum(math.dist(c[i - 1], c[i]) for i in range(1, len(c)))
    Ld = max(1e-3, full_L * trim)
    P, _ = _resample(c, Ld, M_SIDE)
    grow = min(1.0, Ld / (s['w'] * 0.75))           # the pen lands: the dot grows over the first stroke-width
    L_, R_, hws = [], [], []
    for i, (x, y, d) in enumerate(P):
        a = P[max(0, i - 1)]; b = P[min(len(P) - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1e-9
        if n < 1e-6: tx, ty, n = 1, 0, 1
        nx, ny = -ty / n, tx / n
        hw = half_width(s, d, full_L) * grow; hws.append((hw, tx / n, ty / n))
        L_.append((x + nx * hw, y + ny * hw)); R_.append((x - nx * hw, y - ny * hw))
    def cap(cx, cy, hw, dx, dy, forward):
        # semicircle from the left side to the right side, bulging along (dx,dy) (forward) or against it
        pts = []
        base = math.atan2(dx, -dy)    # angle of the left normal (-dy, dx)
        for k in range(1, M_CAP + 1):
            th = base - math.pi * k / (M_CAP + 1) if forward else base + math.pi * k / (M_CAP + 1)
            pts.append((cx + hw * math.cos(th), cy + hw * math.sin(th)))
        return pts
    (xe, ye, _), (hwe, dxe, dye) = P[-1], hws[-1]
    (xs, ys, _), (hws0, dxs, dys) = P[0], hws[0]
    # left side forward, end cap, right side back, start cap
    poly = L_ + cap(xe, ye, hwe, dxe, dye, True) + R_[::-1]
    poly += [(xs + (px - xs), ys + (py - ys)) for px, py in cap(xs, ys, hws0, -dxs, -dys, True)]
    return poly

def closed_d(poly):
    """Closed Catmull-Rom through the polygon, as cubics."""
    n = len(poly); d = f'M{poly[0][0]:.1f} {poly[0][1]:.1f}'
    for i in range(n):
        p0, p1, p2, p3 = poly[i - 1], poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f'C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}'
    return d + 'Z'

def line_extent(s):
    xs = [p[0] for p in outline(s)]; return min(xs), max(xs)

# ------------------------------------------------------------------ colour schemes
def scheme(ground):
    """-> dict(bg=(a,b)|None, orb=colour, line=(a,b), moat=bool)"""
    night = ground in ('night', 'clear_night')
    bg = dict(cream=CREAM, amber=AMBER, night=NIGHT, clear=None, clear_night=None, black=('#000000', '#000000'))[ground]
    if ground == 'black':      # tinted: hero (you) 255, secondary (the word) 160
        return dict(bg=bg, orb='#ffffff', line=('#a0a0a0', '#a0a0a0'))
    return dict(bg=bg, orb=ORB_NIGHT if night else ORB_LIGHT, line=LINE_NIGHT if night else LINE_LIGHT)

MONO = dict(bg=None, orb=INK, line=(INK, INK))

def svg(s, sch, parts=('bg', 'line', 'orb'), dx=0, dy=0, size=1024, k=1.0, pid='', vb=None):
    """k: extra scale about (512,512) after placement (Android, splash). pid: id prefix for embedding.
    The moat is a real knock-out (even-odd clip around the orb), so it works on transparent art too."""
    I = lambda n: pid + n
    poly = outline(s); lx0 = min(p[0] for p in poly); lx1 = max(p[0] for p in poly)
    cx, cy = orb_centre(s); r = s['r']
    defs = ''
    if sch['bg'] and 'bg' in parts: defs += lg(I('bg'), sch['bg'][0], sch['bg'][1], 0, 0, 0, 1)
    if sch['line'][0] == sch['line'][1]: lf = sch['line'][0]
    else: defs += lgu(I('line'), sch['line'][0], sch['line'][1], lx0, 0, lx1, 0); lf = f'url(#{I("line")})'
    q = r + s['moat']
    defs += (f'<clipPath id="{I("moat")}" clipPathUnits="userSpaceOnUse"><path clip-rule="evenodd" '
             f'd="M-512 -512H1536V1536H-512Z M{cx - q:.1f} {cy:.1f}a{q:.1f} {q:.1f} 0 1 0 {2 * q:.1f} 0a{q:.1f} {q:.1f} 0 1 0 {-2 * q:.1f} 0Z"/></clipPath>')
    line_el = f'<path id="{I("word")}" d="{closed_d(poly)}" fill="{lf}" clip-path="url(#{I("moat")})"/>'
    orb_el = f'<circle id="{I("you")}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{sch["orb"]}"/>'
    b = (line_el if 'line' in parts else '') + (orb_el if 'orb' in parts else '')
    tf = f'translate({dx:.2f} {dy:.2f})'
    if k != 1.0: tf = f'translate(512 512) scale({k:.4f}) translate(-512 -512) ' + tf
    body = (f'<rect width="1024" height="1024" fill="url(#{I("bg")})"/>' if sch['bg'] and 'bg' in parts else '') + f'<g transform="{tf}">{b}</g>'
    out = wrap(body, defs, size)
    if vb: out = out.replace('viewBox="0 0 1024 1024"', f'viewBox="{vb}"')
    return out

def metrics(s, dx=0, dy=0):
    """Ink cover, bbox, area centroid and optical centre (mean of bbox centre and centroid), on the 1024 grid."""
    im = png(svg(s, dict(bg=None, orb='#000000', line=('#000000', '#000000')), dx=dx, dy=dy), 1024)
    a = im.split()[-1]; bb = a.point(lambda v: 255 if v > 127 else 0).getbbox()
    px = a.load(); tot = sx = sy = 0
    for y in range(bb[1], bb[3], 2):
        for x in range(bb[0], bb[2], 2):
            v = px[x, y]
            if v: tot += v; sx += v * x; sy += v * y
    gx, gy = sx / tot, sy / tot; cover = tot * 4 / 255 / 1024 ** 2
    bx, by = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    return dict(cover=round(cover, 4), bbox=bb, w=bb[2] - bb[0], h=bb[3] - bb[1], centroid=(round(gx, 1), round(gy, 1)),
                bbox_c=(bx, by), optical=(round((bx + gx) / 2, 1), round((by + gy) / 2, 1)))

def place(s):
    """Translation that puts the optical centre on (512, 512)."""
    m = metrics(s); ox, oy = m['optical']; return 512 - ox, 512 - oy
