"""Tiny cubic-bezier geometry: paths are lists of nodes (x, y, in_dx, in_dy, out_dx, out_dy), closed.
The same node lists feed SVG 'd' strings and Lottie shape vertices, so the static mark and the
animation share one geometry."""
import math

def arc_nodes(cx, cy, r, a0, a1):
    """Nodes along a circle from angle a0 to a1 (degrees, screen coords: y down, +angle = clockwise).
    Returns list of nodes incl. both ends; tangents set for the arc portions only."""
    n = max(1, int(math.ceil(abs(a1 - a0) / 90.0 - 1e-9)))
    da = (a1 - a0) / n
    k = 4 / 3 * math.tan(math.radians(da) / 4) * r
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + da * i)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        tx, ty = -math.sin(a), math.cos(a)  # direction of increasing angle
        ind = (-tx * k, -ty * k) if i > 0 else (0, 0)
        outd = (tx * k, ty * k) if i < n else (0, 0)
        out.append([x, y, ind[0], ind[1], outd[0], outd[1]])
    return out

def join(*chains):
    """Concatenate chains of nodes; when the last node of one chain equals the first of the next, merge them."""
    res = []
    for ch in chains:
        ch = [list(n) for n in ch]
        if res and abs(res[-1][0] - ch[0][0]) < 1e-6 and abs(res[-1][1] - ch[0][1]) < 1e-6:
            res[-1][4], res[-1][5] = ch[0][4], ch[0][5]
            ch = ch[1:]
        res += ch
    if len(res) > 1 and abs(res[-1][0] - res[0][0]) < 1e-6 and abs(res[-1][1] - res[0][1]) < 1e-6:
        res[0][2], res[0][3] = res[-1][2], res[-1][3]
        res = res[:-1]
    return res

def to_d(nodes, closed=True):
    f = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
    d = f'M{f(nodes[0][0])} {f(nodes[0][1])}'
    seq = list(range(1, len(nodes))) + ([0] if closed else [])
    prev = nodes[0]
    for j in seq:
        n = nodes[j]
        if prev[4] == 0 and prev[5] == 0 and n[2] == 0 and n[3] == 0:
            d += f' L{f(n[0])} {f(n[1])}'
        else:
            d += (f' C{f(prev[0]+prev[4])} {f(prev[1]+prev[5])} {f(n[0]+n[2])} {f(n[1]+n[3])} {f(n[0])} {f(n[1])}')
        prev = n
    return d + (' Z' if closed else '')

def xform(nodes, s=1.0, dx=0.0, dy=0.0, ox=512, oy=512):
    return [[ox + (n[0]-ox)*s + dx, oy + (n[1]-oy)*s + dy, n[2]*s, n[3]*s, n[4]*s, n[5]*s] for n in nodes]

def stadium(x0, x1, cy, h):
    """Pill from x0 to x1 (outer extents), height h."""
    r = h / 2
    return join(arc_nodes(x1 - r, cy, r, -90, 90), arc_nodes(x0 + r, cy, r, 90, 270))

def bbox(nodes, samples=24):
    xs, ys = [], []
    for i in range(len(nodes)):
        a, b = nodes[i], nodes[(i + 1) % len(nodes)]
        p0 = (a[0], a[1]); p1 = (a[0]+a[4], a[1]+a[5]); p2 = (b[0]+b[2], b[1]+b[3]); p3 = (b[0], b[1])
        for k in range(samples + 1):
            t = k / samples; u = 1 - t
            xs.append(u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0])
            ys.append(u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1])
    return min(xs), min(ys), max(xs), max(ys)
