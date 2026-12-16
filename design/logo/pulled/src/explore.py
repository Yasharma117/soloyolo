"""Round-2 explorations (explorations/r2/): (a) grounds cream / amber / night with the round-2 gradient,
(b) bubble silhouettes that are ours rather than the Messages/Signal family, (c) a thinner (80), longer bar.
Every variant is fitted to the set standard (longest side 600, optical centre on 512) before rendering."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import *
from geom import arc_nodes, join, to_d, stadium
import mark as M
from mark import INK, BONE, G_LIGHT, G_NIGHT, AMBER, CREAM, NIGHT
import homescreen
OUT = os.path.join(HERE, '..', 'explorations', 'r2')

R0 = 200; CX, CY = 420, 500
BASE = dict(cx=CX, cy=CY, R=R0, py=CY + 0.12 * R0, h=80, g=28, rf=12, xL=CX - 0.1 * R0, xR=CX + 2.1 * R0)
SH = dict(xL=CX + 0.22 * R0, xR=CX + 2.25 * R0)   # shallow slit + long run (art direction c)
V = {
    'B1 speech spur':     dict(BASE, tail='spur', tang=132, tw=56, tl=0.30 * R0, tflick=6, tk=0.45),
    'B2 tangent notch':   dict(BASE, **SH, tail='tear', tang=135, tl=0.12 * R0, rt=5),
    'B2b notch, longer':  dict(BASE, **SH, tail='tear', tang=135, tl=0.20 * R0, rt=7),
    'B3 square corner':   dict(BASE, tail='corner', rc=0.10 * R0),
    'B5 flick, shallow':  dict(BASE, **SH, tail='flick', aA=92, aB=140, ta=118, tl=0.45 * R0, kA=0.55, rj=18),
    'B4 line is the tail': dict(BASE, tail='cap', py=CY + 0.62 * R0, xL=CX - 1.05 * R0, xR=CX + 2.0 * R0),
    'R1-like (h100)':     dict(BASE, tail='spur', tang=128, tw=48, tl=0.62 * R0, tflick=-6, tk=0.62, h=100, g=24, xL=CX, xR=CX + 1.95 * R0),
}

def cap_nodes(P):
    """B4: the circle cut flat just above the line, which runs under it and pokes out left as the tail."""
    cx, cy, R, rf = P['cx'], P['cy'], P['R'], P['rf']; y1 = P['py'] - P['h'] / 2 - P['g']
    fy = y1 - rf; dx = math.sqrt((R - rf) ** 2 - (fy - cy) ** 2)
    Fl, Fr = (cx - dx, fy), (cx + dx, fy)
    al = math.degrees(math.atan2(Fl[1] - cy, Fl[0] - cx)); ar = math.degrees(math.atan2(Fr[1] - cy, Fr[0] - cx))
    return join(arc_nodes(Fl[0], Fl[1], rf, 90, al), arc_nodes(cx, cy, R, al, ar + 360), arc_nodes(Fr[0], Fr[1], rf, ar, 90))

def body_nodes(P): return cap_nodes(P) if P['tail'] == 'cap' else M.bubble_nodes(P)

# measures() / fit() in mark.py call bubble_nodes; route the cap variant through a shim
_orig = M.bubble_nodes
def _shim(P, slit=True): return cap_nodes(P) if P.get('tail') == 'cap' else _orig(P, slit)
M.bubble_nodes = _shim

def icon(P, ground, bg=True):
    gA, gB = dict(cream=CREAM, amber=AMBER, night=NIGHT)[ground]
    ink = BONE if ground == 'night' else INK; gc = G_NIGHT if ground == 'night' else G_LIGHT
    defs = lg('bg', gA, gB, 0, 0, 0, 1) + M.grad('u', P, gc)
    body = ('<rect width="1024" height="1024" fill="url(#bg)"/>' if bg else '') + \
        f'<path d="{to_d(body_nodes(P))}" fill="{ink}"/><path d="{to_d(M.pill_nodes(P))}" fill="url(#u)"/>'
    return wrap(body, defs)

def board():
    os.makedirs(OUT, exist_ok=True)
    fitted = {k: M.fit(v, 600, None if k.startswith('R1') else dict(h=80, g=28, rf=12)) for k, v in V.items()}
    stats = {}
    S_ = 200; rowh = 230; W_ = 1720; H_ = 100 + rowh * len(V) + 860
    im = Image.new('RGB', (W_, H_), T['paper50']); d = ImageDraw.Draw(im)
    d.text((40, 24), 'Pulled out, round 2 explorations: grounds, silhouettes, an 80 bar that runs further', fill=T['paper900'], font=font(26, True))
    d.text((40, 60), 'All fitted to longest side 600 / optical centre 512. Small sizes are the master art at 1x (no hinting yet); right block is 29 px at 4x.', fill=T['paper700'], font=font(16))
    y = 100
    for name, P in fitted.items():
        m = M.measures(P); stats[name] = dict(cover=round(m['cover'] * 100, 1), longest=round(m['longest']), bc=[round(v) for v in m['bc']])
        d.text((40, y), name, fill=T['paper900'], font=font(20, True))
        d.text((40, y + 28), f"ink {m['cover']*100:.1f}%", fill=T['paper700'], font=font(15))
        x = 250
        for gr in ('cream', 'amber', 'night'):
            s = icon(P, gr); open(f"{OUT}/{name.split()[0].lower()}-{gr}.svg", 'w').write(s)
            t = squircle(png(s, S_)); im.paste(t, (x, y), t); x += S_ + 20
        x += 10
        for gr in ('cream', 'amber', 'night'):
            xx = x
            for sz in (40, 29):
                t = squircle(png(icon(P, gr), sz)); im.paste(t, (xx, y + 20 + (40 - sz)), t); xx += sz + 12
            x += 100
        for gr in ('amber', 'night'):
            t = squircle(png(icon(P, gr), 29).resize((116, 116), Image.NEAREST)); im.paste(t, (x, y), t); x += 130
        y += rowh
    # home-screen check at 1x, scaled 2x for viewing (nearest, so the pixels are honest)
    keys = ['B2 tangent notch', 'B1 speech spur', 'B5 flick, shallow']
    hs1 = homescreen.mock([(k.split()[0], png(icon(fitted[k], 'amber'), 60)) for k in keys], 1)
    hs2 = homescreen.mock([(k.split()[0], png(icon(fitted[k], 'cream'), 60)) for k in keys], 1)
    hs3 = homescreen.mock([(k.split()[0], png(icon(fitted[k], 'night'), 60)) for k in keys], 1, dark=True)
    x = 40
    d.text((40, y), 'Home-screen check at 1x (shown 2x, nearest): amber, cream, night. Slots: B2, B1, B5 top to bottom.', fill=T['paper900'], font=font(18, True)); y += 34
    for h in (hs1, hs2, hs3):
        h2 = h.resize((h.width * 2, h.height * 2), Image.NEAREST).crop((0, 0, 2 * (26 + 88 + 60 + 24), 2 * (24 + 100 * 4)))
        im.paste(h2, (x, y)); x += h2.width + 30
    im.save(f'{OUT}/explorations-r2.png')
    json.dump(stats, open(f'{OUT}/stats.json', 'w'), indent=1)
    return fitted, stats

if __name__ == '__main__':
    f, s = board(); print(json.dumps(s, indent=1))
