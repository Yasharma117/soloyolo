"""Geometry for 'Underlined you': every shape is an explicit polygon, so the same numbers feed SVG and Lottie."""
import math

def fmt(pts):
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ' Z'

def circle_pts(cx, cy, r, n=96, a0=-math.pi/2):
    return [(cx + r*math.cos(a0 + 2*math.pi*k/n), cy + r*math.sin(a0 + 2*math.pi*k/n)) for k in range(n)]

def stroke_outline(center, widths, cap_n=14):
    """Variable-width stroke along a polyline `center` with per-point `widths`; round caps. Returns closed polygon."""
    n = len(center); L = []; R = []
    for i in range(n):
        a = center[max(i-1, 0)]; b = center[min(i+1, n-1)]
        dx, dy = b[0]-a[0], b[1]-a[1]; d = math.hypot(dx, dy) or 1
        nx, ny = -dy/d, dx/d; h = widths[i]/2
        x, y = center[i]
        L.append((x+nx*h, y+ny*h)); R.append((x-nx*h, y-ny*h))
    def cap(p, q, w, end):
        # semicircle around p, facing away from q
        dx, dy = p[0]-q[0], p[1]-q[1]; d = math.hypot(dx, dy) or 1
        ang = math.atan2(dy, dx); out = []
        for k in range(1, cap_n):
            t = ang + math.pi/2 - math.pi*k/cap_n
            out.append((p[0]+w/2*math.cos(t), p[1]+w/2*math.sin(t)))
        return out
    # L side runs start->end on the +normal side; cap at end goes from L to R
    endcap = cap(center[-1], center[-2], widths[-1], True)
    startcap = cap(center[0], center[1], widths[0], False)
    # orientation check: endcap must start near L[-1]
    if endcap and math.dist(endcap[0], L[-1]) > math.dist(endcap[0], R[-1]):
        endcap = endcap[::-1]
    if startcap and math.dist(startcap[0], R[0]) > math.dist(startcap[0], L[0]):
        startcap = startcap[::-1]
    return L + endcap + R[::-1] + startcap

def resample(pts, n):
    """Resample a closed polygon to n points evenly by arc length (so Lottie shape keyframes match)."""
    P = pts + [pts[0]]; seg = [math.dist(P[i], P[i+1]) for i in range(len(P)-1)]
    tot = sum(seg); out = []; i = 0; acc = 0
    for k in range(n):
        s = tot*k/n
        while i < len(seg)-1 and acc + seg[i] < s: acc += seg[i]; i += 1
        t = (s-acc)/(seg[i] or 1)
        out.append((P[i][0]+(P[i+1][0]-P[i][0])*t, P[i][1]+(P[i+1][1]-P[i][1])*t))
    return out

def clip_circle_above(cx, cy, r, yclip, n=96):
    """The part of a circle above y=yclip (a dome), as a polygon. Empty list if nothing is above."""
    if yclip <= cy - r: return []
    if yclip >= cy + r: return circle_pts(cx, cy, r, n)
    a = math.asin(max(-1, min(1, (yclip-cy)/r)))       # angle where the circle meets the clip line
    a0, a1 = math.pi - a, 2*math.pi + a                  # sweep over the top
    return [(cx + r*math.cos(a0+(a1-a0)*k/(n-1)), cy + r*math.sin(a0+(a1-a0)*k/(n-1))) for k in range(n)]

def bbox(polys):
    xs = [p[0] for P in polys for p in P]; ys = [p[1] for P in polys for p in P]
    return min(xs), min(ys), max(xs), max(ys)
