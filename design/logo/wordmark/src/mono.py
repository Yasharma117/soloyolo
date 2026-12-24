"""Direction A: custom monoline lettering for 'soloyolo'. Units: x-height = 500, y-down, baseline y=0.
Each glyph is a set of centreline strokes; outline() turns them into filled bezier outlines."""
import math
from geom import *
from geom import _arclens

XH = 500.0
SW = 85.0          # stroke weight = 0.17 x-height (round 3; was 80 = 0.16)
H = SW / 2
OV = 9.0           # overshoot of round bowls past baseline / x-height
OVC = 4.0          # overshoot of round caps
ASC = 730.0        # top of l (outer)
DESC = 236.0       # bottom of y descender (outer)

P = dict(
    o_rx=222.0,      # centreline half-width of o
    s=dict(cx_u=196, rx_u=132, ry_u=110, cx_l=190, rx_l=146, ry_l=120, t1=-28, t2=150, a=52, b=50, spine=0.42),
    s2=dict(t1x=332, t1y=388, t1a=112, topx=198, lx=60, uly=360, mx=200, mid=258, spa=-22,
            rx=348, lry=136, botx=200, t2x=46, t2y=112, t2a=122),
    y=dict(xl=40, xr=430, xj=238, yj=-6, arm=0.965),
)

def glyph_o():
    rx = P['o_rx']; ry = XH/2 + OV - H
    cy = -XH/2
    outer = ellipse(rx + H, cy, rx + H, ry + H)
    inner = ellipse(rx + H, cy, rx - H, ry - H)
    return dict(fill=[orient(outer, True), orient(inner, False)],
                centre=[('closed', ellipse(rx + H, cy, rx, ry), SW)])

def glyph_l():
    x = H
    top = -(ASC - H); bot = -(H - OVC)
    ch = [line((x, top), (x, bot))]
    return dict(fill=[orient(stroke_open(ch, SW), True)], centre=[('open', ch, SW)])

def glyph_s():
    q = P['s']
    top = -(XH + OV*0.7 - H); bot = -(OV*0.7 + -H) * -1  # centreline extremes
    bot = -(H - OV*0.7)
    cyu = top + q['ry_u']; cyl = bot - q['ry_l']
    # upper bowl: start at terminal angle t1 (upper right), go anticlockwise on screen over the top to the left side
    a_t1 = math.radians(q['t1']); a_s1 = math.radians(180 - q['a'])   # past the leftmost point, heading down-right
    upper = arc(q['cx_u'], cyu, q['rx_u'], q['ry_u'], a_t1, -math.pi - (math.pi - a_s1))
    # lower bowl: from the right side going clockwise on screen down to the lower-left terminal
    a_s2 = math.radians(-q['b']); a_t2 = math.radians(q['t2'])
    lower = arc(q['cx_l'], cyl, q['rx_l'], q['ry_l'], a_s2, a_t2)
    p0 = upper[-1][3]; p3 = lower[0][0]
    t0 = unit(dbez(upper[-1], 1)); t3 = unit(dbez(lower[0], 0))
    L = math.dist(p0, p3) * q['spine']
    spine = (p0, (p0[0]+t0[0]*L, p0[1]+t0[1]*L), (p3[0]-t3[0]*L, p3[1]-t3[1]*L), p3)
    ch = upper + [spine] + lower
    # move so the ink starts at x=0
    x0 = bbox([stroke_open(ch, SW)])[0]
    ch = transform(ch, 1, -x0, 0)
    return dict(fill=[orient(stroke_open(ch, SW), True)], centre=[('open', ch, SW)])

def glyph_y():
    q = P['y']; w = SW * q['arm']; h = w/2
    top = -(XH + OVC - h)
    xl, xr, xj, yj = q['xl'], q['xr'], q['xj'], q['yj']
    # right arm runs straight from top-right through the junction into the descender
    dx = (xj - xr) / (yj - top)
    ybot = DESC - h + 2
    for _ in range(3):   # round 3: put the outer bottom exactly on DESC, as the cup y's (one ink height for both)
        xd = xj + dx * (ybot - yj)
        ybot -= bbox([stroke_open([line((xr, top), (xd, ybot))], w)])[3] - DESC
    xd = xj + dx * (ybot - yj)
    right = [line((xr, top), (xd, ybot))]
    left = [line((xl, top), (xj, yj))]
    fills = [orient(stroke_open(left, w), True), orient(stroke_open(right, w), True)]
    x0 = bbox(fills)[0]
    fills = [transform(f, 1, -x0, 0) for f in fills]
    return dict(fill=fills, centre=[('open', transform(left, 1, -x0, 0), w), ('open', transform(right, 1, -x0, 0), w)])

def glyph_y_cup():
    """Alternate y: a u with a straight right stem that hooks left into the descender."""
    w = SW; h = H
    xl, xr = H, 400.0
    top = -(XH + OVC - h)
    r = (xr - xl) / 2; cxb = xl + r; cyb = -(r + H - OV)  # bowl centre so the bottom overshoots
    left = [line((xl, top), (xl, cyb))] + arc(cxb, cyb, r, r, math.pi, 0)  # down the left, round the bottom
    # right stem straight to the descender, then hook left
    rh = 120.0; yb = DESC - H
    stem = [line((xr, top), (xr, yb - rh))] + arc(xr - rh, yb - rh, rh, rh, 0, math.pi*0.62)
    fills = [orient(stroke_open(left, w), True), orient(stroke_open(stem, w), True)]
    return dict(fill=fills, centre=[('open', left, w), ('open', stem, w)])


def hobby_chain(knots):
    """knots: list of (x, y, tangent_deg) in y-up font space; returns cubic chain in y-down space with
    circular-arc handle lengths for the turn between consecutive tangents."""
    out = []
    for (x0, y0, a0), (x1, y1, a1) in zip(knots, knots[1:]):
        t0 = (math.cos(math.radians(a0)), math.sin(math.radians(a0)))
        t1 = (math.cos(math.radians(a1)), math.sin(math.radians(a1)))
        chord = math.hypot(x1 - x0, y1 - y0)
        th = abs(math.radians((a1 - a0 + 180) % 360 - 180))
        k = (2/3) * math.tan(th/4) / math.sin(th/2) if th > 1e-3 else 1/3
        L = chord * k
        p0 = (x0, -y0); p3 = (x1, -y1)
        p1 = (x0 + t0[0]*L, -(y0 + t0[1]*L)); p2 = (x1 - t1[0]*L, -(y1 - t1[1]*L))
        out.append((p0, p1, p2, p3))
    return out

def glyph_s():
    q = P['s2']
    top = XH + OV*0.7 - H; bot = H - OV*0.7
    mid = q['mid']
    knots = [(q['t1x'], q['t1y'], q['t1a']),
             (q['topx'], top, 180),
             (q['lx'], q['uly'], 270),
             (q['mx'], mid, q['spa']),
             (q['rx'], q['lry'], 270),
             (q['botx'], bot, 180),
             (q['t2x'], q['t2y'], q['t2a'])]
    ch = hobby_chain(knots)
    x0 = bbox([stroke_open(ch, SW)])[0]
    ch = transform(ch, 1, -x0, 0)
    return dict(fill=[orient(stroke_open(ch, SW), True)], centre=[('open', ch, SW)])



# ---- round 2 s: two elliptical bowls joined by ONE cubic spine whose end curvature matches each bowl (G2),
# so the spine is a continuous S-curve with no straight run. Terminals stop at 35 deg (upper) and 30 deg (lower)
# from the horizontal through each bowl's centre, which is also the angle of their (round-capped) cut.
S3 = dict(rxu=128, ryu=116, rxl=144, ryl=118, dxl=0, phi1=35, phi2=30, gk=0.8)

def s3_centre(q=None):
    q = dict(S3, **(q or {}))
    top = XH + OV*0.7 - H; bot = H - OV*0.7            # centreline extremes, y-up
    cyu = top - q['ryu']; cyl = bot + q['ryl']; cxu = 0.0; cxl = q['dxl']
    def earc(cx, cy, rx, ry, a0, a1):                  # y-up degrees -> y-down arc
        return arc(cx, -cy, rx, ry, -math.radians(a0), -math.radians(a1))
    upper = earc(cxu, cyu, q['rxu'], q['ryu'], q['phi1'], 180)
    lower = earc(cxl, cyl, q['rxl'], q['ryl'], 0, -(180 - q['phi2']))
    Lp = (cxu - q['rxu'], -cyu); Rp = (cxl + q['rxl'], -cyl); dx = Rp[0] - Lp[0]
    hL = math.sqrt((2/3) * dx * q['ryu']**2 / q['rxu']) * q['gk']
    hR = math.sqrt((2/3) * dx * q['ryl']**2 / q['rxl']) * q['gk']
    spine = (Lp, (Lp[0], Lp[1] + hL), (Rp[0], Rp[1] - hR), Rp)
    return upper + [spine] + lower

def glyph_s3():
    ch = s3_centre()
    x0 = bbox([stroke_open(ch, SW)])[0]
    ch = transform(ch, 1, -x0, 0)
    return dict(fill=[orient(stroke_open(ch, SW), True)], centre=[('open', ch, SW)])

# ---- round 2 cup y: the left arm runs into a round bowl (quarter circle) whose right quarter flattens to meet the
# stem tangentially 0.35 x-height above the baseline. The bowl's outer edge thins over that last quarter (to the
# centreline and 10 units past it), so the crotch opens into a clean notch instead of a dark wedge.
# Descender: straight stem, hook of radius 0.3 x-height.
Y2 = dict(xr=400.0, join=175.0, tj=-10.0, rh=150.0, hook=0.62)

def glyph_y_cup2(q=None):
    q = dict(Y2, **(q or {}))
    xl = H; xr = q['xr']; top = -(XH + OVC - H)
    yb = -(H - OV)                                     # bowl bottom centreline (y-down)
    cx = (xl + xr) / 2; rx = cx - xl
    ryR = q['join'] - (H - OV); ryL = rx
    yL = yb - ryL
    arm = [line((xl, top), (xl, yL))]
    qL = arc(cx, yL, rx, ryL, math.pi, math.pi/2)
    qR = arc(cx, yb - ryR, rx, ryR, math.pi/2, 0)
    bowl = arm + qL + qR
    plus = [(H, H)] * (len(bowl) - 1) + [(H, q['tj'])]   # +normal = outer side on this path
    minus = [(H, H)] * len(bowl)
    sm = lambda t: t*t*(3 - 2*t)
    bowl_fill = stroke_var(bowl, plus, minus, cap_start=True, cap_end=False, ease=sm)
    ybot = DESC - H; rh = q['rh']
    stem = [line((xr, top), (xr, ybot - rh))] + arc(xr - rh, ybot - rh, rh, rh, 0, math.pi * q['hook'])
    fills = [orient(bowl_fill, True), orient(stroke_open(stem, SW), True)]
    return dict(fill=fills, centre=[('open', bowl, SW), ('open', stem, SW)])


# ---- round 3 s: same two-ellipse idea, but the bowls are flatter (ry 0.18 x-height) so the spine falls at ~27 deg
# through its middle, and the spine is solved for exact curvature continuity (G2) at both joins. The spine thins to
# 0.145 x-height at its middle (cosine dip), the only contrast in the word besides the y join.
S4 = dict(rxu=128, ryu=88, rxl=144, ryl=96, dxl=0, phi1=33, phi2=28, gk=1.0, thin=0.145, dip=0.62, body=0.97)

def _ell_pt(cx, cy, rx, ry, th): return (cx + rx*math.cos(th), cy + ry*math.sin(th))
def _ell_tan(rx, ry, th, sgn):
    v = (-rx*math.sin(th)*sgn, ry*math.cos(th)*sgn); l = math.hypot(*v); return (v[0]/l, v[1]/l)
def _ell_k(rx, ry, th): return rx*ry / (rx**2*math.sin(th)**2 + ry**2*math.cos(th)**2)**1.5

def _g2_spine(P0, t0, k0, P3, t3, k3):
    """Handle lengths (a, b) of the cubic P0 -> P3 (unit end tangents t0, t3) whose end curvatures are k0 and k3."""
    cr = lambda u, v: u[0]*v[1] - u[1]*v[0]
    def ks(a, b):
        P1 = (P0[0] + a*t0[0], P0[1] + a*t0[1]); P2 = (P3[0] - b*t3[0], P3[1] - b*t3[1])
        d = (P2[0] - P1[0], P2[1] - P1[1])
        return (2/3)*cr(t0, d)/a**2 - k0, (2/3)*cr(d, t3)/b**2 - k3
    a, b = 60.0, 60.0
    for _ in range(200):
        f = ks(a, b); e = 1e-3
        fa = ks(a + e, b); fb = ks(a, b + e)
        J = ((fa[0]-f[0])/e, (fb[0]-f[0])/e, (fa[1]-f[1])/e, (fb[1]-f[1])/e)
        det = J[0]*J[3] - J[1]*J[2]
        if abs(det) < 1e-12: break
        da = ( J[3]*f[0] - J[1]*f[1]) / det; db = (-J[2]*f[0] + J[0]*f[1]) / det
        a = min(max(a - 0.5*da, 5), 400); b = min(max(b - 0.5*db, 5), 400)
        if max(abs(f[0]), abs(f[1])) < 1e-9: break
    return a, b

def s4_centre(q=None):
    """(chain, spine_index) in y-down units."""
    q = dict(S4, **(q or {}))
    top = XH + OV*0.7 - H; bot = H - OV*0.7
    cyu = top - q['ryu']; cyl = bot + q['ryl']; cxu = 0.0; cxl = q['dxl']
    def earc(cx, cy, rx, ry, a0, a1): return arc(cx, -cy, rx, ry, -a0, -a1)
    upper = earc(cxu, cyu, q['rxu'], q['ryu'], math.radians(q['phi1']), math.pi)
    lower = earc(cxl, cyl, q['rxl'], q['ryl'], 0.0, -math.radians(180 - q['phi2']))
    P0 = _ell_pt(cxu, cyu, q['rxu'], q['ryu'], math.pi); t0 = _ell_tan(q['rxu'], q['ryu'], math.pi, +1)
    P3 = _ell_pt(cxl, cyl, q['rxl'], q['ryl'], 0.0); t3 = _ell_tan(q['rxl'], q['ryl'], 0.0, -1)
    k0 = _ell_k(q['rxu'], q['ryu'], math.pi) * q['gk']; k3 = -_ell_k(q['rxl'], q['ryl'], 0.0) * q['gk']
    a, b = _g2_spine(P0, t0, k0, P3, t3, k3)
    P1 = (P0[0] + a*t0[0], P0[1] + a*t0[1]); P2 = (P3[0] - b*t3[0], P3[1] - b*t3[1])
    f = lambda p: (p[0], -p[1])
    return upper + [(f(P0), f(P1), f(P2), f(P3))] + lower, len(upper)

def glyph_s4(q=None):
    q = dict(S4, **(q or {}))
    ch, i = s4_centre(q)
    L = _arclens(ch); tot = sum(L); mid = (sum(L[:i]) + L[i] / 2) / tot; half = L[i] / tot * q['dip']
    prof = dip(H * q['body'], q['thin'] * XH / 2, mid, half)
    fill = stroke_profile(ch, prof, prof)
    x0 = bbox([fill])[0]
    return dict(fill=[orient(transform(fill, 1, -x0, 0), True)], centre=[('open', transform(ch, 1, -x0, 0), SW)])

# ---- round 3 cup y: the bowl rises into the stem and tapers as it joins (inner edge to 8, outer edge to -4 units
# about the bowl's centreline, cosine ease over the last 55% of the bowl), meeting the stem's centreline 20 units in
# at 0.38 x-height. That clears the crotch: its peak ink density drops to the o's.
# tail='hook' (default): hook of radius 0.3 x-height curling left. tail='joined': the stem stops where the joined
# promise underline takes over (see wordmark.py); the glyph then also returns 'tail' = that stroke's centreline.
Y3 = dict(xr=400.0, join=190.0, ti=8.0, to=-4.0, s0=0.45, shift=20.0, rh=150.0, hook=0.62)

def glyph_y_cup3(q=None, tail='hook', ul=None):
    q = dict(Y3, **(q or {}))
    xl = H; xr = q['xr']; top = -(XH + OVC - H); xb = xr - q['shift']
    yb = -(H - OV); cx = (xl + xb) / 2; rx = cx - xl
    ryR = q['join'] - (H - OV); ryL = rx; yL = yb - ryL
    bowl = [line((xl, top), (xl, yL))] + arc(cx, yL, rx, ryL, math.pi, math.pi/2) + arc(cx, yb - ryR, rx, ryR, math.pi/2, 0)
    bowl_fill = stroke_profile(bowl, taper(H, q['to'], q['s0']), taper(H, q['ti'], q['s0']), cap_end=False)
    if tail == 'hook':
        ybot = DESC - H; rh = q['rh']
        stem = [line((xr, top), (xr, ybot - rh))] + arc(xr - rh, ybot - rh, rh, rh, 0, math.pi * q['hook'])
        fills = [orient(bowl_fill, True), orient(stroke_open(stem, SW), True)]
        return dict(fill=fills, centre=[('open', bowl, SW), ('open', stem, SW)])
    # joined: ul = dict(depth=centreline depth below baseline, r=turn radius, x_end=end x in glyph units, w=weight)
    d, r = ul['depth'], ul['r']
    stem = [line((xr, top), (xr, d - r))]
    turn = arc(xr + r, d - r, r, r, math.pi, math.pi/2)
    run = [line((xr + r, d), (ul['x_end'], d))]
    fills = [orient(bowl_fill, True), orient(stroke_open(stem, SW), True)]
    return dict(fill=fills, centre=[('open', bowl, SW), ('open', stem, SW)], tail=turn + run)

GLYPHS = dict(o=glyph_o, l=glyph_l, s=glyph_s4, y=glyph_y, Y=glyph_y_cup3)

# ink-to-ink gaps (units), tuned by eye on renders
GAP = {('s','o'): 52, ('o','l'): 70, ('l','o'): 70, ('o','y'): -28, ('y','o'): -36,
       ('o','Y'): 68, ('Y','o'): 66}

def layout(word='soloyolo', gaps=None, tracking=0.0):
    gaps = dict(GAP, **(gaps or {}))
    x = 0.0; placed = []; prev = None
    for ch in word:
        g = GLYPHS[ch]()
        bx0, by0, bx1, by1 = bbox(g['fill'])
        if prev is not None:
            x += gaps.get((prev, ch), 60) + tracking
        dx = x - bx0
        placed.append((ch, dx, g))
        x = dx + bx1; prev = ch
    return placed, x

def outlined(word='soloyolo', **kw):
    placed, width = layout(word, **kw)
    chains = []
    for ch, dx, g in placed:
        chains += [transform(f, 1, dx, 0) for f in g['fill']]
    return chains, width

def centrelines(word='soloyolo', **kw):
    placed, width = layout(word, **kw)
    out = []
    for ch, dx, g in placed:
        for kind, chain, w in g['centre']:
            out.append((kind, transform(chain, 1, dx, 0), w))
    return out, width
