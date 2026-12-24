"""One loop: geometry. The thread is drawn the way a pen draws it: a heading that turns.
kappa(s) is a flat-topped window, so the loop is round (an 'o') and the crossing stays open.
All output is on the 1024 grid."""
import math, numpy as np

def tukey(u, alpha):
    w = np.ones_like(u)
    a = alpha/2
    m = u < a;   w[m] = 0.5*(1-np.cos(np.pi*u[m]/a))
    m = u > 1-a; w[m] = 0.5*(1-np.cos(np.pi*(1-u[m])/a))
    return w

def thread(lead=1.0, loop=3.2, tail=1.6, turn=360.0, alpha=0.7, skew=0.0, n=2400):
    """Centreline as (N,2) array, unit-free. lead/loop/tail are arc lengths.
    turn: total heading change in degrees (360 = legs parallel; >360 = exit climbs).
    skew: shifts where the curvature peaks inside the window (-0.3..0.3), makes the loop lean."""
    L = lead+loop+tail; s = np.linspace(0, L, n); ds = s[1]-s[0]
    u = np.clip((s-lead)/loop, 0, 1)
    if skew: u = np.clip(u + skew*np.sin(np.pi*u), 0, 1)
    k = tukey(u, alpha); k[(s < lead) | (s > lead+loop)] = 0
    k *= math.radians(turn)/(k.sum()*ds)
    th = -np.cumsum(k)*ds                    # turn 'left' = up on screen (y down)
    x = np.cumsum(np.cos(th))*ds; y = np.cumsum(np.sin(th))*ds
    return np.stack([x, y], 1)

def fit(P, box_w=None, box_h=None, cx=512, cy=512, scale=None, extra=None):
    """Scale/translate centreline so its bbox (plus extra points) is centred at cx,cy."""
    Q = P if extra is None else np.vstack([P, extra])
    mn, mx = Q.min(0), Q.max(0)
    if scale is None:
        sw = box_w/(mx[0]-mn[0]) if box_w else 1e9
        sh = box_h/(mx[1]-mn[1]) if box_h else 1e9
        scale = min(sw, sh)
    c = (mn+mx)/2
    return (P-c)*scale+np.array([cx, cy]), scale, c

def resample(P, n):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])], 1)

def to_bezier(P):
    """Catmull-Rom through P -> list of (p0,c1,c2,p1). Ends use mirrored tangents."""
    P = np.asarray(P); n = len(P); T = np.zeros_like(P)
    T[1:-1] = (P[2:]-P[:-2])/2; T[0] = P[1]-P[0]; T[-1] = P[-1]-P[-2]
    return [(P[i], P[i]+T[i]/3, P[i+1]-T[i+1]/3, P[i+1]) for i in range(n-1)], T

def path_d(P, nseg=40):
    Q = resample(P, nseg+1); segs, _ = to_bezier(Q)
    f = lambda p: f'{p[0]:.1f} {p[1]:.1f}'
    return 'M'+f(segs[0][0])+''.join(f' C{f(c1)} {f(c2)} {f(p1)}' for _, c1, c2, p1 in segs)

def length(P): return float(np.hypot(*np.diff(P, axis=0).T).sum())

def end_tangent(P, back=12):
    v = P[-1]-P[-back]; return v/np.linalg.norm(v)

def ribbon_outline(P, w_fn):
    """Variable-width stroke as a closed polygon path (for the brush study). w_fn(u)->width."""
    Q = resample(P, 400); u = np.linspace(0, 1, len(Q))
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([-T[:, 1], T[:, 0]], 1); w = np.array([w_fn(x) for x in u])[:, None]/2
    A = Q+N*w; B = Q-N*w
    pts = np.vstack([A, B[::-1]])
    return 'M'+' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)+' Z', Q, w[:, 0]

def crossing(P, min_sep=200):
    """First self-intersection of the centreline: returns (i, j, point) with i<j sample indices."""
    Q = P[::4]; best = None
    for i in range(len(Q)-1):
        a, b = Q[i], Q[i+1]
        for j in range(i+min_sep//4, len(Q)-1):
            c, d = Q[j], Q[j+1]
            den = (b[0]-a[0])*(d[1]-c[1])-(b[1]-a[1])*(d[0]-c[0])
            if abs(den) < 1e-12: continue
            t = ((c[0]-a[0])*(d[1]-c[1])-(c[1]-a[1])*(d[0]-c[0]))/den
            u = ((c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0]))/den
            if 0 <= t <= 1 and 0 <= u <= 1:
                return i*4, j*4, a+(b-a)*t
    return None

def arclen_idx(P):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

def split_gap(P, idx, gap):
    """Cut the centreline around sample idx, removing `gap` of arc length on each side.
    Returns (before, after)."""
    s = arclen_idx(P); s0 = s[idx]
    return P[s <= s0-gap], P[s >= s0+gap]

def arc_thread(R=1.0, phi=35.0, diag=0.55, bend=0.9, lead=0.6, tail=1.4, climb=0.0, n_per=1.0/400, lead_diag=False, bend2=None):
    """Built from lines and circular arcs, so it is exact and the stroke stays even.
    lead -> bend up by phi (radius bend) -> straight diagonal -> loop arc of (360-2phi) radius R
    -> straight diagonal -> bend down by (phi-climb) -> tail. climb (deg) lets the tail leave rising."""
    segs = [('L', lead, 0), ('A', bend, -phi), ('L', diag, 0), ('A', R, -(360-2*phi)),
            ('L', diag, 0), ('A', bend2 or bend, -(phi+climb)), ('L', tail, 0)]
    x = y = th = 0.0; pts = [(0.0, 0.0)]
    if lead_diag:   # start already on the diagonal: the stub is a clean continuation of the X
        th = math.radians(-phi); segs = [('L', lead+diag, 0)]+segs[3:]
    for kind, a, b in segs:
        if kind == 'L':
            m = max(2, int(a/n_per))
            for k in range(1, m+1):
                pts.append((x+math.cos(th)*a*k/m, y+math.sin(th)*a*k/m))
            x, y = pts[-1]
        else:
            ang = math.radians(b); L = abs(ang)*a; m = max(4, int(L/n_per))
            sgn = 1 if ang > 0 else -1
            cx = x - sgn*a*math.sin(th); cy = y + sgn*a*math.cos(th)
            for k in range(1, m+1):
                t = th+ang*k/m
                pts.append((cx + sgn*a*math.sin(t), cy - sgn*a*math.cos(t)))
            x, y = pts[-1]; th += ang
    return np.array(pts)
