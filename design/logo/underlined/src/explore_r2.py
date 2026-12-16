"""Round-2 explorations (explorations/r2/). Judged first on a light home-screen row at 1x."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import *
from mark2 import *
import homescreen as hs
OUT = f'{ROOT}/explorations/r2'; os.makedirs(OUT, exist_ok=True)

BASE = dict(x0=252, x1=772, y0=600, w=80, r=150, sink=18, order='line_orb', lp=2.2)
GEO1 = {   # first pass
    'a_centred': dict(BASE, ocx=512, dip=40, half=220, lift=0, xl=772),
    'b_pen':     dict(BASE, ocx=396, dip=40, half=190, lift=76, xl=540),
}
SCH1 = [('sun', 'cream'), ('sun', 'amber'), ('ink', 'cream'), ('ink', 'amber'), ('two', 'cream'), ('two', 'amber')]
GEO2 = {   # second pass: wider sag so the bend shows outside the orb; line runs on past the orb on the left
    'a2_centred': dict(BASE, ocx=512, r=144, dip=54, half=300, lift=0, xl=772),
    'b2_pen':     dict(BASE, ocx=432, r=140, dip=50, half=260, lift=80, xl=560),
    'b3_pen':     dict(BASE, ocx=404, r=136, dip=46, half=240, lift=84, xl=540),
}
SCH2 = [('ink', 'cream'), ('ink', 'amber'), ('sun', 'cream')]
GEO3 = {   # third pass: a local give under the orb, a straight run, then a flick only at the end (pen underline, not a smile)
    'b4_pen':  dict(BASE, ocx=420, r=140, dip=44, half=200, lift=72, xl=640, lp=2.8),
    'b5_pen':  dict(BASE, ocx=412, r=142, dip=48, half=210, lift=60, xl=660, lp=3.0, y0=600),
    'b6_rise': dict(BASE, ocx=420, r=140, dip=44, half=200, lift=96, xl=420, lp=3.4),
}
SCH3 = [('ink', 'cream'), ('ink', 'amber')]
GEO4 = {   # fourth pass: keep a2's hammock (the give reads on both sides of the orb), move the orb left, flick the end
    'c1_hammock_flick': dict(BASE, ocx=470, r=144, dip=54, half=290, lift=64, xl=690, lp=2.4),
    'c2_hammock_flick': dict(BASE, ocx=452, r=144, dip=54, half=270, lift=72, xl=660, lp=2.4),
    'c3_hammock_flick': dict(BASE, ocx=440, r=144, dip=58, half=262, lift=80, xl=640, lp=2.2),
}
PASS = int(os.environ.get('PASS', 3))
GEO, SCH = {1: (GEO1, SCH1), 2: (GEO2, SCH2), 3: (GEO3, SCH3), 4: (GEO4, SCH3)}[PASS]

def run(sel=None, order=None):
    rows = []
    for g, s in GEO.items():
        if order: s = dict(s, order=order)
        dx, dy = place(s); m = metrics(s, dx, dy)
        print(g, m)
        for name, ground in SCH:
            key = f'{g}__{name}_{ground}' + (f'__{order}' if order else '')
            sv = svg(s, scheme(name, ground), dx=dx, dy=dy); open(f'{OUT}/{key}.svg', 'w').write(sv)
            big = png(sv, 1024); big.save(f'{OUT}/{key}_1024.png')
            dark = svg(s, scheme(name, 'night'), dx=dx, dy=dy)
            rows.append((key, big, png(sv, 60), png(dark, 60), png(dark, 1024)))
    # board: per variant, 1024 at 200 + dark at 200, and the 1x light and dark home-screen rows
    H = 250; B = Image.new('RGB', (1720, 40 + H * len(rows)), T['paper50']); d = ImageDraw.Draw(B)
    for i, (key, big, s60, d60, dbig) in enumerate(rows):
        y = 40 + i * H
        d.text((20, y), key, fill=T['paper900'], font=font(16, True))
        B.paste(squircle(big.resize((200, 200), Image.LANCZOS)), (20, y + 24), squircle(big.resize((200, 200), Image.LANCZOS)))
        B.paste(squircle(dbig.resize((200, 200), Image.LANCZOS)), (240, y + 24), squircle(dbig.resize((200, 200), Image.LANCZOS)))
        lr = hs.strip(s60, 1, False, show=3); B.paste(lr, (470, y + 24))
        dr = hs.strip(d60, 1, True, show=3); B.paste(dr, (470 + lr.size[0] + 20, y + 24))
    tag = f'_{order}' if order else ''
    B.save(f'{OUT}/board{PASS}{tag}.png'); print(B.size)

if __name__ == '__main__':
    run(order=sys.argv[1] if len(sys.argv) > 1 else None)
