"""Round 2 geometry + SVG writers for "The one".
A mark is a list of elements on the 1024 master:
  ('dot', x, y, r)            a message (secondary, quiet)
  ('dash', x1, y, x2, w)      a message line (secondary), round caps
  ('orb', x, y, r)            the one (hero): the sun
  ('line', x1, y, x2, w)      the promise underline (hero), round caps
Lattice-unit marks are placed with place(): scale so the longest side is `extent`, centre on 512 with a pull
toward the ink centroid (the orb is heavy)."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit')
from kit import T, lg, lgu, W, C

# ------------------------------------------------------------------ styles (palette colours only)
STY = {
  # dots: ink at ~0.46 over cream ~ #8f897f (review: darken the dots)
  # the orb keeps the set's sun->tangerine at 135 deg; the tangerine stop sits at 0.7 so the lower-right third is
  # full tangerine (orb 2.0:1 on cream, up from 1.87 with the stop at 1)
  'cream':  dict(bg=(T['creamA'], T['creamB']), sec=T['paper900'], sec_a=0.46,
                 orb=((0, T['sun']), (.7, T['tangerine']), (1, T['tangerine'])), line=(T['tangerine'], T['orchid'])),
  # amber: the sun stop would melt into the ground, so the orb reaches tangerine by 0.45 and keeps its edge
  # (tangerine->orchid made it a second underline; explorations/r2/r2-2-amber-orb.png)
  'amber':  dict(bg=(T['amber200'], T['amber400']), sec=T['paper900'], sec_a=0.42,
                 orb=((0, T['sun']), (.45, T['tangerine']), (1, T['tangerine'])), line=(T['tangerine'], T['orchid'])),
  'dark':   dict(bg=(T['night100'], T['night0']), sec='#f6f4ef', sec_a=0.50,
                 orb=((0, T['sun']), (1, T['tangerine'])), line=(T['sun'], T['lilac'])),
  'tinted': dict(bg=('#000000', '#000000'), sec='#a0a0a0', sec_a=1.0,
                 orb=((0, '#ffffff'), (1, '#ffffff')), line=('#ffffff', '#ffffff')),
  'mono':   dict(bg=None, sec='#000000', sec_a=1.0, orb=((0, '#000000'), (1, '#000000')), line=('#000000', '#000000')),
}

def bbox(m):
    xs0, xs1, ys0, ys1 = [], [], [], []
    for e in m:
        k = e[0]
        if k in ('dot', 'orb'):
            _, x, y, r = e; xs0.append(x-r); xs1.append(x+r); ys0.append(y-r); ys1.append(y+r)
        else:
            _, x1, y, x2, w = e; xs0.append(x1-w/2); xs1.append(x2+w/2); ys0.append(y-w/2); ys1.append(y+w/2)
    return min(xs0), min(ys0), max(xs1), max(ys1)

def area_centroid(m, sec_w=0.6):
    """Area-weighted centroid; secondary (quiet) elements weigh less."""
    acc = [0, 0, 0]
    for e in m:
        k = e[0]
        if k in ('dot', 'orb'):
            _, x, y, r = e; a = math.pi*r*r; cx, cy = x, y
        else:
            _, x1, y, x2, w = e; a = (x2-x1)*w + math.pi*(w/2)**2; cx, cy = (x1+x2)/2, y
        if k in ('dot', 'dash'): a *= sec_w
        acc[0] += a; acc[1] += a*cx; acc[2] += a*cy
    return acc[1]/acc[0], acc[2]/acc[0]

def ink_area(m):
    s = 0
    for e in m:
        if e[0] in ('dot', 'orb'): s += math.pi*e[3]**2
        else: s += (e[3]-e[1])*e[4] + math.pi*(e[4]/2)**2
    return s

def transform(m, k, dx, dy, stroke=None):
    out = []
    for e in m:
        if e[0] in ('dot', 'orb'):
            out.append((e[0], round(e[1]*k+dx, 1), round(e[2]*k+dy, 1), round(e[3]*k, 1)))
        else:
            w = e[4]*k if (stroke is None or e[0] == 'dash') else stroke
            out.append((e[0], round(e[1]*k+dx, 1), round(e[2]*k+dy, 1), round(e[3]*k+dx, 1), round(w, 1)))
    return out

def _fix_lines(m, w):
    return [(e[0], e[1], e[2], e[3], w) if e[0] == 'line' else e for e in m]

def shift(m, dx, dy):
    out = []
    for e in m:
        if e[0] in ('dot', 'orb'): out.append((e[0], round(e[1]+dx, 1), round(e[2]+dy, 1), e[3]))
        else: out.append((e[0], round(e[1]+dx, 1), round(e[2]+dy, 1), round(e[3]+dx, 1), e[4]))
    return out

def place(m, extent=600, opt=0.3, centre=(C, C), stroke_px=80):
    """Scale so the longest side is `extent`, centre the bbox, pull toward the area centroid by opt.
    The promise line keeps the set's absolute stroke (stroke_px on the 1024 grid) whatever the scale."""
    k = 1.0
    for _ in range(6):
        mm = _fix_lines(transform(m, k, 0, 0), stroke_px)
        x0, y0, x1, y1 = bbox(mm); k *= extent/max(x1-x0, y1-y0)
    mm = _fix_lines(transform(m, k, 0, 0), stroke_px)
    x0, y0, x1, y1 = bbox(mm); gx, gy = area_centroid(mm)
    bx, by = (x0+x1)/2, (y0+y1)/2
    return shift(mm, centre[0]-(bx+(gx-bx)*opt), centre[1]-(by+(gy-by)*opt))

# ------------------------------------------------------------------ SVG
def defs_for(m, mode, p):
    s = STY[mode]; out = []
    for i, e in enumerate(m):
        if e[0] == 'orb' and s['orb'][0][1] != s['orb'][1][1]:
            _, x, y, r = e; q = r*0.7071
            stops = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in s['orb'])
            out.append(f'<linearGradient id="{p}o{i}" gradientUnits="userSpaceOnUse" x1="{x-q:.1f}" y1="{y-q:.1f}" '
                       f'x2="{x+q:.1f}" y2="{y+q:.1f}">{stops}</linearGradient>')
        if e[0] == 'line' and s['line'][0] != s['line'][1]:
            _, x1, y, x2, w = e
            out.append(lgu(f'{p}l{i}', s['line'][0], s['line'][1], x1-w/2, y, x2+w/2, y))
    return ''.join(out)

def el_svg(e, i, mode, p, sec_a_scale=1.0):
    s = STY[mode]; k = e[0]
    sa = min(1, s['sec_a']*sec_a_scale)
    if k == 'dot':
        return f'<circle cx="{e[1]}" cy="{e[2]}" r="{e[3]}" fill="{s["sec"]}" fill-opacity="{sa:.3f}"/>'
    if k == 'dash':
        return (f'<path d="M{e[1]} {e[2]}H{e[3]}" stroke="{s["sec"]}" stroke-opacity="{sa:.3f}" stroke-width="{e[4]}" '
                f'stroke-linecap="round" fill="none"/>')
    if k == 'orb':
        f = f'url(#{p}o{i})' if s['orb'][0][1] != s['orb'][1][1] else s['orb'][0][1]
        return f'<circle cx="{e[1]}" cy="{e[2]}" r="{e[3]}" fill="{f}"/>'
    if k == 'line':
        f = f'url(#{p}l{i})' if s['line'][0] != s['line'][1] else s['line'][0]
        return f'<path d="M{e[1]} {e[2]}H{e[3]}" stroke="{f}" stroke-width="{e[4]}" stroke-linecap="round" fill="none"/>'

def body(m, mode, p='a_', only=None, sec_a_scale=1.0):
    return ''.join(el_svg(e, i, mode, p, sec_a_scale) for i, e in enumerate(m) if only is None or e[0] in only)

def icon(m, mode='cream', bg=True, p='a_', size=W, sec_a_scale=1.0, only=None, view=None):
    s = STY[mode]; defs = defs_for(m, mode, p); bgr = ''
    if bg and s['bg']:
        defs += lg(p+'bg', s['bg'][0], s['bg'][1], 0, 0, 0, 1); bgr = f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>'
    vb = view or f'0 0 {W} {W}'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{size}" height="{size}">'
            f'<defs>{defs}</defs>{bgr}{body(m, mode, p, only, sec_a_scale)}</svg>')

# ------------------------------------------------------------------ the chosen mark (explorations/r2, pass 5 "b3d")
# Six messages (a 2x3 of dots, the brand's dot grid) and the one: a sun that has taken the place of the third
# column's top two dots, with the promise underline sitting on the bottom row, where the sixth dot would be.
PITCH = .82; DOT_R = .17; SUN_R = 1.0; GAP = .3; UGAP = 44; KREF = 180
def lattice(pitch=PITCH, dr=DOT_R, r=SUN_R, g=GAP, ugap=UGAP, k=KREF, under=1.0):
    U = 1/k; m = [('dot', c*pitch, rr*pitch, dr) for rr in range(3) for c in range(2)]
    sx = pitch + dr + g + r; ly = 2*pitch
    sy = ly - (40+ugap)*U - r; hw = r*under - 40*U
    return m + [('orb', sx, sy, r), ('line', sx-hw, ly, sx+hw, 0)]

OPT = 0.5   # optical centre = halfway between the bbox centre and the area centroid; placed on (512, 512)
def master(extent=600, centre=(C, C), stroke=80):
    return place(lattice(), extent=extent, opt=OPT, centre=centre, stroke_px=stroke*extent/600)

def parts(m):
    dots = [e for e in m if e[0] == 'dot']; orb = [e for e in m if e[0] == 'orb'][0]; line = [e for e in m if e[0] == 'line'][0]
    return dots, orb, line

def hinted(px, dd, pitch, x0, y0, sun_d, sun_dx, line_w, ugap, under=1.0):
    """Pixel-fitted cut for one size, in px, returned in 1024 units. dd: dot diameter (whole px; odd -> half-pixel
    centres), pitch: dot pitch, (x0, y0): centre of the top-left dot, sun_d: sun diameter, sun_dx: gap from the
    right dot column's edge to the sun, line_w: underline stroke (whole px), ugap: px between sun and underline."""
    s = 1024/px; m = []
    for rr in range(3):
        for c in range(2): m.append(('dot', (x0+c*pitch)*s, (y0+rr*pitch)*s, dd/2*s))
    ly = y0+2*pitch; sr = sun_d/2; sx = x0+pitch+dd/2+sun_dx+sr; sy = ly-line_w/2-ugap-sr
    hw = sr*under-line_w/2
    m += [('orb', sx*s, sy*s, sr*s), ('line', (sx-hw)*s, ly*s, (sx+hw)*s, line_w*s)]
    return [(e[0],)+tuple(round(v, 2) for v in e[1:]) for e in m]

HINTS = {
  29: dict(dd=3, pitch=5, x0=5.5, y0=10.5, sun_d=11, sun_dx=2, line_w=3, ugap=1.5),
  40: dict(dd=3, pitch=7, x0=7.5, y0=14.5, sun_d=15, sun_dx=3, line_w=3, ugap=2.5),
  48: dict(dd=4, pitch=8, x0=9, y0=18, sun_d=18, sun_dx=3, line_w=4, ugap=3),
}
def small(px): return hinted(px, **HINTS[px])

def nested(m, mode, x, y, size, p, clip=True, bg=True):
    """The icon as a nested <svg> at (x, y, size), clipped to an iOS-like rounded tile (for lockups and sheets)."""
    s = STY[mode]; defs = defs_for(m, mode, p); bgr = ''
    if bg and s['bg']:
        defs += lg(p+'bg', s['bg'][0], s['bg'][1], 0, 0, 0, 1); bgr = f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>'
    cp = ''
    if clip:
        defs += f'<clipPath id="{p}clip"><rect width="{W}" height="{W}" rx="{W*0.2237:.1f}"/></clipPath>'; cp = f' clip-path="url(#{p}clip)"'
    return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 {W} {W}">'
            f'<defs>{defs}</defs><g{cp}>{bgr}{body(m, mode, p)}</g></svg>')
