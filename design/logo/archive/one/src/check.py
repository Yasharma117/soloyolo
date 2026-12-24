"""A simple home-screen mock (after the reviewer's idea): our icons among plain neighbour tiles on a busy wallpaper.
homescreen(ours, scale, dark) -> PIL image. ours: list of (label, 1024 RGBA icon image without corners)."""
import sys; sys.path.insert(0, '/home/user/logo2/kit')
from kit import squircle, font
from PIL import Image, ImageDraw, ImageFilter

def _neighbour(kind, n, dark):
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = n/60
    bgs = {'green': (52, 199, 89), 'white': (255, 255, 255), 'blue': (10, 132, 255), 'black': (24, 24, 24),
           'orange': (255, 140, 30), 'purple': (90, 40, 110), 'grey': (142, 142, 147), 'yellow': (255, 214, 10)}
    if dark and kind == 'white': bg = (34, 34, 36)
    else: bg = bgs[kind]
    d.rectangle([0, 0, n, n], fill=bg)
    fg = (255, 255, 255) if kind not in ('white', 'yellow') or (dark and kind == 'white') else (30, 30, 30)
    if kind == 'green': d.ellipse([12*u, 14*u, 48*u, 42*u], fill=fg)
    elif kind == 'blue': d.rectangle([14*u, 19*u, 46*u, 41*u], outline=fg, width=int(4*u))
    elif kind == 'white': d.text((15*u, 12*u), 'N', fill=fg, font=font(int(34*u), True))
    elif kind == 'black': d.ellipse([12*u, 12*u, 48*u, 48*u], fill=(30, 215, 96))
    elif kind == 'orange': d.ellipse([20*u, 14*u, 40*u, 34*u], fill=fg); d.polygon([(22*u, 30*u), (38*u, 30*u), (30*u, 47*u)], fill=fg)
    elif kind == 'purple': d.rectangle([16*u, 26*u, 44*u, 32*u], fill=(240, 180, 40)); d.rectangle([26*u, 14*u, 32*u, 46*u], fill=(60, 190, 230))
    elif kind == 'grey': d.ellipse([14*u, 14*u, 46*u, 46*u], outline=(40, 40, 40), width=int(7*u))
    elif kind == 'yellow': d.rectangle([0, 0, n, 12*u], fill=(255, 214, 10)); im2 = Image.new('RGBA', (n, n), (255, 252, 240)); im2.paste(im.crop((0, 0, n, int(12*u))), (0, 0)); im = im2; d = ImageDraw.Draw(im)
    if kind == 'yellow':
        for yy in (24, 32, 40): d.line([10*u, yy*u, 50*u, yy*u], fill=(190, 190, 190), width=max(1, int(1.5*u)))
    return squircle(im)

def homescreen(ours, scale=1, dark=False):
    n = 60*scale; gx = 28*scale; gy = 30*scale; cols = 4
    neigh = ['green', 'white', 'blue', 'white', 'orange', 'black', 'purple', 'yellow', 'grey', 'white', 'green', 'blue']
    # interleave: our icons in slots 1, 6, 9 (like the review mock: never in a corner of the grid only)
    slots = [1, 6, 9, 3, 4][:len(ours)]
    rows = 3; Wd = cols*n + (cols+1)*gx; H = rows*(n+gy+14*scale) + gy
    # wallpaper: soft multi-hue (light) or deep (dark)
    wp = Image.new('RGB', (4, 4))
    px = ([(120, 205, 190), (240, 220, 130), (250, 175, 140), (215, 200, 235),
           (150, 200, 230), (235, 225, 150), (245, 190, 160), (160, 190, 245),
           (170, 205, 240), (190, 210, 240), (150, 185, 245), (155, 190, 245),
           (230, 220, 160), (150, 190, 245), (150, 185, 240), (200, 190, 230)] if not dark else
          [(20, 30, 40), (40, 30, 50), (30, 20, 30), (15, 20, 35), (25, 35, 50), (45, 35, 40), (20, 25, 40), (30, 30, 45),
           (15, 25, 35), (35, 25, 45), (25, 25, 30), (20, 20, 35), (30, 35, 40), (20, 30, 45), (35, 30, 35), (25, 20, 40)])
    wp.putdata(px); wp = wp.resize((Wd, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4*scale))
    sh = wp.convert('RGBA'); d = ImageDraw.Draw(sh)
    k = 0; oi = 0
    for i in range(cols*rows):
        r, c = divmod(i, cols); x = gx + c*(n+gx); y = gy + r*(n+gy+14*scale)
        if i in slots and oi < len(ours):
            lab, im = ours[slots.index(i)] if slots.index(i) < len(ours) else (None, None)
            tile = squircle(im.resize((n, n), Image.LANCZOS).convert('RGBA')); oi += 1
        else:
            lab = ''; tile = _neighbour(neigh[k % len(neigh)], n, dark); k += 1
        sh.alpha_composite(tile, (x, y))
        if lab:
            f = font(int(10*scale)); tw = d.textlength(lab, font=f)
            d.text((x+n/2-tw/2, y+n+3*scale), lab, fill=(255, 255, 255), font=f)
    return sh.convert('RGB')
