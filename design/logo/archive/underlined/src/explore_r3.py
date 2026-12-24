"""Round-3 tuning boards: scale-up, visible dip, pen flick, moat. Writes explorations/r3/*.png"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from mark3 import *
OUT = os.path.join(os.path.dirname(HERE), 'explorations', 'r3')
BASE = dict(x0=208, x1=828, y0=590, w=96, w_end=70, taper=0.30, r=170, sink=0, moat=28, ocx=500, dip=64, half=300,
            lift=74, xl=600, lp=2.4, xs=300, drop0=10)
def board(variants, name, grounds=('cream', 'amber', 'night')):
    n = len(variants); W_ = 40 + n * 300; H_ = 40 + len(grounds) * 380
    sh = Image.new('RGB', (W_, H_), '#ffffff'); d = ImageDraw.Draw(sh)
    for i, (lab, s) in enumerate(variants):
        P = place(s); m = metrics(s, *P)
        for j, g in enumerate(grounds):
            x, y = 20 + i * 300, 20 + j * 380
            sv = svg(s, scheme(g), dx=P[0], dy=P[1])
            sh.paste(squircle(png(sv, 260)), (x, y), squircle(png(sv, 260)))
            for k, sz in enumerate((60, 40, 29)):
                im = squircle(png(sv, sz)); sh.paste(im, (x + k * 75, y + 270), im)
        d.text((20 + i * 300, H_ - 18), f'{lab} {m["w"]}x{m["h"]} c{m["cover"]*100:.1f} a{end_angle(s):.0f}', fill='#000', font=font(12))
    sh.save(f'{OUT}/{name}.png')
if __name__ == '__main__':
    V = [('base', BASE),
         ('deep', dict(BASE, dip=80, half=280)),
         ('flick+', dict(BASE, lift=96, lp=3.0, xl=620)),
         ('sink8', dict(BASE, sink=10, moat=26)),
         ('float', dict(BASE, sink=-8, moat=30))]
    board(V, 'board1')

def board2():
    B = dict(BASE, drop0=0, lift=52, lp=2.4)
    V = [('lift52', B),
         ('lift60 lp3', dict(B, lift=60, lp=3.0, xl=610)),
         ('lift44 long', dict(B, x0=196, lift=44, lp=2.0, xl=580)),
         ('dip72 lift56', dict(B, dip=72, lift=56, lp=2.6)),
         ('taper.4', dict(B, taper=0.42, w_end=66, lift=56, lp=2.6))]
    board(V, 'board2')

PICK = dict(BASE, drop0=0, dip=70, lift=50, lp=2.4, taper=0.38)
def board3():
    import homescreen as hs
    V = [('tangerine (rule)', PICK, None), ('ink (r2)', PICK, INK)]
    sh = Image.new('RGB', (1400, 700), '#ffffff'); d = ImageDraw.Draw(sh)
    for i, (lab, s, orb) in enumerate(V):
        P = place(s)
        for j, g in enumerate(('cream', 'amber')):
            sc = scheme(g)
            if orb: sc = dict(sc, orb=orb)
            sv = svg(s, sc, dx=P[0], dy=P[1])
            im = squircle(png(sv, 220)); sh.paste(im, (20 + j * 240, 20 + i * 330), im)
            hm = hs.mock([('soloyolo', png(sv, 60))], scale=1, dark=False)
            c = hm.crop((100, 100, 300, 260)); c = c.resize((400, 320), Image.NEAREST)
            sh.paste(c, (500 + j * 440, 10 + i * 330))
        d.text((20, 250 + i * 330), lab + f' angle {end_angle(s):.0f}', fill='#000', font=font(14))
    sh.save(f'{OUT}/board3_orb.png')
