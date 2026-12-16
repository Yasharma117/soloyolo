"""Round 3 geometry + SVG writers for "The one" (same element model and API as r2.py).
  ('dot', x, y, r)        a message (secondary)
  ('orb', x, y, r)        the one (hero): the sun, solid
  ('line', x1, y, x2, w)  the promise (round caps), now under the whole bottom row
Round-3 change: the promise runs under the whole row (from the first dot column to the sun's right edge) and is
thinner, so the shape is "a row, underlined" rather than a head over shoulders."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit')
from kit import T, lg, lgu, W, C

CREAM = ('#f6f4ef', '#ebe4d6')     # set review: cream is paper50 -> #ebe4d6 (was creamA -> creamB)
STY = {
  'cream':  dict(bg=CREAM, sec=T['paper900'], sec_a=0.55, orb=T['tangerine'], line=(T['tangerine'], T['orchid']), line_a=1.0),
  'amber':  dict(bg=(T['amber200'], T['amber400']), sec=T['paper900'], sec_a=0.55, orb=T['tangerine'], line=(T['tangerine'], T['orchid']), line_a=1.0),
  'dark':   dict(bg=(T['night100'], T['night0']), sec='#f6f4ef', sec_a=0.50, orb=T['sun'], line=(T['sun'], T['lilac']), line_a=1.0),
  'tinted': dict(bg=('#000000', '#000000'), sec='#a0a0a0', sec_a=1.0, orb='#ffffff', line=('#a0a0a0', '#a0a0a0'), line_a=1.0),
  'mono':   dict(bg=None, sec='#000000', sec_a=0.6, orb='#000000', line=('#000000', '#000000'), line_a=0.6),
  'mono-solid': dict(bg=None, sec='#000000', sec_a=1.0, orb='#000000', line=('#000000', '#000000'), line_a=1.0),
}

def bbox(m):
    xs0, xs1, ys0, ys1 = [], [], [], []
    for e in m:
        if e[0] in ('dot', 'orb'):
            _, x, y, r = e; xs0.append(x-r); xs1.append(x+r); ys0.append(y-r); ys1.append(y+r)
        else:
            _, x1, y, x2, w = e; xs0.append(x1-w/2); xs1.append(x2+w/2); ys0.append(y-w/2); ys1.append(y+w/2)
    return min(xs0), min(ys0), max(xs1), max(ys1)

def area_centroid(m, sec_w=1.0):
    acc = [0, 0, 0]
    for e in m:
        if e[0] in ('dot', 'orb'):
            _, x, y, r = e; a = math.pi*r*r; cx, cy = x, y
        else:
            _, x1, y, x2, w = e; a = (x2-x1)*w + math.pi*(w/2)**2; cx, cy = (x1+x2)/2, y
        if e[0] == 'dot': a *= sec_w
        acc[0] += a; acc[1] += a*cx; acc[2] += a*cy
    return acc[1]/acc[0], acc[2]/acc[0]

def ink_area(m):
    return sum(math.pi*e[3]**2 if e[0] in ('dot', 'orb') else (e[3]-e[1])*e[4]+math.pi*(e[4]/2)**2 for e in m)

def xform(m, k, dx, dy):
    out = []
    for e in m:
        if e[0] in ('dot', 'orb'): out.append((e[0], round(e[1]*k+dx, 2), round(e[2]*k+dy, 2), round(e[3]*k, 2)))
        else: out.append((e[0], round(e[1]*k+dx, 2), round(e[2]*k+dy, 2), round(e[3]*k+dx, 2), round(e[4]*k, 2)))
    return out

def optical_centre(m):
    x0, y0, x1, y1 = bbox(m); gx, gy = area_centroid(m)
    return ((x0+x1)/2+gx)/2, ((y0+y1)/2+gy)/2

def place(m, extent=600, centre=(C, C)):
    """Uniform scale so the longest side is `extent`; optical centre (mean of bbox centre and ink centroid) on centre."""
    x0, y0, x1, y1 = bbox(m); k = extent/max(x1-x0, y1-y0); mm = xform(m, k, 0, 0)
    ox, oy = optical_centre(mm); return xform(mm, 1, centre[0]-ox, centre[1]-oy)

# ------------------------------------------------------------------ the mark, drawn at its 600 size
# 2 x 3 messages (dots, d 72 on a 128 pitch), the sun (334) beside them, its bottom on the bottom row's bottom,
# and the promise (56) under the whole row: from the first dot column's left edge to the sun's right edge.
def lattice(d=72, pitch=128, sun=None, gap=None, t=56, ugap=44, rows=3, sun_drop=0):
    r = d/2; m = [('dot', r+c*pitch, r+rr*pitch, r) for rr in range(rows) for c in range(2)]
    col_h = (rows-1)*pitch + d
    gap = pitch-d if gap is None else gap
    sun = col_h if sun is None else sun
    sx = pitch + d + gap + sun/2; sy = col_h - sun/2 + sun_drop
    ly = max(col_h, sy+sun/2) + ugap + t/2
    return m + [('orb', sx, sy, sun/2), ('line', t/2, ly, sx+sun/2-t/2, t)]

GEOM = dict(d=84, pitch=132, sun=360, gap=56, t=59, ugap=40)   # -> at 600: dots 80, sun 342, promise 56 x 600 long
def master(extent=600, centre=(C, C)):
    return place(lattice(**GEOM), extent=extent, centre=centre)

def parts(m):
    return [e for e in m if e[0] == 'dot'], [e for e in m if e[0] == 'orb'][0], [e for e in m if e[0] == 'line'][0]

# ------------------------------------------------------------------ SVG
def defs_for(m, mode, p):
    s = STY[mode]; out = []
    for i, e in enumerate(m):
        if e[0] == 'line' and s['line'][0] != s['line'][1]:
            _, x1, y, x2, w = e
            out.append(lgu(f'{p}l{i}', s['line'][0], s['line'][1], x1-w/2, y, x2+w/2, y))
    return ''.join(out)

def el_svg(e, i, mode, p, sec_a_scale=1.0, moat=None):
    s = STY[mode]; k = e[0]; sa = min(1, s['sec_a']*sec_a_scale)
    if k == 'dot':
        return f'<circle cx="{e[1]}" cy="{e[2]}" r="{e[3]}" fill="{s["sec"]}" fill-opacity="{sa:.3f}"/>'
    if k == 'orb':
        return f'<circle cx="{e[1]}" cy="{e[2]}" r="{e[3]}" fill="{s["orb"]}"/>'
    if k == 'line':
        f = f'url(#{p}l{i})' if s['line'][0] != s['line'][1] else s['line'][0]
        op = f' stroke-opacity="{s["line_a"]:.3f}"' if s['line_a'] < 1 else ''
        return f'<path d="M{e[1]} {e[2]}H{e[3]}" stroke="{f}"{op} stroke-width="{e[4]}" stroke-linecap="round" fill="none"/>'

def body(m, mode, p='a_', only=None, sec_a_scale=1.0):
    return ''.join(el_svg(e, i, mode, p, sec_a_scale) for i, e in enumerate(m) if only is None or e[0] in only)

def icon(m, mode='cream', bg=True, p='a_', size=W, sec_a_scale=1.0, only=None, view=None):
    s = STY[mode]; defs = defs_for(m, mode, p); bgr = ''
    if bg and s['bg']:
        defs += lg(p+'bg', s['bg'][0], s['bg'][1], 0, 0, 0, 1); bgr = f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>'
    vb = view or f'0 0 {W} {W}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{size}" height="{size}">'
            f'<defs>{defs}</defs>{bgr}{body(m, mode, p, only, sec_a_scale)}</svg>')

# ------------------------------------------------------------------ hinted small cuts (pixel-fitted, in px -> 1024)
def hinted(px, dd, pitch, x0, y0, rows, sun_d, gap, line_w, ugap):
    """dd: dot diameter (whole px), pitch: dot pitch, (x0, y0): top-left of the dot block, rows: 2 or 3,
    sun_d: sun diameter, gap: dot block -> sun, line_w: promise stroke, ugap: px between row bottom and the promise."""
    s = 1024/px; m = []
    for rr in range(rows):
        for c in range(2): m.append(('dot', (x0+dd/2+c*pitch)*s, (y0+dd/2+rr*pitch)*s, dd/2*s))
    col_b = y0+(rows-1)*pitch+dd; sr = sun_d/2
    sx = x0+pitch+dd+gap+sr; sy = col_b-sr
    ly = col_b+ugap+line_w/2
    m += [('orb', sx*s, sy*s, sr*s), ('line', (x0+line_w/2)*s, ly*s, (sx+sr-line_w/2)*s, line_w*s)]
    return [(e[0],)+tuple(round(v, 2) for v in e[1:]) for e in m]

HINTS = {   # <= 40 px: a 2 x 2 cut (review); dots >= 3 px everywhere
  29: dict(dd=3, pitch=5, x0=4, y0=9, rows=2, sun_d=10, gap=2, line_w=2, ugap=2),
  40: dict(dd=4, pitch=7, x0=6, y0=13, rows=2, sun_d=14, gap=3, line_w=3, ugap=2),
  48: dict(dd=5, pitch=7, x0=6, y0=12, rows=3, sun_d=20, gap=3, line_w=3, ugap=2),
}
def small(px): return hinted(px, **HINTS[px])

def nested(m, mode, x, y, size, p, clip=True, bg=True, edge=None):
    """The icon as a nested <svg> at (x, y, size), clipped to an iOS-like rounded tile (for lockups and sheets)."""
    s = STY[mode]; defs = defs_for(m, mode, p); bgr = ''; rx = W*0.2237
    if bg and s['bg']:
        defs += lg(p+'bg', s['bg'][0], s['bg'][1], 0, 0, 0, 1); bgr = f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>'
    cp = ''
    if clip:
        defs += f'<clipPath id="{p}clip"><rect width="{W}" height="{W}" rx="{rx:.1f}"/></clipPath>'; cp = f' clip-path="url(#{p}clip)"'
    ed = ''
    if edge:   # a hairline tile edge, `edge` = (colour, width in output px)
        sw = edge[1]*W/size
        ed = f'<rect x="{sw/2:.2f}" y="{sw/2:.2f}" width="{W-sw:.2f}" height="{W-sw:.2f}" rx="{rx-sw/2:.1f}" fill="none" stroke="{edge[0]}" stroke-width="{sw:.2f}"/>'
    return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 {W} {W}">'
            f'<defs>{defs}</defs><g{cp}>{bgr}{body(m, mode, p)}</g>{ed}</svg>')
