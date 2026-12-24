"""A simple iOS home-screen mock (after the reviewer's idea): wallpaper, neighbour tiles, labels.
    mock(subjects, scale=3, dark=False) -> PIL image
subjects: list of (label, PIL RGBA image of the icon at 60*scale px, unmasked) placed in the middle of the grid."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit')
from kit import *

def _wall(w, h, dark):
    im = Image.new('RGB', (w, h)); px = im.load()
    if dark:
        stops = [(0.0, (34, 40, 58)), (0.45, (52, 38, 54)), (1.0, (18, 22, 34))]
    else:
        stops = [(0.0, (126, 206, 196)), (0.3, (240, 222, 130)), (0.55, (246, 176, 150)), (0.8, (152, 186, 250)), (1.0, (150, 188, 252))]
    for y in range(h):
        for x in range(0, w, 1):
            t = min(1, max(0, (y / h) * 0.8 + (x / w) * 0.25))
            for i in range(len(stops) - 1):
                if stops[i][0] <= t <= stops[i + 1][0]:
                    a, ca = stops[i]; b, cb = stops[i + 1]; k = (t - a) / (b - a)
                    px[x, y] = tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3)); break
    return im

def _tile(kind, n, dark):
    """Neighbour icon, drawn at 4x then reduced to n px."""
    S = n * 4; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    white = (28, 28, 30) if dark else (255, 255, 255)
    def bg(c): d.rectangle([0, 0, S, S], fill=c)
    u = S / 100
    if kind == 'messages':
        bg((52, 199, 89)); d.ellipse([22*u, 26*u, 78*u, 66*u], fill='white'); d.polygon([(28*u, 74*u), (34*u, 56*u), (46*u, 62*u)], fill='white')
    elif kind == 'mail':
        bg((27, 138, 255)); d.rectangle([24*u, 32*u, 76*u, 68*u], outline='white', width=int(6*u)); d.line([(24*u, 34*u), (50*u, 54*u), (76*u, 34*u)], fill='white', width=int(6*u))
    elif kind == 'calendar':
        bg(white); d.text((50*u, 22*u), 'WED', fill=(230, 50, 40), font=font(int(13*u), True), anchor='mm')
        d.text((50*u, 58*u), '16', fill=(240, 240, 240) if dark else (20, 20, 20), font=font(int(42*u), True), anchor='mm')
    elif kind == 'gmail':
        bg(white); d.line([(26*u, 66*u), (26*u, 34*u), (50*u, 52*u), (74*u, 34*u), (74*u, 66*u)], fill=(234, 67, 53), width=int(8*u), joint='curve')
    elif kind == 'spotify':
        bg((25, 20, 20)); d.ellipse([20*u, 20*u, 80*u, 80*u], fill=(30, 215, 96))
        for k, yy in enumerate((40, 51, 61)):
            d.arc([30*u + k*3*u, yy*u, 70*u - k*3*u, (yy+24)*u], 200, 340, fill=(25, 20, 20), width=int(5*u))
    elif kind == 'notion':
        bg(white); c = (240, 240, 240) if dark else (10, 10, 10)
        d.rectangle([28*u, 26*u, 72*u, 74*u], outline=c, width=int(5*u)); d.text((50*u, 50*u), 'N', fill=c, font=font(int(34*u), True), anchor='mm')
    elif kind == 'swiggy':
        bg((252, 128, 25)); d.ellipse([34*u, 24*u, 66*u, 56*u], fill='white'); d.polygon([(36*u, 46*u), (64*u, 46*u), (50*u, 76*u)], fill='white')
        d.ellipse([45*u, 35*u, 55*u, 45*u], fill=(252, 128, 25))
    elif kind == 'amazon':
        bg(white); d.text((50*u, 44*u), 'a', fill=(240, 240, 240) if dark else (35, 47, 62), font=font(int(46*u), True), anchor='mm')
        d.arc([28*u, 44*u, 72*u, 70*u], 30, 150, fill=(255, 153, 0), width=int(5*u))
    elif kind == 'photos':
        bg(white)
        cols = [(255, 59, 48), (255, 149, 0), (255, 204, 0), (52, 199, 89), (90, 200, 250), (0, 122, 255), (175, 82, 222), (255, 45, 85)]
        for k, c in enumerate(cols):
            a = k * math.pi / 4; cx, cy = 50*u + 14*u*math.cos(a), 50*u + 14*u*math.sin(a)
            d.ellipse([cx-13*u, cy-13*u, cx+13*u, cy+13*u], fill=c + (215,))
    elif kind == 'maps':
        bg((108, 205, 102)); d.ellipse([36*u, 24*u, 64*u, 52*u], fill=(40, 120, 230)); d.polygon([(37*u, 44*u), (63*u, 44*u), (50*u, 76*u)], fill=(40, 120, 230))
    elif kind == 'notes':
        bg(white); d.rectangle([0, 0, S, 26*u], fill=(255, 214, 10))
        for yy in (46, 60, 74): d.line([(16*u, yy*u), (84*u, yy*u)], fill=(150, 150, 150), width=int(2.5*u))
    elif kind == 'whatsapp':
        bg((37, 211, 102)); d.ellipse([22*u, 24*u, 78*u, 70*u], fill='white'); d.polygon([(24*u, 78*u), (30*u, 58*u), (42*u, 66*u)], fill='white')
    return im.resize((n, n), Image.LANCZOS)

ROW = ['messages', 'gmail', 'calendar', 'mail', 'photos', 'maps', None, 'notes', 'spotify', 'notion', 'swiggy', 'amazon']
LABEL = dict(messages='Messages', gmail='Gmail', calendar='Calendar', mail='Mail', photos='Photos', maps='Maps', notes='Notes',
             spotify='Spotify', notion='Notion', swiggy='Swiggy', amazon='Amazon', whatsapp='WhatsApp')

def mock(subjects, scale=3, dark=False):
    """4 columns; the subjects fill the None slots (and extra rows if there are more of them)."""
    n = 60 * scale; pitch_x = 90 * scale; pitch_y = 98 * scale; mx = 32 * scale; my = 30 * scale
    slots = list(ROW)
    extra = len(subjects) - slots.count(None)
    for k in range(extra):   # further subjects take neighbour slots near the middle
        slots[[5, 7, 4, 9, 10, 1][k]] = None
    rows = math.ceil(len(slots) / 4)
    W_ = mx * 2 + pitch_x * 3 + n; H_ = my + rows * pitch_y + 6 * scale
    im = _wall(W_, H_, dark).convert('RGBA'); d = ImageDraw.Draw(im)
    si = 0
    for i, kind in enumerate(slots):
        x = mx + (i % 4) * pitch_x; y = my + (i // 4) * pitch_y
        if kind is None:
            lab, ic = subjects[si]; si += 1; tile = squircle(ic.resize((n, n), Image.LANCZOS) if ic.size[0] != n else ic)
        else:
            lab = LABEL[kind]; tile = squircle(_tile(kind, n, dark))
        im.alpha_composite(tile, (x, y))
        d.text((x + n / 2, y + n + 7 * scale), lab, fill='white', font=font(int(12 * scale)), anchor='mt')
    return im.convert('RGB')

def strip(icon, scale=1, dark=False, label='soloyolo', kinds=('gmail', None, 'calendar', 'notion'), show=3):
    """One home-screen row at true `scale` (icons 60*scale px), then blown up `show`x with nearest-neighbour so
    the real pixels can be judged."""
    n = 60 * scale; pitch = 90 * scale; mx = 16 * scale; my = 12 * scale
    W_ = mx * 2 + pitch * (len(kinds) - 1) + n; H_ = my + n + 26 * scale
    im = _wall(W_, H_ * 4, dark).crop((0, int(H_ * 1.2), W_, int(H_ * 2.2))).convert('RGBA'); d = ImageDraw.Draw(im)
    for i, kind in enumerate(kinds):
        x = mx + i * pitch
        tile = squircle(icon if kind is None else _tile(kind, n, dark))
        im.alpha_composite(tile, (x, my))
        d.text((x + n / 2, my + n + 5 * scale), label if kind is None else LABEL[kind], fill='white', font=font(int(11 * scale)), anchor='mt')
    im = im.convert('RGB')
    return im.resize((im.size[0] * show, im.size[1] * show), Image.NEAREST) if show > 1 else im
