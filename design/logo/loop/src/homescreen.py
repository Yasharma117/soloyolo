"""A simple iOS home-screen mock (after the reviewer's idea): wallpaper, labelled neighbour tiles and our icons.
Everything is drawn at the target scale (1x = 60 px icons, 3x = 180 px), so 1x is honest 1x, not a downsample."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit')
from PIL import Image, ImageDraw, ImageFilter
from kit import png, squircle, font

SS = 4   # supersampling for the neighbour glyphs

def _sq(size, fill, ss=SS):
    n = size*ss; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n-1, n-1], radius=int(n*0.2237), fill=fill)
    return im, d, n

def _done(im, size): return im.resize((size, size), Image.LANCZOS)

def neighbour(kind, size, dark=False):
    """Rough stand-ins for common apps: the right colour and mass, not their art."""
    if kind == 'messages':
        im, d, n = _sq(size, '#34c759'); d.ellipse([n*.18, n*.24, n*.82, n*.70], fill='white')
        d.polygon([(n*.28, n*.62), (n*.22, n*.80), (n*.42, n*.66)], fill='white')
    elif kind == 'whatsapp':
        im, d, n = _sq(size, '#25d366'); d.ellipse([n*.2, n*.2, n*.8, n*.75], fill='white')
        d.polygon([(n*.26, n*.66), (n*.2, n*.82), (n*.4, n*.72)], fill='white')
    elif kind == 'mail':
        im, d, n = _sq(size, '#1a8cff'); d.rectangle([n*.2, n*.3, n*.8, n*.7], outline='white', width=int(n*.06))
        d.line([(n*.22, n*.33), (n*.5, n*.53), (n*.78, n*.33)], fill='white', width=int(n*.06))
    elif kind == 'calendar':
        im, d, n = _sq(size, '#1c1c1e' if dark else 'white'); d.text((n*.5, n*.2), 'WED', fill='#ff3b30', font=font(int(n*.13), True), anchor='mm')
        d.text((n*.5, n*.58), '16', fill='white' if dark else '#111', font=font(int(n*.42), True), anchor='mm')
    elif kind == 'spotify':
        im, d, n = _sq(size, '#121212'); d.ellipse([n*.2, n*.2, n*.8, n*.8], fill='#1ed760')
        for k, w in ((.38, .5), (.5, .42), (.61, .34)):
            d.arc([n*(.5-w/2), n*k, n*(.5+w/2), n*(k+.3)], 200, 340, fill='#121212', width=int(n*.05))
    elif kind == 'gmail':
        im, d, n = _sq(size, '#1c1c1e' if dark else 'white')
        d.line([(n*.22, n*.7), (n*.22, n*.32), (n*.5, n*.52), (n*.78, n*.32), (n*.78, n*.7)], fill='#ea4335', width=int(n*.08), joint='curve')
    elif kind == 'notion':
        im, d, n = _sq(size, '#1c1c1e' if dark else 'white')
        ink = 'white' if dark else '#111'
        d.rectangle([n*.24, n*.22, n*.76, n*.78], outline=ink, width=int(n*.05))
        d.text((n*.5, n*.51), 'N', fill=ink, font=font(int(n*.42), True), anchor='mm')
    elif kind == 'amazon':
        im, d, n = _sq(size, '#1c1c1e' if dark else 'white')
        d.text((n*.5, n*.44), 'a', fill='white' if dark else '#222', font=font(int(n*.5), True), anchor='mm')
        d.arc([n*.26, n*.5, n*.74, n*.78], 20, 160, fill='#ff9900', width=int(n*.05))
    elif kind == 'instagram':
        im, d, n = _sq(size, '#d62976')
        g = Image.new('RGBA', (n, n)); gd = ImageDraw.Draw(g)
        for y in range(n):
            t = y/n; gd.line([(0, y), (n, y)], fill=(int(130+120*t), int(50+20*t), int(190-150*t), 255))
        m = Image.new('L', (n, n), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, n-1, n-1], radius=int(n*.2237), fill=255)
        im = Image.new('RGBA', (n, n)); im.paste(g, (0, 0), m); d = ImageDraw.Draw(im)
        d.rounded_rectangle([n*.24, n*.24, n*.76, n*.76], radius=int(n*.14), outline='white', width=int(n*.06))
        d.ellipse([n*.38, n*.38, n*.62, n*.62], outline='white', width=int(n*.06))
    elif kind == 'maps':
        im, d, n = _sq(size, '#6fd06a'); d.ellipse([n*.36, n*.22, n*.64, n*.5], fill='#2f7de1')
        d.polygon([(n*.37, n*.42), (n*.63, n*.42), (n*.5, n*.74)], fill='#2f7de1')
    elif kind == 'photos':
        im, d, n = _sq(size, '#1c1c1e' if dark else 'white')
        for k, c in enumerate(('#ff3b30', '#ff9500', '#ffcc00', '#34c759', '#5ac8fa', '#007aff', '#af52de', '#ff2d55')):
            a = k*math.pi/4; x, y = n*.5+math.cos(a)*n*.15, n*.5+math.sin(a)*n*.15
            d.ellipse([x-n*.12, y-n*.12, x+n*.12, y+n*.12], fill=c)
    elif kind == 'settings':
        im, d, n = _sq(size, '#8e8e93'); d.ellipse([n*.22, n*.22, n*.78, n*.78], fill='#3a3a3c')
        d.ellipse([n*.38, n*.38, n*.62, n*.62], fill='#8e8e93')
    elif kind == 'uber':
        im, d, n = _sq(size, 'black'); d.text((n*.5, n*.5), 'Uber', fill='white', font=font(int(n*.24), True), anchor='mm')
    elif kind == 'swiggy':
        im, d, n = _sq(size, '#fc8019'); d.ellipse([n*.34, n*.2, n*.66, n*.52], fill='white')
        d.polygon([(n*.35, n*.42), (n*.65, n*.42), (n*.5, n*.78)], fill='white')
    else:
        im, d, n = _sq(size, '#999')
    return _done(im, size)

LAYOUT = [['messages', 'calendar', 'mail', 'spotify'],
          ['photos', 'OURS0', 'maps', 'notion'],
          ['gmail', 'whatsapp', 'swiggy', 'instagram'],
          ['amazon', 'settings', 'spotify', 'uber']]

def homescreen(ours, scale=1, dark=False, layout=LAYOUT, names=None):
    """ours: list of (svg_string, label). Returns RGB image. scale 1 -> 60 px icons, 3 -> 180 px."""
    ic = 60*scale; gx = 27*scale; gy = 30*scale; lab = 16*scale; pad = 26*scale
    cols = len(layout[0]); rows = len(layout)
    Wd = pad*2+cols*ic+(cols-1)*gx; Ht = pad*2+rows*(ic+lab)+(rows-1)*gy
    # wallpaper: soft diagonal blend similar to the reviewer's mock
    wp = Image.new('RGB', (64, 64)); px = wp.load()
    A, B, Cc = ((118, 205, 190), (240, 215, 120), (150, 185, 250)) if not dark else ((24, 40, 60), (50, 34, 40), (14, 18, 34))
    for y in range(64):
        for x in range(64):
            t = (x+y)/126; u = y/63
            c = [int((A[i]*(1-t)+B[i]*t)*(1-u)+Cc[i]*u) for i in range(3)]
            px[x, y] = tuple(c)
    im = wp.resize((Wd, Ht), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4*scale))
    d = ImageDraw.Draw(im)
    for r, row in enumerate(layout):
        for c, k in enumerate(row):
            x = pad+c*(ic+gx); y = pad+r*(ic+lab+gy)
            if k.startswith('OURS'):
                i = int(k[4:])
                if i >= len(ours):
                    continue
                s, label = ours[i]; t = squircle(png(s, ic))
            else:
                t = neighbour(k, ic, dark); label = k.capitalize()
            im.paste(t, (x, y), t)
            d.text((x+ic/2, y+ic+lab*0.62), label, fill='white', font=font(int(10.5*scale)), anchor='mm')
    return im
