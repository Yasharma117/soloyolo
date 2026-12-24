"""Pulled out, round 3: geometry of the mark. A round bubble (the 'o' of solo/yolo) with one line, the promise,
slid out of it through a slit. Everything is built from geom node lists (shared by SVG and Lottie).

P (a dict) holds: cx, cy, R (the circle); tail = 'spur' | 'corner' | 'none' (+ its parameters);
py, h (the line's centre y and thickness), g (the moat/slit gap around the line), xL, xR (line outer extents),
rf (fillet radius at the slit's mouth)."""
import math, sys
sys.path.insert(0, '/home/user/logo2/kit')
from kit import T, lg, lgu
from geom import arc_nodes, join, to_d, stadium, bbox

INK, BONE = T['paper900'], '#f6f4ef'      # set rule (round 3): bone #f6f4ef on night
PAPER = '#f6f4ef'                          # the moat ring around the line on light grounds
# promise gradients (set standard, round 2)
G_LIGHT = (T['tangerine'], T['orchid'])   # on cream and amber
G_NIGHT = (T['sun'], T['lilac'])          # on night
AMBER = (T['amber200'], T['amber400'])
CREAM = ('#f6f4ef', '#ebe4d6')             # set rule (round 3): cream ground
NIGHT = (T['night100'], T['night0'])

# Master (round 3): the round-2 notch read as a helmet chin / Pac-Man, so the tail is now a short sharp spike
# (exploration r3 T4): straight sides with concave root fillets, flicked 8 deg downward, tip ~43 px outside the circle.
# Drawn on a design grid, then fit() scales it to the set standard and fixes the stroke-like measures.
R0, CX, CY = 200, 420, 500
MASTER = dict(cx=CX, cy=CY, R=R0, tail='spike', tang=128, tw=36, tl=0.22 * R0, tflick=-8, rj=16,
              py=CY + 0.12 * R0, h=80, g=28, rf=4, xL=CX + 0.22 * R0, xR=CX + 2.25 * R0)
MASTER_FIX = dict(h=88, g=28, rf=4)
# Small-size hinting (<=40 px): fatter bar (>=2.5 px at 29), wider moat, a longer and wider tail, a slightly shorter run
SMALL = dict(MASTER, tw=44, tl=0.30 * R0, rj=12, xL=CX + 0.18 * R0, xR=CX + 2.05 * R0)
SMALL_FIX = dict(h=112, g=38, rf=4)

def _deg(x, y): return math.degrees(math.atan2(y, x))

def _mouth(P):
    """Fillet circles at the two corners where the slit meets the circle. Returns (top, bottom) dicts."""
    cx, cy, R, rf = P['cx'], P['cy'], P['R'], P['rf']
    y1 = P['py'] - P['h'] / 2 - P['g']; y2 = P['py'] + P['h'] / 2 + P['g']
    out = []
    for y, s in ((y1, -1), (y2, 1)):
        fy = y + s * rf                     # fillet centre sits inside the material
        fx = cx + math.sqrt((R - rf) ** 2 - (fy - cy) ** 2)
        ac = _deg(fx - cx, fy - cy)         # angle of the circle tangent point (seen from the circle centre)
        out.append(dict(F=(fx, fy), ac=ac, y=y))
    return out

def _tail_chain(P, a_from, a_to):
    """Circle arc from a_from to a_to (clockwise, degrees) with the tail spliced in."""
    cx, cy, R = P['cx'], P['cy'], P['R']
    t = P.get('tail', 'spur')
    if t == 'none':
        return [arc_nodes(cx, cy, R, a_from, a_to)]
    if t == 'corner':
        # the bottom-left quadrant becomes a square corner with radius rc (a teardrop: o first, bubble second)
        rc = P['rc']; rot = P.get('crot', 0.0)
        if rot:  # rotated teardrop: corner points at 135 + rot degrees
            a0, a1 = 90 + rot, 180 + rot
            u0 = (math.cos(math.radians(a0)), math.sin(math.radians(a0))); u1 = (math.cos(math.radians(a1)), math.sin(math.radians(a1)))
        else:
            a0, a1 = 90, 180; u0 = (0, 1); u1 = (-1, 0)
        p0 = (cx + R * u0[0], cy + R * u0[1]); p1 = (cx + R * u1[0], cy + R * u1[1])
        corner = (cx + R * (u0[0] + u1[0]), cy + R * (u0[1] + u1[1]))
        # tangent directions along the two straight edges (clockwise travel)
        d0 = (u1[0], u1[1])          # leaving p0 towards the corner
        d1 = (-u0[0], -u0[1])        # leaving the corner towards p1
        c0 = (corner[0] - d0[0] * rc, corner[1] - d0[1] * rc)
        fc = (c0[0] + d1[0] * rc, c0[1] + d1[1] * rc)  # fillet centre
        e0 = c0; e1 = (corner[0] + d1[0] * rc, corner[1] + d1[1] * rc)
        fa0 = _deg(e0[0] - fc[0], e0[1] - fc[1]); fa1 = _deg(e1[0] - fc[0], e1[1] - fc[1])
        while fa1 < fa0: fa1 += 360
        arcA = arc_nodes(cx, cy, R, a_from, a0)
        fil = arc_nodes(fc[0], fc[1], rc, fa0, fa1)
        arcB = arc_nodes(cx, cy, R, a1, a_to)
        # straight edges p0 -> e0 and e1 -> p1: the open arc ends carry zero handles, so to_d() writes lines
        return [arcA, fil, arcB]
    if t == 'tear':
        # the tail is the circle's own tangents meeting in a short point (a 'notch' of the o, not a speech flick):
        # tangent joins on both sides by construction; the point is softened with radius rt.
        th, L, rt = P['tang'], P['tl'], P.get('rt', 0.0)
        D = R + L; phi = math.degrees(math.acos(R / D)); al = math.asin(R / D)   # al: half-angle at the point
        tr = math.radians(th); tip = (cx + D * math.cos(tr), cy + D * math.sin(tr))
        arc1 = arc_nodes(cx, cy, R, a_from, th - phi); arc2 = arc_nodes(cx, cy, R, th + phi, a_to)
        if rt <= 0:
            return [arc1, [[tip[0], tip[1], 0, 0, 0, 0]], arc2]
        dc = rt / math.sin(al); fc = (tip[0] - math.cos(tr) * dc, tip[1] - math.sin(tr) * dc)
        # tangent points on the two lines: the fillet arc spans 180 - 2*al degrees, centred on the tail direction
        span = 180 - 2 * math.degrees(al)
        return [arc1, arc_nodes(fc[0], fc[1], rt, th - span / 2, th + span / 2), arc2]
    if t == 'flick':
        # outer edge leaves the circle tangentially at aA and flicks down to the tip (quadratic, G1 at the root);
        # inner edge is straight from the tip back to aB, blended into the circle with a concave fillet rj.
        aA, aB, ta, L, kA, rj = P['aA'], P['aB'], P['ta'], P['tl'], P['kA'], P['rj']
        tip = (cx + (R + L) * math.cos(math.radians(ta)), cy + (R + L) * math.sin(math.radians(ta)))
        arc1 = arc_nodes(cx, cy, R, a_from, aA); A = arc1[-1]; ar = math.radians(aA)
        k = kA * math.hypot(tip[0] - A[0], tip[1] - A[1])
        Q = (A[0] - math.sin(ar) * k, A[1] + math.cos(ar) * k)
        A[4], A[5] = (Q[0] - A[0]) * 2 / 3, (Q[1] - A[1]) * 2 / 3
        tipn = [tip[0], tip[1], (Q[0] - tip[0]) * 2 / 3, (Q[1] - tip[1]) * 2 / 3, 0, 0]
        B = (cx + R * math.cos(math.radians(aB)), cy + R * math.sin(math.radians(aB)))
        d = (tip[0] - B[0], tip[1] - B[1]); dn = math.hypot(*d); d = (d[0] / dn, d[1] / dn)
        n = (-d[1], d[0])
        if (A[0] - B[0]) * n[0] + (A[1] - B[1]) * n[1] > 0: n = (-n[0], -n[1])
        p = (B[0] + n[0] * rj - cx, B[1] + n[1] * rj - cy); pd = p[0] * d[0] + p[1] * d[1]
        tt = -pd + math.sqrt(pd * pd - (p[0] ** 2 + p[1] ** 2) + (R + rj) ** 2)
        F = (B[0] + n[0] * rj + d[0] * tt, B[1] + n[1] * rj + d[1] * tt)
        K = _deg(F[0] - cx, F[1] - cy); phK = _deg(cx - F[0], cy - F[1]); phL = _deg(-n[0], -n[1])
        fl_ = arc_nodes(F[0], F[1], rj, phL, phL + ((phK - phL + 180) % 360 - 180))
        while K < aA: K += 360
        return [arc1, [tipn], fl_, arc_nodes(cx, cy, R, K, a_to)]
    if t == 'spike':
        # a small straight-sided tail whose roots blend into the circle with concave fillets (rj): tangent joins
        # on both sides, no cusp at the roots, and short enough that the circle reads as an o first.
        th, dl, L, fl, rj = P['tang'], P['tw'], P['tl'], P.get('tflick', 0.0), P['rj']
        ta = math.radians(th + fl); tip = (cx + (R + L) * math.cos(ta), cy + (R + L) * math.sin(ta))
        A = (cx + R * math.cos(math.radians(th - dl / 2)), cy + R * math.sin(math.radians(th - dl / 2)))
        B = (cx + R * math.cos(math.radians(th + dl / 2)), cy + R * math.sin(math.radians(th + dl / 2)))
        def fil(P0, Other):
            d = (tip[0] - P0[0], tip[1] - P0[1]); dn = math.hypot(*d); d = (d[0] / dn, d[1] / dn)
            n = (-d[1], d[0])
            if (Other[0] - P0[0]) * n[0] + (Other[1] - P0[1]) * n[1] > 0: n = (-n[0], -n[1])
            p = (P0[0] + n[0] * rj - cx, P0[1] + n[1] * rj - cy); pd = p[0] * d[0] + p[1] * d[1]
            tt = -pd + math.sqrt(pd * pd - (p[0] ** 2 + p[1] ** 2) + (R + rj) ** 2)
            F = (P0[0] + n[0] * rj + d[0] * tt, P0[1] + n[1] * rj + d[1] * tt)
            K = _deg(F[0] - cx, F[1] - cy)                 # circle tangent angle (from C)
            phK = _deg(cx - F[0], cy - F[1]); phL = _deg(-n[0], -n[1])
            return F, K, phK, phL
        F1, K1, phK1, phL1 = fil(A, B); F2, K2, phK2, phL2 = fil(B, A)
        norm = lambda x: (x + 180) % 360 - 180
        f1 = arc_nodes(F1[0], F1[1], rj, phK1, phK1 + norm(phL1 - phK1))
        f2 = arc_nodes(F2[0], F2[1], rj, phL2, phL2 + norm(phK2 - phL2))
        while K1 < a_from: K1 += 360
        while K2 < K1: K2 += 360
        return [arc_nodes(cx, cy, R, a_from, K1), f1, [[tip[0], tip[1], 0, 0, 0, 0]], f2, arc_nodes(cx, cy, R, K2, a_to)]
    # spur: a short tail with tangent joins on both sides
    th, dl, L, fl = P['tang'], P['tw'], P['tl'], P.get('tflick', 0.0)
    A_ = th - dl / 2; B_ = th + dl / 2
    ta = math.radians(th + fl); tip = (cx + (R + L) * math.cos(ta), cy + (R + L) * math.sin(ta))
    arc1 = arc_nodes(cx, cy, R, a_from, A_); arc2 = arc_nodes(cx, cy, R, B_, a_to)
    A = arc1[-1]; B = arc2[0]
    # each side: one cubic that leaves the circle along its tangent (G1 join) and runs into a sharp tip
    aa, bb = math.radians(A_), math.radians(B_)
    kA = P.get('tk', 0.5) * math.hypot(tip[0] - A[0], tip[1] - A[1]); kB = P.get('tk', 0.5) * math.hypot(tip[0] - B[0], tip[1] - B[1])
    A[4], A[5] = -math.sin(aa) * kA, math.cos(aa) * kA          # along the clockwise tangent at A
    B[2], B[3] = math.sin(bb) * kB, -math.cos(bb) * kB          # backwards along the clockwise tangent at B
    ti = P.get('tipk', 0.0)                                      # optional tip handles towards the circle centre
    ux, uy = cx - tip[0], cy - tip[1]; un = math.hypot(ux, uy); ux, uy = ux / un * ti * L, uy / un * ti * L
    tipn = [tip[0], tip[1], ux, uy, ux, uy]
    return [arc1, [tipn], arc2]

def bubble_nodes(P, slit=True):
    """Closed outline. With slit=False the plain bubble (used under the motion's halo)."""
    cx, cy, R = P['cx'], P['cy'], P['R']
    if not slit:
        ch = _tail_chain(P, 0, 360)
        return join(*ch)
    top, bot = _mouth(P)
    rf = P['rf']
    fb = arc_nodes(bot['F'][0], bot['F'][1], rf, -90, bot['ac'])
    ft = arc_nodes(top['F'][0], top['F'][1], rf, top['ac'], 90)
    chain = _tail_chain(P, bot['ac'], top['ac'] + 360)
    rs = P['h'] / 2 + P['g']; xs = P['xL'] + P['h'] / 2
    slot = arc_nodes(xs, P['py'], rs, 270, 90)
    return join(fb, *chain, ft, slot)

def ring_nodes(P):
    """The moat as a solid pill around the line: on light grounds it is painted paper so the line never touches the ground."""
    return stadium(P['xL'] - P['g'], P['xR'] + P['g'], P['py'], P['h'] + 2 * P['g'])

def tail_tip(P):
    a = math.radians(P['tang'] + P.get('tflick', 0.0)); L = P['tl']
    return (P['cx'] + (P['R'] + L) * math.cos(a), P['cy'] + (P['R'] + L) * math.sin(a))

def pill_nodes(P, x0=None, x1=None):
    return stadium(P['xL'] if x0 is None else x0, P['xR'] if x1 is None else x1, P['py'], P['h'])

def grad(pid, P, cols=G_LIGHT):
    return lgu(pid, cols[0], cols[1], P['xL'], 0, P['xR'], 0)

# ---------- placement ----------
LEN = ('cx', 'cy', 'xL', 'xR', 'py')
def transform(P, k=1.0, dx=0.0, dy=0.0, o=512):
    Q = dict(P)
    Q['cx'] = o + (P['cx'] - o) * k + dx; Q['xL'] = o + (P['xL'] - o) * k + dx; Q['xR'] = o + (P['xR'] - o) * k + dx
    Q['cy'] = o + (P['cy'] - o) * k + dy; Q['py'] = o + (P['py'] - o) * k + dy
    for key in ('R', 'h', 'g', 'rf', 'rc', 'tl', 'rj', 'rt'):
        if key in P: Q[key] = P[key] * k
    return Q

def mark_svg_body(P, bub='#000', pill='#000'):
    return f'<path d="{to_d(bubble_nodes(P))}" fill="{bub}"/><path d="{to_d(pill_nodes(P))}" fill="{pill}"/>'

def bounds(P):
    b = bbox(bubble_nodes(P)); p = bbox(pill_nodes(P))
    return min(b[0], p[0]), min(b[1], p[1]), max(b[2], p[2]), max(b[3], p[3])

def measures(P, n=256):
    """bbox centre, ink centroid, ink cover (share of the 1024 square) from a raster."""
    from kit import png, wrap
    im = png(wrap(mark_svg_body(P)), n); a = im.split()[-1]; px = a.load(); s = 1024 / n
    sx = sy = tot = 0
    for y in range(n):
        for x in range(n):
            v = px[x, y]
            if v: sx += x * v; sy += y * v; tot += v
    b = bounds(P)
    return dict(bbox=b, bc=((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), cen=((sx / tot + .5) * s, (sy / tot + .5) * s),
                cover=tot / 255 / (n * n), longest=max(b[2] - b[0], b[3] - b[1]))

WB = 0.5  # optical centre = mean of bbox centre and ink centroid (set rule, round 3)
def optical(m): return (WB * m['bc'][0] + (1 - WB) * m['cen'][0], WB * m['bc'][1] + (1 - WB) * m['cen'][1])

def fit(P, longest=600, fix=None):
    """Scale so the longest side is `longest`, set the fixed measures (bar, moat, fillet) in final units,
    then put the optical centre on (512, 512)."""
    m = measures(P); Q = transform(P, longest / m['longest'])
    if fix: Q.update(fix)
    for _ in range(3):
        oc = optical(measures(Q)); Q = transform(Q, 1, 512 - oc[0], 512 - oc[1])
    return Q

def max_radius(P, c=512, ring=False):
    pts = []
    for nodes in (bubble_nodes(P), ring_nodes(P) if ring else pill_nodes(P)):
        for i in range(len(nodes)):
            a, b = nodes[i], nodes[(i + 1) % len(nodes)]
            for t in [j / 24 for j in range(25)]:
                u = 1 - t
                x = u**3*a[0] + 3*u*u*t*(a[0]+a[4]) + 3*u*t*t*(b[0]+b[2]) + t**3*b[0]
                y = u**3*a[1] + 3*u*u*t*(a[1]+a[5]) + 3*u*t*t*(b[1]+b[3]) + t**3*b[1]
                pts.append(math.hypot(x - c, y - c))
    return max(pts)

def fit_in_circle(P, r, fix=None, ring=False):
    """Scale the (already optically centred) mark about (512,512) so every point sits inside radius r.
    fix: measures to hold in layer units afterwards (e.g. a wider moat for the themed mono layer)."""
    k = 1.0; Q = P
    for _ in range(4):
        k *= r / max_radius(Q, ring=ring); Q = transform(P, k)
        if fix: Q.update(fix)
    return Q, k
