"""Round-2 explorations, pass 2: grow the sun, quiet the context; amber orb options."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import r2
from r2 import place, icon, STY
from explore_r2 import sheet, OUT, grid, stats
from PIL import Image, ImageDraw

def d1():  # message lines, sun much bigger, lines thinner; underline on the third text line
    t = .22
    return [('dash', 0, 0, .95, t), ('dash', 0, .72, .55, t), ('dash', 0, 1.44, .75, t),
            ('orb', 2.05, .5, .86), ('line', 1.62, 1.44, 2.48, 0)]
def d2():  # paragraph: two words on the first line, sun as the last word of line 2, underlined on line 3
    t = .22
    return [('dash', 0, 0, .7, t), ('dash', 1.0, 0, 1.45, t), ('dash', 0, .72, .45, t), ('dash', 0, 1.44, .9, t),
            ('orb', 2.15, .55, .9), ('line', 1.7, 1.44, 2.6, 0)]
def d3():  # lines left-aligned, sun overlapping the line ends (the lines run into it)
    t = .22
    return [('dash', 0, 0, 1.0, t), ('dash', 0, .72, .7, t), ('dash', 0, 1.44, .5, t),
            ('orb', 1.95, .45, .95), ('line', 1.5, 1.5, 2.4, 0)]
def b2():  # 2x3 dots, tiny, sun dominant
    return grid(2, 3, .13, pitch=.78) + [('orb', 2.25, .5, 1.0), ('line', 1.75, 1.56+.06, 2.75, 0)]
def e2():  # ellipsis over the sun, the dots smaller and closer (typing), sun bigger
    return [('dot', -.5, -1.32, .14), ('dot', 0, -1.32, .14), ('dot', .5, -1.32, .14), ('orb', 0, 0, 1.0), ('line', -.6, 1.45, .6, 0)]
def i1():  # chat: two message lines top-left, the sun lower-right on its underline (diagonal read)
    t = .24
    return [('dash', 0, 0, 1.0, t), ('dash', 0, .62, .6, t), ('orb', 1.75, 1.35, .82), ('line', 1.3, 2.5, 2.2, 0)]

V = [('d1', 'lines + big sun', d1), ('d2', 'paragraph + sun', d2), ('d3', 'lines run into sun', d3),
     ('b2', '2x3 tiny + big sun', b2), ('e2', 'typing over sun', e2), ('i1', 'chat diagonal', i1)]
if __name__ == '__main__':
    items = [(k, l, place(f())) for k, l, f in V]
    sheet(items, 'r2-2')
    # amber orb options on d1
    m = items[0][2]; opts = [('sun>tangerine', ((0, T['sun']), (1, T['tangerine']))),
                            ('sun>tangerine biased', ((0, T['sun']), (.45, T['tangerine']), (1, T['tangerine']))),
                            ('tangerine>orchid', ((0, T['tangerine']), (1, T['orchid']))),
                            ('tangerine>orchid late', ((0, T['tangerine']), (.6, T['tangerine']), (1, T['orchid'])))]
    sh = Image.new('RGB', (40+len(opts)*260, 330), T['paper50']); d = ImageDraw.Draw(sh)
    for i, (lab, o) in enumerate(opts):
        STY['amber']['orb'] = o
        im = squircle(png(icon(m, 'amber', p=f'am{i}_'), 220)); sh.paste(im, (40+i*260, 30), im)
        for j, sz in enumerate((60, 29)):
            im = squircle(png(icon(m, 'amber', p=f'am{i}{sz}_'), sz)); sh.paste(im, (40+i*260+j*80, 260), im)
        d.text((40+i*260, 254-20), lab, fill=T['paper900'], font=font(14))
    sh.save(f'{OUT}/r2-2-amber-orb.png')
    for k, l, mm in items: print(k, stats(mm))
