"""Round-2 explorations (explorations/r2/). Each variant in lattice units, placed by r2.place()."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from r2 import place, icon, ink_area, bbox, area_centroid
from check import homescreen
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'explorations', 'r2')
os.makedirs(OUT, exist_ok=True)

def grid(cols, rows, r, skip=(), pitch=1.0):
    return [('dot', c*pitch, rr*pitch, r) for rr in range(rows) for c in range(cols) if (c, rr) not in skip]

def v_a():   # reviewer's fix: 3x3, orb middle-right, underline replaces the bottom-right dot
    return grid(3, 3, .17, skip={(2, 1), (2, 2)}) + [('orb', 2, 1, .62), ('line', 1.55, 2.02, 2.45, 0)]
def v_b():   # 2x3 grid left (quiet), the sun takes the right column's top two cells, underline sits on row 3
    return grid(2, 3, .15) + [('orb', 2.35, .62, .86), ('line', 1.85, 2.0, 2.85, 0)]
def v_c():   # typing dots: three messages arrive, the fourth grows into the sun, underlined
    return [('dot', 0, 0, .19), ('dot', .72, 0, .19), ('dot', 1.44, 0, .19), ('orb', 2.75, 0, .9), ('line', 2.3, 1.32, 3.2, 0)]
def v_d():   # message lines: a short paragraph, one word of it grown into the sun, underlined
    t = .26
    return [('dash', 0, 0, .9, t), ('dash', 0, .78, .5, t), ('dash', 0, 1.56, .7, t),
            ('orb', 1.95, .62, .78), ('line', 1.55, 1.56, 2.35, 0)]
def v_e():   # stack: ellipsis above, the sun, its underline
    return [('dot', -.62, -1.25, .16), ('dot', 0, -1.25, .16), ('dot', .62, -1.25, .16), ('orb', 0, 0, .9), ('line', -.55, 1.35, .55, 0)]
def v_f():   # 3x2 grid (3 cols, 2 rows) quiet on top-left, sun big lower right, underline
    return grid(3, 2, .14, skip={(2, 1)}) + [('orb', 2.05, 1.45, .82), ('line', 1.6, 2.75, 2.5, 0)]
def v_g():   # message-line grid: 3x3 short dashes, one grown into the sun, underline under it
    t = .2
    m = [('dash', c-.2, r, c+.2, t) for r in range(3) for c in range(3) if (c, r) not in {(2, 1), (2, 2)}]
    return m + [('orb', 2.1, .95, .66), ('line', 1.65, 2.08, 2.55, 0)]
def v_h():   # B with dots as dashes (messages as lines) in two columns
    t = .26
    return [('dash', 0, r, .45, t) for r in range(3)] + [('dash', .9, 0, 1.15, t), ('dash', .9, 1, 1.15, t), ('dash', .9, 2, 1.15, t)] + \
           [('orb', 2.25, .6, .85), ('line', 1.8, 2.0, 2.7, 0)]

VARIANTS = [('a', 'review fix: 3x3 + underline', v_a), ('b', '2x3 + sun over two rows', v_b), ('c', 'typing dots + sun', v_c),
            ('d', 'message lines + sun', v_d), ('e', 'ellipsis / sun / line', v_e), ('f', '3x2 + low sun', v_f),
            ('g', 'dash grid + sun', v_g), ('h', 'dash columns + sun', v_h)]

def stats(m):
    x0, y0, x1, y1 = bbox(m); gx, gy = area_centroid(m, 1.0)
    return f'{x1-x0:.0f}x{y1-y0:.0f} ink {ink_area(m)/1024**2*100:.1f}% c({gx:.0f},{gy:.0f})'

def sheet(items, name, modes=('cream', 'amber', 'dark')):
    colw = 640; Wd = 40 + colw*2; rows = (len(items)+1)//2; rh = 470; H = 30 + rows*rh
    sh = Image.new('RGB', (Wd, H), T['paper50']); d = ImageDraw.Draw(sh)
    for n, (k, label, m) in enumerate(items):
        x = 40 + (n % 2)*colw; y = 30 + (n//2)*rh
        for j, mode in enumerate(modes):
            im = squircle(png(icon(m, mode, p=f'{k}{mode}_'), 180)); sh.paste(im, (x+j*196, y), im)
        d.text((x, y+188), f'{k}: {label}   {stats(m)}', fill=T['paper900'], font=font(15, True))
        hs = homescreen([('', png(icon(m, mo, p=f'h{k}{mo}_'), 1024)) for mo in ('cream', 'amber')], 1)
        hs = hs.crop((0, 0, hs.size[0], 108)); sh.paste(hs, (x, y+214))
        hd = homescreen([('', png(icon(m, 'dark', p=f'hd{k}_'), 1024))], 1, dark=True).crop((0, 0, 300, 108))
        xx = x
        for sz in (40, 29):
            for mode in modes:
                im = squircle(png(icon(m, mode, p=f's{k}{mode}{sz}_'), sz)); sh.paste(im, (xx, y+340), im); xx += sz+8
            xx += 12
        d.text((x, y+400), 'home-screen crop (cream, amber) at 1x above; 40 / 29 px raw master', fill=T['paper700'], font=font(12))
        open(f'{OUT}/{name}_{k}.svg', 'w').write(icon(m, 'cream', p='x_'))
    sh.save(f'{OUT}/{name}.png')

if __name__ == '__main__':
    import r2  # pass 1 was drawn with these orb colours (later replaced); keep the record as seen
    r2.STY['amber']['orb'] = ((0, T['tangerine']), (1, T['orchid'])); r2.STY['cream']['orb'] = ((0, T['sun']), (1, T['tangerine']))
    items = [(k, l, place(f())) for k, l, f in VARIANTS]
    sheet(items, 'r2-1')
    for k, l, m in items: print(k, stats(m))
