"""Round-3 tail study (explorations/r3/): from the chamfer toward a clear bubble tail, small steps only.
Each variant is fitted to 640 longest, optical centre on 512, with the paper ring on amber."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import *
from geom import to_d
import mark as Mk
from mark import INK, PAPER, G_LIGHT, AMBER
OUT = os.path.join(HERE, '..', 'explorations', 'r3')
R0 = 200
B = dict(Mk.MASTER, rf=4)
V = {
    'T0 r2 notch':            dict(B),
    'T1 notch 0.22R':         dict(B, tail='tear', tang=135, tl=0.22 * R0, rt=5),
    'T2 notch 0.22R @122':    dict(B, tail='tear', tang=122, tl=0.22 * R0, rt=5),
    'T3 spike @128':          dict(B, tail='spike', tang=128, tw=38, tl=0.24 * R0, rj=16),
    'T4 spike @124 flick':    dict(B, tail='spike', tang=128, tw=36, tl=0.24 * R0, tflick=-8, rj=16),
    'T5 spur @130':           dict(B, tail='spur', tang=130, tw=44, tl=0.24 * R0, tk=0.42),
}
def tile(P, mode='amber'):
    d = lg('bg', *AMBER, 0, 0, 0, 1) + Mk.grad('u', P, G_LIGHT)
    b = (f'<rect width="1024" height="1024" fill="url(#bg)"/><path d="{to_d(Mk.bubble_nodes(P))}" fill="{INK}"/>'
         f'<path d="{to_d(Mk.ring_nodes(P))}" fill="{PAPER}"/><path d="{to_d(Mk.pill_nodes(P))}" fill="url(#u)"/>')
    return wrap(b, d)
def board():
    os.makedirs(OUT, exist_ok=True)
    im = Image.new('RGB', (len(V) * 250 + 20, 420), T['paper50']); d = ImageDraw.Draw(im); x = 20
    for nm, P in V.items():
        Q = Mk.fit(P, 640, dict(h=88, g=28, rf=4)); s = tile(Q)
        t = squircle(png(s, 220)); im.paste(t, (x, 20), t)
        xx = x
        for sz in (60, 40, 29):
            t = squircle(png(s, sz)); im.paste(t, (xx, 260 + 60 - sz), t); xx += sz + 12
        d.text((x, 340), nm, fill=T['paper900'], font=font(15))
        m = Mk.measures(Q); d.text((x, 362), f"tip out {Q['tl']:.0f}px  R {Q['R']:.0f}", fill=T['paper700'], font=font(13))
        x += 250
    im.save(f'{OUT}/tails.png')
if __name__ == '__main__': board()
