"""Cheer (round 3): geometry and painting for the mark.

The glyph is a person with arms up, written with a pen:
  tick   short arm L -> V, long arm V -> R: one continuous stroke (the tick = a kept promise)
  stem   the body, V -> S
  head   a solid sun in the crook of the arms
Round 3 construction: the body is ONE closed outline, the union of three round-capped strokes of the SAME width
that meet at V, with a true tangent fillet in each of the three concave corners (crotch radius `rf_top`, the two
lower shoulders `rf_low`). Every straight edge runs exactly w/2 from its centreline, so the stroke is uniform and
the edges are tangent into the fillets: no notch, no bulge.
Local coordinates: V at (0,0), y grows downwards (SVG). Arm angles are degrees above horizontal.
"""
import math, sys
sys.path.insert(0, '/home/user/logo2/kit')
from kit import T, png, lgu, W, C, ANDROID_SAFE_R  # noqa: F401

# ---------------------------------------------------------------- palette (ROUND3 set decisions)
INK, BONE = T['paper900'], '#f6f4ef'
GROUNDS = dict(cream=('#f6f4ef', '#ebe4d6'), amber=('#fdd086', '#fbad41'), night=('#26241f', '#0e0d0b'),
               black=('#000000', '#000000'))
HEAD = dict(light='#ff7b02', night='#fbc157')   # the head is a SOLID sun: tangerine on light grounds, sun on night
TINT_HERO, TINT_SECOND = '#ffffff', '#a0a0a0'   # tinted: figure 255 (hero), head 160

# ---------------------------------------------------------------- parameters
# Absolute values (w, r, gap, rf_top, rf_low) are FINAL px on the 1024 icon; fit() solves the raw scale for them.
FINAL = dict(w=80, r=92, gap=45, rf_top=40, rf_low=34, a=34, la=214, b=63, lb=360, stem=212, lean=8)
SMALL = dict(w=92, r=94, gap=56, rf_top=36, rf_low=30, a=34, la=236, b=63, lb=338, stem=196, lean=8)   # <=40 px cut
ABS = ('w', 'r', 'gap', 'rf_top', 'rf_low')
PTS = ('L', 'V', 'R', 'S', 'H')

def rot(p, deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return (p[0]*c - p[1]*s, p[0]*s + p[1]*c)

def geom(P):
    w = P['w']
    L = (-P['la']*math.cos(math.radians(P['a'])), -P['la']*math.sin(math.radians(P['a'])))
    R = (P['lb']*math.cos(math.radians(P['b'])), -P['lb']*math.sin(math.radians(P['b'])))
    S = (0.0, P['stem'])
    uL = (L[0]/P['la'], L[1]/P['la']); uR = (R[0]/P['lb'], R[1]/P['lb'])
    bx, by = uL[0]+uR[0], uL[1]+uR[1]; n = math.hypot(bx, by); bx, by = bx/n, by/n
    half = math.acos(max(-1, min(1, uL[0]*uR[0]+uL[1]*uR[1])))/2
    dd = (P['gap'] + P['r'] + w/2)/math.sin(half)          # equal perpendicular clearance to both arms
    H = (bx*dd, by*dd)
    g = dict(L=L, V=(0.0, 0.0), R=R, S=S, H=H, w=w, r=P['r'], gap=P['gap'], rf_top=P['rf_top'], rf_low=P['rf_low'])
    for k in PTS: g[k] = rot(g[k], P['lean'])
    return g

def xform(g, s, tx, ty):
    o = dict(g)
    for k in PTS: o[k] = (g[k][0]*s+tx, g[k][1]*s+ty)
    for k in ABS: o[k] = g[k]*s
    return o

# ---------------------------------------------------------------- the outline
def _ang(v): return math.atan2(v[1], v[0])
def _pt(o, ang, d): return (o[0]+math.cos(ang)*d, o[1]+math.sin(ang)*d)

def arms(g):
    """[(name, end, angle)] sorted by angle around V (screen coords: increasing angle = clockwise on screen)."""
    V = g['V']; out = []
    for k in ('L', 'R', 'S'):
        E = g[k]; out.append((k, E, _ang((E[0]-V[0], E[1]-V[1]))))
    return sorted(out, key=lambda t: t[2])

def corners(g):
    """One tangent fillet per concave corner, between arm k (its +90 edge) and arm k+1 (its -90 edge)."""
    V = g['V']; hw = g['w']/2; A = arms(g); out = []
    for i in range(3):
        (nk, Ek, pk), (nj, Ej, pj) = A[i], A[(i+1) % 3]
        if pj <= pk: pj += 2*math.pi
        dl = pj - pk; assert dl < math.pi, 'corner wider than 180 deg'
        rf = g['rf_top'] if {nk, nj} == {'L', 'R'} else g['rf_low']
        bis = (pk+pj)/2
        Cf = _pt(V, bis, (hw+rf)/math.sin(dl/2))
        t = (hw+rf)/math.tan(dl/2)
        T1 = _pt(_pt(V, pk, t), pk+math.pi/2, hw)
        T2 = _pt(_pt(V, pj, t), pj-math.pi/2, hw)
        I = _pt(V, bis, hw/math.sin(dl/2))
        a1 = _ang((T1[0]-Cf[0], T1[1]-Cf[1])); a2 = _ang((T2[0]-Cf[0], T2[1]-Cf[1]))
        da = (a2-a1+math.pi) % (2*math.pi) - math.pi
        out.append(dict(k=nk, j=nj, pk=pk, pj=pj, C=Cf, T1=T1, T2=T2, I=I, rf=rf, a1=a1, da=da, t=t,
                        len_k=math.dist(V, Ek), len_j=math.dist(V, Ej)))
    return out

def f(v): return f'{v:.2f}'
def P_(p): return f'{f(p[0])} {f(p[1])}'

def outline_d(g):
    """Closed SVG path of the body: edges, end caps, fillets."""
    A = arms(g); K = corners(g); hw = g['w']/2
    for c in K: assert c['t'] < min(c['len_k'], c['len_j']) - hw, 'fillet runs off an arm'
    d = f'M{P_(K[-1]["T2"])}'
    for i, (n, E, p) in enumerate(A):
        m_out = _pt(E, p-math.pi/2, hw); tip = _pt(E, p, hw); p_out = _pt(E, p+math.pi/2, hw)
        d += f' L{P_(m_out)} A{f(hw)} {f(hw)} 0 0 1 {P_(tip)} A{f(hw)} {f(hw)} 0 0 1 {P_(p_out)}'
        c = K[i]
        d += f' L{P_(c["T1"])} A{f(c["rf"])} {f(c["rf"])} 0 0 {1 if c["da"] > 0 else 0} {P_(c["T2"])}'
    return d + ' Z'

def fillet_pieces(g, overlap=1.5):
    """The three fillet regions as polygons (for the motion, which draws the body as strokes), each pushed
    `overlap` px into its strokes so no hairline seam shows."""
    V = g['V']; out = []
    for c in corners(g):
        arc = [_pt(c['C'], c['a1']+c['da']*i/24, c['rf']) for i in range(25)]
        a_in = _pt(c['T1'], c['pk']+math.pi/2, -overlap); b_in = _pt(c['T2'], c['pj']-math.pi/2, -overlap)
        out.append([V, a_in] + arc + [b_in])
    return out

def poly_d(pts): return 'M' + ' L'.join(P_(p) for p in pts) + ' Z'

# ---------------------------------------------------------------- measures
def _seg_dist(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; L2 = dx*dx+dy*dy or 1e-9
    t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L2))
    return math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)

def head_gaps(g):
    """Clear space between the head's edge and each stroke's edge."""
    return {k: round(_seg_dist(g['H'], g['V'], g[k]) - g['w']/2 - g['r'], 1) for k in ('L', 'R', 'S')}

def bbox(g):
    xs, ys = [], []; hw = g['w']/2
    for k in ('L', 'V', 'R', 'S'):
        xs += [g[k][0]-hw, g[k][0]+hw]; ys += [g[k][1]-hw, g[k][1]+hw]
    (hx, hy), r = g['H'], g['r']; xs += [hx-r, hx+r]; ys += [hy-r, hy+r]
    return min(xs), min(ys), max(xs), max(ys)

def _doc(body, defs='', size=W, vb=(0, 0, W, W)):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(str(v) for v in vb)}" width="{size}" height="{size}">'
            f'<defs>{defs}</defs>{body}</svg>')

def centroid(g):
    x0, y0, x1, y1 = bbox(g); s = 256/max(x1-x0, y1-y0)
    gg = xform(g, s, -x0*s+8, -y0*s+8)
    im = png(_doc(paint(gg, 'mono:#000'), size=280, vb=(0, 0, 280, 280)), 280)
    a = im.split()[-1]; px = a.load(); sx = sy = t = 0
    for y in range(280):
        for x in range(280):
            v = px[x, y]
            if v: sx += x*v; sy += y*v; t += v
    return ((sx/t-8)/s+x0, (sy/t-8)/s+y0)

def optical_centre(g):
    x0, y0, x1, y1 = bbox(g); cx, cy = centroid(g)
    return ((x0+x1)/2 + cx)/2, ((y0+y1)/2 + cy)/2

def place_icon(g, longest=600, cx=C, cy=C, lift=4):
    """Scale so the longest side is `longest`; put the optical centre (mean of bbox centre and ink centroid) on
    (cx, cy - lift)."""
    x0, y0, x1, y1 = bbox(g); s = longest/max(x1-x0, y1-y0)
    g1 = xform(g, s, 0, 0); ox, oy = optical_centre(g1)
    return xform(g1, 1, cx-ox, cy-oy-lift)

def fit(P, longest=600, lift=4):
    """Solve the raw sizes so that, once placed, the absolute values (stroke, head, gap, fillets) are exact."""
    Q = dict(P)
    for _ in range(16):
        g = place_icon(geom(Q), longest, lift=lift); s = g['w']/Q['w']
        for k in ABS: Q[k] = P[k]/s
    return place_icon(geom(Q), longest, lift=lift)

def max_radius(g, c=(C, C)):
    m = max(math.dist(g[k], c) + g['w']/2 for k in ('L', 'V', 'R', 'S'))
    for cc in corners(g):        # fillets sit inside the hull, but measure anyway
        for p in (cc['T1'], cc['T2']): m = max(m, math.dist(p, c))
    return max(m, math.dist(g['H'], c) + g['r'])

def center_in_circle(g, c=(C, C)):
    best = None
    for dx in range(-80, 81, 2):
        for dy in range(-80, 81, 2):
            m = max_radius(xform(g, 1, dx, dy), c)
            if best is None or m < best[0]: best = (m, dx, dy)
    return xform(g, 1, best[1], best[2])

def place_circle(g, R, c=(C, C)):
    """Centre in the circle (smallest enclosing radius), then scale about c so the farthest ink sits at R."""
    g1 = center_in_circle(xform(g, 1, c[0]-g['V'][0], c[1]-g['V'][1]), c)
    s = R/max_radius(g1, c)
    return xform(g1, s, c[0]*(1-s), c[1]*(1-s))

def ink_cover(g):
    im = png(_doc(paint(g, 'mono:#000')), 512); a = im.split()[-1]
    return sum(a.getdata())/255/512/512

# ---------------------------------------------------------------- colour + contrast
def colours(style, ground):
    """style: 'ink' (figure ink/bone, solid sun head), 'mono:#hex', 'tinted' (hero 255, head 160)."""
    if style.startswith('mono:'):
        c = style[5:]; return dict(body=c, head=c)
    if style == 'tinted':
        return dict(body=TINT_HERO, head=TINT_SECOND)
    if ground == 'night': return dict(body=BONE, head=HEAD['night'])
    return dict(body=INK, head=HEAD['light'])

def _lin(c):
    c = c/255; return c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4
def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def lum(rgbv): r, g_, b = (_lin(v) for v in rgbv); return 0.2126*r + 0.7152*g_ + 0.0722*b
def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la+0.05)/(lb+0.05)
def ground_at(ground, y):
    a, b = rgb(GROUNDS[ground][0]), rgb(GROUNDS[ground][1]); t = max(0, min(1, y/W))
    return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))

def contrast(g, ground, style='ink'):
    """Worst-case contrast of each element against the ground behind it (vertical gradient sampled over its span)."""
    c = colours(style, ground); x0, y0, x1, y1 = bbox(g)
    hy0, hy1 = g['H'][1]-g['r'], g['H'][1]+g['r']
    head = min(ratio(rgb(c['head']), ground_at(ground, y)) for y in (hy0, (hy0+hy1)/2, hy1))
    body = min(ratio(rgb(c['body']), ground_at(ground, y)) for y in (y0, (y0+y1)/2, y1))
    return dict(body=round(body, 2), head=round(head, 2))

# ---------------------------------------------------------------- svg
def stroke(d, col, w, cls='', extra=''):
    c = f' class="{cls}"' if cls else ''
    return (f'<path{c} d="{d}" fill="none" stroke="{col}" stroke-width="{f(w)}" stroke-linecap="round" '
            f'stroke-linejoin="round"{extra}/>')

def paint(g, style='ink', ground='cream', parts=('body', 'head')):
    """Mark only (no ground)."""
    c = colours(style, ground); out = ''
    if 'body' in parts:
        out += f'<path d="{outline_d(g)}" fill="{c["body"]}"/>'
    if 'head' in parts:
        (hx, hy), r = g['H'], g['r']
        out += f'<circle cx="{f(hx)}" cy="{f(hy)}" r="{f(r)}" fill="{c["head"]}"/>'
    return out

def bg_rect(ground, gid='bg'):
    a, b = GROUNDS[ground]
    return lgu(gid, a, b, 0, 0, 0, W) + f'<rect width="{W}" height="{W}" fill="url(#{gid})"/>'

def icon_svg(g, style='ink', ground='cream', bg=True, parts=('body', 'head')):
    return _doc((bg_rect(ground) if bg else '') + paint(g, style, ground, parts))

def bg_svg(ground): return _doc(bg_rect(ground))
