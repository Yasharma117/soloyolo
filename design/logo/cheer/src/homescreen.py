"""A simple PIL home-screen mock after the reviewer's: a pastel (or night) wallpaper and neighbour tiles drawn as
flat stand-ins (white tiles with a coloured glyph, green/blue/black tiles), with our icon(s) dropped in.
scale=1 draws 60 px tiles (1x), scale=3 draws 180 px tiles (3x)."""
import math, sys
sys.path.insert(0, '/home/user/logo2/kit')
from kit import squircle, font
from PIL import Image, ImageDraw

def _wall(w, h, dark):
    im = Image.new('RGB', (w, h)); px = im.load()
    if dark:
        a, b, c = (24, 26, 38), (44, 30, 52), (14, 14, 18)
    else:
        a, b, c = (150, 205, 200), (240, 215, 140), (160, 190, 250)
    for y in range(h):
        for x in range(w):
            u = x/w; v = y/h
            k1 = max(0, 1-math.hypot(u-0.1, v-0.1)*1.3); k2 = max(0, 1-math.hypot(u-0.75, v-0.35)*1.6)
            r = [c[i]*(1-k1-k2*0.8) + a[i]*k1 + b[i]*k2*0.8 for i in range(3)]
            px[x, y] = tuple(int(max(0, min(255, t))) for t in r)
    return im

def _tile(kind, n, dark):
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = n/60
    bgc = {'msg': (52, 199, 89), 'mail': (27, 138, 250), 'cal': (255, 255, 255), 'notion': (255, 255, 255),
           'gmail': (255, 255, 255), 'spot': (25, 20, 20), 'amazon': (255, 255, 255), 'maps': (110, 205, 105),
           'notes': (255, 252, 240), 'swiggy': (250, 130, 30), 'camera': (55, 55, 58), 'insta': (200, 60, 120)}[kind]
    if dark and kind in ('cal', 'notion', 'gmail', 'amazon', 'notes'): bgc = (28, 28, 30)
    d.rectangle([0, 0, n, n], fill=bgc)
    fg = (240, 240, 240) if dark else (20, 20, 20)
    if kind == 'msg': d.ellipse([12*s, 14*s, 48*s, 40*s], fill='white'); d.polygon([(16*s, 44*s), (22*s, 34*s), (28*s, 38*s)], fill='white')
    elif kind == 'mail': d.rectangle([13*s, 18*s, 47*s, 42*s], outline='white', width=max(1, int(4*s))); d.line([(14*s, 19*s), (30*s, 32*s), (46*s, 19*s)], fill='white', width=max(1, int(4*s)))
    elif kind == 'cal':
        d.text((30*s, 13*s), 'WED', font=font(max(5, int(8*s)), True), fill=(240, 60, 50), anchor='mm')
        d.text((30*s, 35*s), '16', font=font(max(8, int(22*s)), True), fill=fg, anchor='mm')
    elif kind == 'notion': d.rectangle([17*s, 15*s, 43*s, 45*s], outline=fg, width=max(1, int(3*s))); d.text((30*s, 30*s), 'N', font=font(max(7, int(20*s)), True), fill=fg, anchor='mm')
    elif kind == 'gmail': d.rectangle([12*s, 19*s, 48*s, 41*s], outline=(234, 67, 53), width=max(1, int(4*s))); d.line([(13*s, 20*s), (30*s, 33*s), (47*s, 20*s)], fill=(234, 67, 53), width=max(1, int(4*s)))
    elif kind == 'spot':
        d.ellipse([14*s, 14*s, 46*s, 46*s], fill=(30, 215, 96))
        for i, yy in enumerate((24, 30, 36)): d.arc([20*s, yy*s, 40*s, (yy+12)*s], 200, 340, fill=(25, 20, 20), width=max(1, int(3*s)))
    elif kind == 'amazon': d.text((30*s, 27*s), 'a', font=font(max(8, int(26*s)), True), fill=fg, anchor='mm'); d.arc([18*s, 30*s, 42*s, 44*s], 20, 160, fill=(255, 153, 0), width=max(1, int(3*s)))
    elif kind == 'maps': d.ellipse([22*s, 14*s, 38*s, 30*s], fill=(40, 110, 230)); d.polygon([(22*s, 24*s), (38*s, 24*s), (30*s, 44*s)], fill=(40, 110, 230))
    elif kind == 'notes':
        d.rectangle([0, 0, n, 14*s], fill=(255, 214, 10))
        for yy in (26, 34, 42): d.line([(12*s, yy*s), (48*s, yy*s)], fill=(190, 190, 190), width=max(1, int(1.5*s)))
    elif kind == 'swiggy': d.ellipse([20*s, 14*s, 40*s, 34*s], fill='white'); d.polygon([(21*s, 27*s), (39*s, 27*s), (30*s, 46*s)], fill='white')
    elif kind == 'camera': d.rounded_rectangle([15*s, 15*s, 45*s, 45*s], radius=8*s, outline=(20, 20, 20), width=max(1, int(4*s))); d.ellipse([24*s, 24*s, 36*s, 36*s], outline=(20, 20, 20), width=max(1, int(3*s)))
    elif kind == 'insta': d.rounded_rectangle([15*s, 15*s, 45*s, 45*s], radius=9*s, outline='white', width=max(1, int(3*s))); d.ellipse([23*s, 23*s, 37*s, 37*s], outline='white', width=max(1, int(3*s)))
    return squircle(im)

LAYOUT = [['msg', 'OURS0', 'mail', 'cal'], ['gmail', 'maps', 'OURS1', 'notes'], ['OURS2', 'spot', 'insta', 'notion'],
          ['amazon', 'camera', 'swiggy', 'OURS3']]

def homescreen(icons, labels=None, scale=1, dark=False):
    """icons: list of up to 4 RGBA images (any size, square, unmasked). Returns the mock."""
    n = 60*scale; gx = 27*scale; gy = 30*scale; mx = 24*scale; top = 40*scale
    w = 2*mx + 4*n + 3*gx; h = top + 4*(n + gy + 14*scale) + 10*scale
    im = _wall(w, h, dark).convert('RGBA'); d = ImageDraw.Draw(im)
    lab_c = (235, 235, 235) if dark else (255, 255, 255)
    names = dict(msg='Messages', mail='Mail', cal='Calendar', gmail='Gmail', maps='Maps', notes='Notes', spot='Spotify',
                 insta='Instagram', notion='Notion', amazon='Amazon', camera='Camera', swiggy='Swiggy')
    for r, row in enumerate(LAYOUT):
        for c, k in enumerate(row):
            x = mx + c*(n+gx); y = top + r*(n+gy+14*scale)
            if k.startswith('OURS'):
                i = int(k[4:])
                if i >= len(icons): k = ['msg', 'mail', 'spot', 'notes'][i]
                else:
                    t = squircle(icons[i].convert('RGBA').resize((n, n), Image.LANCZOS)); im.alpha_composite(t, (x, y))
                    lab = (labels or ['soloyolo']*4)[i]
                    d.text((x + n/2, y + n + 7*scale), lab, font=font(max(8, int(11*scale))), fill=lab_c, anchor='mt'); continue
            im.alpha_composite(_tile(k, n, dark), (x, y))
            d.text((x + n/2, y + n + 7*scale), names[k], font=font(max(8, int(11*scale))), fill=lab_c, anchor='mt')
    return im
