"""Small bezier toolkit for the monoline wordmark: arcs as cubics, stroke outlining with round caps,
orientation, bbox, SVG path output. Coordinates are y-down, baseline at y=0, units: x-height = 500."""
import math

K = 0.5522847498

def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def bez(c, t):
    p0, p1, p2, p3 = c; u = 1 - t
    return (u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
            u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1])

def dbez(c, t):
    p0, p1, p2, p3 = c; u = 1 - t
    return (3*u*u*(p1[0]-p0[0]) + 6*u*t*(p2[0]-p1[0]) + 3*t*t*(p3[0]-p2[0]),
            3*u*u*(p1[1]-p0[1]) + 6*u*t*(p2[1]-p1[1]) + 3*t*t*(p3[1]-p2[1]))

def ddbez(c, t):
    p0, p1, p2, p3 = c; u = 1 - t
    return (6*u*(p2[0]-2*p1[0]+p0[0]) + 6*t*(p3[0]-2*p2[0]+p1[0]),
            6*u*(p2[1]-2*p1[1]+p0[1]) + 6*t*(p3[1]-2*p2[1]+p1[1]))

def split(c, t):
    p0, p1, p2, p3 = c
    a = lerp(p0, p1, t); b = lerp(p1, p2, t); cc = lerp(p2, p3, t)
    d = lerp(a, b, t); e = lerp(b, cc, t); f = lerp(d, e, t)
    return (p0, a, d, f), (f, e, cc, p3)

def line(a, b):
    return (a, lerp(a, b, 1/3), lerp(a, b, 2/3), b)

def arc(cx, cy, rx, ry, a0, a1):
    """Elliptical arc from angle a0 to a1 (radians, y-down so +angle turns clockwise on screen)."""
    n = max(1, int(math.ceil(abs(a1 - a0) / (math.pi / 2) - 1e-9)))
    out = []; da = (a1 - a0) / n; k = 4/3 * math.tan(da / 4)
    for i in range(n):
        t0 = a0 + i*da; t1 = t0 + da
        p0 = (cx + rx*math.cos(t0), cy + ry*math.sin(t0)); p3 = (cx + rx*math.cos(t1), cy + ry*math.sin(t1))
        p1 = (p0[0] - k*rx*math.sin(t0), p0[1] + k*ry*math.cos(t0))
        p2 = (p3[0] + k*rx*math.sin(t1), p3[1] - k*ry*math.cos(t1))
        out.append((p0, p1, p2, p3))
    return out

def ellipse(cx, cy, rx, ry):
    return arc(cx, cy, rx, ry, 0, 2*math.pi)

def unit(v):
    l = math.hypot(*v) or 1e-9; return (v[0]/l, v[1]/l)

def normal(c, t):
    d = dbez(c, t)
    if math.hypot(*d) < 1e-6:  # degenerate handle: nudge
        d = dbez(c, min(max(t, 0.001), 0.999))
    tx, ty = unit(d); return (-ty, tx)

def offset_cubic(c, d, pieces=8):
    """Approximate offset of a cubic by distance d (Tiller-Hanson style with curvature-scaled handles)."""
    out = []
    rest = c
    for i in range(pieces):
        t = 1 / (pieces - i)
        if i < pieces - 1: piece, rest = split(rest, t)
        else: piece = rest
        p0, p1, p2, p3 = piece
        n0 = normal(piece, 0); n3 = normal(piece, 1)
        def kappa(tt):
            d1 = dbez(piece, tt); d2 = ddbez(piece, tt)
            den = (d1[0]**2 + d1[1]**2) ** 1.5 or 1e-9
            return (d1[0]*d2[1] - d1[1]*d2[0]) / den
        # with n = rotate(+90) of tangent, offset along +n scales tangent length by (1 - d*kappa) in y-down coords
        s0 = 1 - d*kappa(0); s3 = 1 - d*kappa(1)
        q0 = (p0[0] + n0[0]*d, p0[1] + n0[1]*d); q3 = (p3[0] + n3[0]*d, p3[1] + n3[1]*d)
        q1 = (q0[0] + (p1[0]-p0[0])*s0, q0[1] + (p1[1]-p0[1])*s0)
        q2 = (q3[0] + (p2[0]-p3[0])*s3, q3[1] + (p2[1]-p3[1])*s3)
        out.append((q0, q1, q2, q3))
    return out

def reverse(chain):
    return [(c[3], c[2], c[1], c[0]) for c in reversed(chain)]

def stroke_open(chain, w, pieces=8):
    """Outline an open centreline (list of cubics) with width w and round caps. Returns a closed chain."""
    h = w / 2
    left = []; right = []
    for c in chain:
        left += offset_cubic(c, h, pieces); right += offset_cubic(c, -h, pieces)
    pe = chain[-1][3]; ne = normal(chain[-1], 1); ae = math.atan2(ne[1], ne[0])
    ps = chain[0][0]; ns = normal(chain[0], 0); as_ = math.atan2(ns[1], ns[0])
    endcap = arc(pe[0], pe[1], h, h, ae, ae - math.pi)
    startcap = arc(ps[0], ps[1], h, h, as_ + math.pi, as_)
    out = left + endcap + reverse(right) + startcap
    return snap(out)

def snap(chain):
    """Force exact continuity between consecutive segments."""
    out = []
    for i, c in enumerate(chain):
        nxt = chain[(i+1) % len(chain)]
        out.append((c[0], c[1], c[2], nxt[0]))
    return out

def samples(chain, n=24):
    pts = []
    for c in chain:
        for i in range(n): pts.append(bez(c, i/n))
    return pts

def area(chain):
    p = samples(chain); s = 0
    for i in range(len(p)):
        x0, y0 = p[i]; x1, y1 = p[(i+1) % len(p)]; s += x0*y1 - x1*y0
    return s / 2

def orient(chain, positive=True):
    a = area(chain)
    return chain if (a > 0) == positive else reverse(chain)

def bbox(chains):
    xs = []; ys = []
    for ch in chains:
        for x, y in samples(ch, 32): xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)

def transform(chain, s=1.0, dx=0.0, dy=0.0):
    f = lambda p: (p[0]*s + dx, p[1]*s + dy)
    return [tuple(f(p) for p in c) for c in chain]

def to_d(chains, prec=2):
    fmt = lambda v: (f'{v:.{prec}f}').rstrip('0').rstrip('.') if '.' in f'{v:.{prec}f}' else f'{v:.{prec}f}'
    out = []
    for ch in chains:
        p0 = ch[0][0]; seg = [f'M{fmt(p0[0])} {fmt(p0[1])}']
        for c in ch:
            if c[1] == lerp(c[0], c[3], 1/3) and c[2] == lerp(c[0], c[3], 2/3):
                seg.append(f'L{fmt(c[3][0])} {fmt(c[3][1])}')
            else:
                seg.append('C' + ' '.join(f'{fmt(p[0])} {fmt(p[1])}' for p in c[1:]))
        seg.append('Z'); out.append(''.join(seg))
    return ''.join(out)

def centreline_d(chain, prec=2):
    p0 = chain[0][0]; seg = [f'M{p0[0]:.{prec}f} {p0[1]:.{prec}f}']
    for c in chain: seg.append('C' + ' '.join(f'{p[0]:.{prec}f} {p[1]:.{prec}f}' for p in c[1:]))
    return ''.join(seg)


def offset_cubic_var(c, d0, d1, pieces=8, ease=None):
    """Offset of a cubic by a distance that runs from d0 (t=0) to d1 (t=1); ease maps t->0..1 (default linear)."""
    ease = ease or (lambda t: t)
    out = []; rest = c
    for i in range(pieces):
        ta = i / pieces; tb = (i + 1) / pieces
        t = 1 / (pieces - i)
        if i < pieces - 1: piece, rest = split(rest, t)
        else: piece = rest
        da = d0 + (d1 - d0) * ease(ta); db = d0 + (d1 - d0) * ease(tb)
        p0, p1, p2, p3 = piece
        n0 = normal(piece, 0); n3 = normal(piece, 1)
        def kappa(tt):
            q1 = dbez(piece, tt); q2 = ddbez(piece, tt)
            den = (q1[0]**2 + q1[1]**2) ** 1.5 or 1e-9
            return (q1[0]*q2[1] - q1[1]*q2[0]) / den
        s0 = 1 - da*kappa(0); s3 = 1 - db*kappa(1)
        q0 = (p0[0] + n0[0]*da, p0[1] + n0[1]*da); q3 = (p3[0] + n3[0]*db, p3[1] + n3[1]*db)
        # the change of offset along the piece tilts the edge: add it to the handles
        L0 = math.dist(p0, p1) or 1e-9; L3 = math.dist(p2, p3) or 1e-9
        dd = (db - da) / 3
        q1 = (q0[0] + (p1[0]-p0[0])*s0 + n0[0]*dd, q0[1] + (p1[1]-p0[1])*s0 + n0[1]*dd)
        q2 = (q3[0] + (p2[0]-p3[0])*s3 - n3[0]*dd, q3[1] + (p2[1]-p3[1])*s3 - n3[1]*dd)
        out.append((q0, q1, q2, q3))
    return out

def stroke_var(chain, plus, minus, cap_start=True, cap_end=True, pieces=8, ease=None):
    """Outline an open centreline whose +normal half-width is plus[i]=(d0,d1) per cubic and -normal half-width
    minus[i]=(d0,d1). Round caps where asked (they need equal half-widths at that end); otherwise a straight end."""
    left = []; right = []
    for c, (a0, a1), (b0, b1) in zip(chain, plus, minus):
        left += offset_cubic_var(c, a0, a1, pieces, ease if a0 != a1 else None)
        right += offset_cubic_var(c, -b0, -b1, pieces, ease if b0 != b1 else None)
    pe = chain[-1][3]; ps = chain[0][0]
    if cap_end:
        ne = normal(chain[-1], 1); ae = math.atan2(ne[1], ne[0]); h = plus[-1][1]
        endcap = arc(pe[0], pe[1], h, h, ae, ae - math.pi)
    else:
        endcap = [line(left[-1][3], right[-1][3])]
    if cap_start:
        ns = normal(chain[0], 0); as_ = math.atan2(ns[1], ns[0]); h = plus[0][0]
        startcap = arc(ps[0], ps[1], h, h, as_ + math.pi, as_)
    else:
        startcap = [line(right[0][0], left[0][0])]
    return snap(left + endcap + reverse(right) + startcap)


# ---- round 3: offsets given as smooth functions of normalised arc length along the whole chain
def _arclens(chain, n=24):
    out = []
    for c in chain:
        L = 0.0; p = c[0]
        for i in range(1, n + 1):
            q = bez(c, i / n); L += math.dist(p, q); p = q
        out.append(L)
    return out

def subdivide(chain, k):
    out = []
    for c in chain:
        rest = c
        for i in range(k):
            t = 1 / (k - i)
            if i < k - 1:
                piece, rest = split(rest, t); out.append(piece)
            else:
                out.append(rest)
    return out

def stroke_profile(chain, f_plus, f_minus, k=6, cap_start=True, cap_end=True):
    """Outline an open centreline whose half-widths on the +normal / -normal side are f_plus(s) / f_minus(s),
    s = normalised arc length 0..1 along the whole chain. Each cubic is cut into k pieces with linear offsets."""
    sub = subdivide(chain, k); L = _arclens(sub); tot = sum(L); acc = 0.0
    plus = []; minus = []
    for l in L:
        s0 = acc / tot; s1 = (acc + l) / tot; acc += l
        plus.append((f_plus(s0), f_plus(s1))); minus.append((f_minus(s0), f_minus(s1)))
    return stroke_var(sub, plus, minus, cap_start=cap_start, cap_end=cap_end, pieces=2)

def taper(full, end, s0, s1=1.0):
    """half-width profile: `full` until s0, then a cosine ease to `end` at s1."""
    def f(s):
        if s <= s0: return full
        u = min((s - s0) / (s1 - s0), 1.0)
        return full + (end - full) * (0.5 - 0.5 * math.cos(math.pi * u))
    return f

def dip(full, low, s_mid, half):
    """half-width profile: `full`, easing down to `low` at s_mid and back over +-half (cosine)."""
    def f(s):
        u = abs(s - s_mid) / half
        if u >= 1: return full
        return low + (full - low) * (0.5 - 0.5 * math.cos(math.pi * u))
    return f
