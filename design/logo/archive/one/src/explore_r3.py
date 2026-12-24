"""Round-3 explorations: break the 'user/profile' read (circle over an equal bar)."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kit import *
import r3
from r3 import lattice, place, icon, bbox, parts
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(HERE), 'explorations', 'r3')
V = [('A', 'sun = column, row underlined', lattice(d=72, pitch=128, gap=60, t=56, ugap=40)),
     ('A2', 'bigger sun, overshoots top', lattice(d=72, pitch=124, sun=372, gap=56, t=56, ugap=40)),
     ('A3', 'bigger dots 84', lattice(d=84, pitch=132, gap=56, t=56, ugap=40)),
     ('B', '2x2 + sun, row underlined', lattice(d=84, pitch=136, rows=2, sun=330, gap=56, t=56, ugap=40)),
     ('B2', '2x2, sun centred on block', lattice(d=84, pitch=136, rows=2, sun=330, gap=56, t=56, ugap=40, sun_drop=0)),]
def tint(im, c=(232, 163, 23)):
    L = im.convert('L'); return Image.composite(Image.new('RGB', im.size, c), Image.new('RGB', im.size, (18, 16, 12)), L).convert('RGBA')
def themed(m):
    th = Image.new('RGBA', (1024, 1024), '#f3e3c3'); mono = png(icon(m, 'mono', bg=False, p='m_'), 1024)
    col = Image.new('RGBA', (1024, 1024), '#4a3410'); col.putalpha(mono.split()[-1]); th.alpha_composite(col); return th
if __name__ == '__main__':
    S = 200; cols = ['amber', 'cream', 'dark', 'tinted', 'themed', '60', '40', '29']
    sh = Image.new('RGB', (40+len(cols)*(S+20), 60+len(V)*(S+50)), '#f6f4ef'); d = ImageDraw.Draw(sh)
    for i, (k, lab, m0) in enumerate(V):
        m = place(m0); y = 40+i*(S+50); x = 20
        d.text((20, y-22), f'{k}: {lab}  bbox {[round(v) for v in bbox(m)]}  sun {2*parts(m)[1][3]:.0f}  dot {2*parts(m)[0][0][3]:.0f}  bar {parts(m)[2][4]:.0f}', fill='#16150f', font=font(14))
        for c in cols:
            if c in ('amber', 'cream', 'dark'): im = squircle(png(icon(m, c, p='e_'), S))
            elif c == 'tinted': im = squircle(tint(png(icon(m, 'tinted', p='t_'), S)))
            elif c == 'themed': im = themed(m).resize((S, S), Image.LANCZOS)
            else:
                px = int(c); im = squircle(png(icon(m, 'amber', p='s_'), px).resize((px, px)))
                im = im.resize((px*3, px*3), Image.NEAREST)
            sh.paste(im, (x, y), im); x += S+20
    sh.save(f'{OUT}/r3-1.png')
