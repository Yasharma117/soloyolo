"""Round-2 geometry for 'Underlined you': a uniform-weight promise underline (round caps) that gives under an orb.
Everything is in 1024 units. The line is a stroked centreline; the orb is a circle. No scaling at placement, so the
stroke stays exactly `w` on the 1024 grid; placement only translates."""
import math, sys
sys.path.insert(0, '/home/user/logo2/kit')
from kit import *

INK, BONE = T['paper900'], '#f6f4ef'
CREAM, AMBER, NIGHT = (T['creamA'], T['creamB']), (T['amber200'], T['amber400']), (T['night100'], T['night0'])
LINE_LIGHT = (T['tangerine'], T['orchid'])      # cream and amber
LINE_NIGHT = (T['sun'], T['lilac'])
ORB_SUN = (T['sun'], T['tangerine'])            # 135 deg

def bump(u):
    return 0.5 + 0.5 * math.cos(math.pi * u) if abs(u) < 1 else 0.0

def centerline(s, dip_k=1.0, lift_k=1.0, n=64):
    pts = []
    for k in range(n):
        t = k / (n - 1); x = s['x0'] + (s['x1'] - s['x0']) * t
        y = s['y0'] + s['dip'] * dip_k * bump((x - s['ocx']) / s['half'])
        if x > s['xl']:
            v = (x - s['xl']) / (s['x1'] - s['xl']); y -= s['lift'] * lift_k * v ** s.get('lp', 2.2)
        pts.append((x, y))
    return pts

def line_y(s, x, dip_k=1.0):
    c = centerline(s, dip_k, n=400)
    for i in range(len(c) - 1):
        if c[i][0] <= x <= c[i + 1][0]:
            t = (x - c[i][0]) / (c[i + 1][0] - c[i][0]); return c[i][1] + (c[i + 1][1] - c[i][1]) * t
    return c[-1][1]

def orb_centre(s, dip_k=1.0):
    """Orb rests on the line at ocx and sinks `sink` units into it (bottom below the line's top surface)."""
    return s['ocx'], line_y(s, s['ocx'], dip_k) - s['w'] / 2 - s['r'] + s['sink']

def path_d(pts, close=False):
    """Catmull-Rom through the points, as cubic beziers (smooth, small)."""
    P = [pts[0]] + pts + [pts[-1]]; d = f'M{pts[0][0]:.1f} {pts[0][1]:.1f}'
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f'C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}'
    return d

def coarse(s, dip_k=1.0, lift_k=1.0, n=13):
    return centerline(s, dip_k, lift_k, n)

# ------------------------------------------------------------------ colour schemes
NPTS = 17   # centreline points; the static SVG and the Lottie use the same Catmull-Rom curve, so the end frame matches

def scheme(name, ground):
    """-> dict(bg=(a,b)|None, orb=(a,b) or single colour, line=(a,b))"""
    night = ground in ('night', 'clear_night')
    line = LINE_NIGHT if night else LINE_LIGHT
    bg = dict(cream=CREAM, amber=AMBER, night=NIGHT, clear=None, clear_night=None, black=('#000000', '#000000'))[ground]
    if name == 'sun':
        orb = ORB_SUN
    elif name == 'ink':
        orb = BONE if night else INK
    elif name == 'two':   # two-tone palette orb, deep end down: tangerine -> orchid at 135 deg
        orb = (T['tangerine'], T['orchid'])
    elif name == 'tinted':   # hero (you) 255, secondary (the word) 160, on black
        orb, line = '#ffffff', ('#a0a0a0', '#a0a0a0')
    elif name == 'mono':
        orb, line = INK, (INK, INK)
    else:
        raise ValueError(name)
    return dict(bg=bg, orb=orb, line=line)

def svg(s, sch, parts=('bg', 'line', 'orb'), dx=0, dy=0, size=1024, dip_k=1.0, k=1.0, gap=0, pid='', vb=None):
    """k: extra scale about (512,512) after placement (Android, splash). gap: knock the line out around the orb
    (single-colour art only, where orb and line would fuse). pid: id prefix, for embedding several in one file."""
    w = s['w']; I = lambda n: pid + n
    pts = coarse(s, dip_k, n=NPTS)
    cx, cy = orb_centre(s, dip_k); r = s['r']
    lx0, lx1 = s['x0'] - w / 2, s['x1'] + w / 2
    defs = ''
    if sch['bg'] and 'bg' in parts: defs += lg(I('bg'), sch['bg'][0], sch['bg'][1], 0, 0, 0, 1)
    if sch['line'][0] == sch['line'][1]: lf = sch['line'][0]
    else: defs += lgu(I('line'), sch['line'][0], sch['line'][1], lx0, 0, lx1, 0); lf = f'url(#{I("line")})'
    if isinstance(sch['orb'], tuple):
        q = r / math.sqrt(2); defs += lgu(I('orb'), sch['orb'][0], sch['orb'][1], cx - q, cy - q, cx + q, cy + q); of = f'url(#{I("orb")})'
    else:
        of = sch['orb']
    mask = ''
    if gap:   # even-odd clip: everything except a disc r+gap around the orb (cairosvg ignores luminance masks here)
        q = r + gap
        defs += (f'<clipPath id="{I("gap")}" clipPathUnits="userSpaceOnUse"><path clip-rule="evenodd" fill-rule="evenodd" '
                 f'd="M-512 -512H1536V1536H-512Z M{cx - q:.1f} {cy:.1f}a{q:.1f} {q:.1f} 0 1 0 {2 * q:.1f} 0a{q:.1f} {q:.1f} 0 1 0 {-2 * q:.1f} 0Z"/></clipPath>')
        mask = f' clip-path="url(#{I("gap")})"'
    line_el = (f'<path id="{I("word")}" d="{path_d(pts)}" fill="none" stroke="{lf}" stroke-width="{w:.1f}" '
               f'stroke-linecap="round" stroke-linejoin="round"{mask}/>')
    orb_el = f'<circle id="{I("you")}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{of}"/>'
    b = ''
    if 'line' in parts: b += line_el
    if 'orb' in parts: b += orb_el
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
