"""One loop, round 2 geometry. The loop is a true circle (the 'o' of solo/yolo). The thread runs in on a
straight tangent, goes round the circle, leaves on the other tangent, crosses OVER its own way in, dips and
climbs out to the right (a tick) and throws the sun.

All numbers are px on the 1024 grid. Lengths of the drawing (tail, bend...) are given in units of R, and R is
solved so the longest side of the ink is exactly `box`. Stroke, sun and gaps stay fixed in px.

Knot gap: the first pass (the way in) is cut where the way out crosses over it. Each cut is square to the
under-strand and placed by bisection so that the clear distance from the cut piece to the over-strand's edge
is exactly gap (measured, both sides). Open variant: no crossing; the thread starts on the circle, a clear
`open_gap` past the way out."""
import math
import numpy as np

def build(segs, h0, step=0.5):
    """segs: ('L', length) | ('A', radius, turn_deg). h0: start heading (deg, screen coords, 0 = right,
    negative = up). Returns dense centreline (N,2) starting at 0,0."""
    x = y = 0.0; th = math.radians(h0); pts = [(0.0, 0.0)]
    for sg in segs:
        if sg[0] == 'L':
            a = sg[1]; m = max(2, int(a/step))
            for k in range(1, m+1): pts.append((x+math.cos(th)*a*k/m, y+math.sin(th)*a*k/m))
            x, y = pts[-1]
        elif abs(sg[2]) > 1e-9:
            r, turn = sg[1], math.radians(sg[2]); m = max(4, int(abs(turn)*r/step)); sgn = 1 if turn > 0 else -1
            cx = x - sgn*r*math.sin(th); cy = y + sgn*r*math.cos(th)
            for k in range(1, m+1):
                t = th+turn*k/m; pts.append((cx+sgn*r*math.sin(t), cy-sgn*r*math.cos(t)))
            x, y = pts[-1]; th += turn
    return np.array(pts)

def arclen(P): return np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

def at(P, S, s):
    return np.array([np.interp(s, S, P[:, 0]), np.interp(s, S, P[:, 1])])

def tangent(P, S, s, h=1.0):
    v = at(P, S, min(s+h, S[-1]))-at(P, S, max(s-h, 0)); return v/np.linalg.norm(v)

def seg_dist(X, A, B):
    """distance from points X (n,2) to polyline segments A->B (m,2) -> (n,) min."""
    AB = B-A; L2 = (AB**2).sum(1); L2[L2 == 0] = 1e-9
    t = np.clip(((X[:, None, :]-A[None])*AB[None]).sum(2)/L2[None], 0, 1)
    proj = A[None]+t[..., None]*AB[None]
    return np.sqrt(((X[:, None, :]-proj)**2).sum(2)).min(1)

def piece_outline(P, S, s0, s1, sw, n=60, round0=False):
    """sample points on the outline of the stroke of P between arc lengths s0<s1, with BUTT ends
    (round0: the s0 end has a round cap)."""
    ss = np.linspace(s0, s1, n); C = np.stack([at(P, S, s) for s in ss])
    Tn = np.stack([tangent(P, S, s) for s in ss]); N = np.stack([-Tn[:, 1], Tn[:, 0]], 1)
    w = np.linspace(-sw/2, sw/2, 9)
    ends = [C[0]+N[0]*k for k in w]+[C[-1]+N[-1]*k for k in w]
    if round0:
        ends += [C[0]+(N[0]*math.cos(a)-Tn[0]*math.sin(a))*sw/2 for a in np.linspace(0, math.pi, 13)]
    return np.vstack([C+N*sw/2, C-N*sw/2, np.array(ends)])

def clearance(P, S, s0, s1, sw, over, round0=False):
    """clear gap between the under piece [s0,s1] (butt ends) and the over-strand's stroke edge."""
    X = piece_outline(P, S, s0, s1, sw, round0=round0)
    return float(seg_dist(X, over[:-1], over[1:]).min()-sw/2)

def solve_cut(P, S, sP, sw, over, gap, side, win, round0=False):
    """side=-1: piece is [sP-win, s] (before the crossing); +1: piece is [s, sP+win]. Bisect s."""
    lo, hi = (sP-win, sP) if side < 0 else (sP, sP+win)
    for _ in range(40):
        m = (lo+hi)/2
        c = clearance(P, S, sP-win, m, sw, over) if side < 0 else clearance(P, S, m, sP+win, sw, over, round0)
        if side < 0:
            lo, hi = (m, hi) if c > gap else (lo, m)
        else:
            lo, hi = (lo, m) if c > gap else (m, hi)
    return (lo+hi)/2

DEFAULT = dict(phi=42, stub=56, past=0.2, bend=0.5, climb=38, tail=0.9, sw=80, r=58, sun_gap=34,
               gap=32, box=600, open=False, open_gap=56, rot=0.0, cx=512, cy=512, opt=0.5,
               bow=0.0, bow_len=0.6, lift=0.0)
# round 3: bow (deg) = extra turn of the exit after the crossing, spread over an arc of bow_len*R, so the exit
# is no longer a rigid straight handle; lift (px) = the sun's centre sits this far off the tip's tangent line.

def mark(**kw):
    """Returns dict(Q, S, pieces=[(s0,s1,cap)], sw, c, r, L, R, s_start, info).
    phi: the two strands run at +-phi to the horizontal, so the acute crossing angle is 2*phi and the loop
    sits in the obtuse angle; the circle keeps 360-2*phi degrees of its ring.
    stub: visible length (px) of the way in beyond its cut. Lengths past/bend/tail are in units of R."""
    p = dict(DEFAULT); p.update(kw)
    phi, sw, r = p['phi'], p['sw'], p['r']
    lead = 4.5*sw                                       # long enough; trimmed to the stub after the cut
    def raw(R):
        t = R*math.tan(math.radians(phi))               # tangent length P -> circle
        segs = [('L', lead+t), ('A', R, -(360-2*phi)), ('L', t+p['past']*R),
                ('A', p['bend']*R, -(phi+p['climb']))]
        if p['bow']:
            segs.append(('A', p['bow_len']*R/math.radians(abs(p['bow'])), p['bow']))
        segs.append(('L', p['tail']*R))
        Q = build(segs, -phi)
        if p['rot']:
            a = math.radians(p['rot']); Rm = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            Q = Q@Rm.T
        S = arclen(Q); sP1 = lead; sP2 = lead+2*t+R*math.radians(360-2*phi)
        return Q, S, sP1, sP2
    def sunc(Q, S):
        d = tangent(Q, S, S[-1]-1.5); D = sw/2+p['sun_gap']+r
        a = math.asin(max(-1, min(1, p['lift']/D)))
        n = np.array([d[1], -d[0]])                     # normal pointing 'up' on screen for a rightward exit
        if n[1] > 0: n = -n
        return Q[-1]+(d*math.cos(a)+n*math.sin(a))*D
    def ink_box(Q, S, s0, c):
        V = Q[S >= s0]
        ink = np.vstack([V-sw/2, V+sw/2, V+[sw/2, -sw/2], V+[-sw/2, sw/2], c-r, c+r])
        return ink.min(0), ink.max(0)
    R = 150.0; s_start = lead-2*sw
    for _ in range(3):
        lo, hi = 40.0, 400.0
        for _ in range(40):
            R = (lo+hi)/2; Q, S, sP1, sP2 = raw(R); c = sunc(Q, S)
            mn, mx = ink_box(Q, S, s_start, c)
            if max(mx-mn) > p['box']: hi = R
            else: lo = R
        Q, S, sP1, sP2 = raw(R)
        over = np.stack([at(Q, S, s) for s in np.linspace(sP2-2.2*sw, sP2+2.2*sw, 80)])
        if p['open']:
            s_start = solve_cut(Q, S, sP1, sw, over, p['open_gap'], +1, win=2.5*sw, round0=True)
        else:
            a = solve_cut(Q, S, sP1, sw, over, p['gap'], -1, win=2.5*sw)
            b = solve_cut(Q, S, sP1, sw, over, p['gap'], +1, win=2.5*sw)
            s_start = a-p['stub']
    info = {}
    if p['open']:
        pieces = [(s_start, S[-1], 'round')]
        info['open_gap_px'] = clearance(Q, S, s_start, sP1+2.5*sw, sw, over, True)
    else:
        info['gap_in_px'] = clearance(Q, S, a-2*sw, a, sw, over)
        info['gap_out_px'] = clearance(Q, S, b, b+2.5*sw, sw, over)
        info['cut_from_crossing_px'] = (sP1-a, b-sP1)
        k = max(a-sw*0.6, s_start)
        pieces = [(s_start, k, 'round'), (k, a, 'butt'), (b, b+sw*0.6, 'butt'), (b+sw*0.6, S[-1], 'round')]
    c = sunc(Q, S)
    mn, mx = ink_box(Q, S, s_start, c)
    V = Q[S >= s_start]; m_line = sw*(S[-1]-s_start); m_sun = math.pi*r*r
    cen = (V.mean(0)*m_line+c*m_sun)/(m_line+m_sun)
    bb = (mn+mx)/2; o = bb*(1-p['opt'])+cen*p['opt']
    off = np.array([p['cx'], p['cy']])-o
    Q = Q+off; c = c+off; mn = mn+off; mx = mx+off
    info.update(R=round(R, 2), box=(mx-mn).round(1).tolist(), bbox_centre=((mn+mx)/2).round(1).tolist(),
                centroid=(cen+off).round(1).tolist(), crossing_angle=2*phi,
                ring_kept_deg=360-2*phi, knot_depth_px=round(R/math.cos(math.radians(phi))-R, 1))
    return dict(Q=Q, S=S, pieces=pieces, sw=sw, c=c, r=r, L=S[-1], R=R, s_start=s_start, info=info, p=p,
                s_cross=(sP1, sP2))
def piece_d(g, s0, s1, step=None):
    """SVG path for the centreline between s0 and s1: line + arc runs, emitted as cubic beziers via
    a dense Catmull-Rom (exact enough at 1024)."""
    Q, S = g['Q'], g['S']; n = max(2, int((s1-s0)/24)+1)
    ss = np.linspace(s0, s1, n+1); X = np.stack([at(Q, S, s) for s in ss])
    Tn = np.stack([tangent(Q, S, s) for s in ss])*((s1-s0)/n)
    f = lambda v: f'{v[0]:.1f} {v[1]:.1f}'
    d = 'M'+f(X[0])
    for i in range(n): d += f' C{f(X[i]+Tn[i]/3)} {f(X[i+1]-Tn[i+1]/3)} {f(X[i+1])}'
    return d
