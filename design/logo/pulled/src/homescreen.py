"""A simple iOS home-screen mock after the reviewer's idea: busy wallpaper, neighbour tiles (white tiles,
chat bubbles, a gradient camera), labels. mock(subjects, scale, dark) -> PIL RGB image.
subjects: list of (label, RGBA icon image at 60*scale px, unmasked)."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit')
from kit import Image, ImageDraw, font, squircle

def _wall(w, h, dark):
    if dark: stops = [(0.0, (30, 36, 54)), (0.5, (50, 36, 52)), (1.0, (16, 20, 32))]
    else: stops = [(0.0, (130, 206, 196)), (0.28, (240, 222, 132)), (0.52, (246, 178, 150)), (0.78, (156, 188, 250)), (1.0, (150, 188, 252))]
    col = []
    for y in range(h):
        t = y / max(h - 1, 1)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                a, ca = stops[i]; b, cb = stops[i + 1]; k = (t - a) / (b - a)
                col.append(tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3))); break
    im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im)
    for y, c in enumerate(col): d.line([(0, y), (w, y)], fill=c)
    return im

def _tile(kind, n, dark):
    S = n * 4; im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im); u = S / 100
    white = (30, 30, 32) if dark else (255, 255, 255); fg = (236, 236, 236) if dark else (20, 20, 20)
    bg = lambda c: d.rectangle([0, 0, S, S], fill=c)
    if kind == 'messages':
        bg((52, 199, 89)); d.ellipse([20*u, 24*u, 80*u, 66*u], fill='white'); d.polygon([(26*u, 76*u), (32*u, 56*u), (46*u, 62*u)], fill='white')
    elif kind == 'whatsapp':
        bg((37, 211, 102)); d.ellipse([22*u, 24*u, 78*u, 70*u], fill='white'); d.polygon([(24*u, 78*u), (30*u, 58*u), (42*u, 66*u)], fill='white')
    elif kind == 'signal':
        bg((58, 118, 240)); d.ellipse([24*u, 24*u, 76*u, 76*u], fill='white'); d.polygon([(22*u, 80*u), (28*u, 60*u), (40*u, 72*u)], fill='white')
    elif kind == 'gmail':
        bg(white); d.line([(26*u, 66*u), (26*u, 34*u), (50*u, 52*u), (74*u, 34*u), (74*u, 66*u)], fill=(234, 67, 53), width=int(8*u), joint='curve')
    elif kind == 'calendar':
        bg(white); d.text((50*u, 22*u), 'WED', fill=(230, 50, 40), font=font(int(13*u), True), anchor='mm')
        d.text((50*u, 58*u), '16', fill=fg, font=font(int(42*u), True), anchor='mm')
    elif kind == 'notion':
        bg(white); d.rectangle([28*u, 26*u, 72*u, 74*u], outline=fg, width=int(5*u)); d.text((50*u, 50*u), 'N', fill=fg, font=font(int(34*u), True), anchor='mm')
    elif kind == 'amazon':
        bg(white); d.text((50*u, 44*u), 'a', fill=fg, font=font(int(46*u), True), anchor='mm'); d.arc([28*u, 44*u, 72*u, 70*u], 30, 150, fill=(255, 153, 0), width=int(5*u))
    elif kind == 'instagram':
        for y in range(S):
            t = y / S; c = (int(140 + 100 * t), int(60 - 20 * t), int(190 - 140 * t)); d.line([(0, y), (S, y)], fill=c)
        d.rounded_rectangle([24*u, 24*u, 76*u, 76*u], radius=16*u, outline='white', width=int(6*u)); d.ellipse([38*u, 38*u, 62*u, 62*u], outline='white', width=int(6*u))
    elif kind == 'spotify':
        bg((25, 20, 20)); d.ellipse([20*u, 20*u, 80*u, 80*u], fill=(30, 215, 96))
        for k, yy in enumerate((40, 51, 61)): d.arc([30*u + k*3*u, yy*u, 70*u - k*3*u, (yy+24)*u], 200, 340, fill=(25, 20, 20), width=int(5*u))
    elif kind == 'notes':
        bg(white); d.rectangle([0, 0, S, 26*u], fill=(255, 214, 10))
        for yy in (46, 60, 74): d.line([(16*u, yy*u), (84*u, yy*u)], fill=(150, 150, 150), width=int(2.5*u))
    elif kind == 'swiggy':
        bg((252, 128, 25)); d.ellipse([34*u, 24*u, 66*u, 56*u], fill='white'); d.polygon([(36*u, 46*u), (64*u, 46*u), (50*u, 76*u)], fill='white')
    return im.resize((n, n), Image.LANCZOS)

LABEL = dict(messages='Messages', whatsapp='WhatsApp', signal='Signal', gmail='Gmail', calendar='Calendar', notion='Notion',
             amazon='Amazon', instagram='Instagram', spotify='Spotify', notes='Notes', swiggy='Swiggy')
# neighbours chosen to be hard on this mark: white tiles, the chat-bubble family, Instagram's gradient
GRID = ['messages', 'gmail', 'calendar', 'whatsapp', 'notes', None, 'instagram', 'notion', 'signal', None, 'spotify', 'amazon', 'swiggy', None, 'gmail', 'calendar']

def mock(subjects, scale=1, dark=False):
    n = 60 * scale; px_ = 88 * scale; py_ = 100 * scale; mx = 26 * scale; my = 24 * scale
    slots = [k for k in GRID]; idx = [i for i, k in enumerate(slots) if k is None]
    rows = math.ceil(len(slots) / 4); W = mx * 2 + px_ * 3 + n; H = my + rows * py_
    im = _wall(W, H, dark).convert('RGBA'); d = ImageDraw.Draw(im); f = font(max(9, int(11 * scale)))
    si = 0
    for i, k in enumerate(slots):
        x = mx + (i % 4) * px_; y = my + (i // 4) * py_
        if k is None:
            if si >= len(subjects): continue
            lab, ic = subjects[si]; si += 1; t = squircle(ic.resize((n, n), Image.LANCZOS))
        else:
            lab = LABEL[k]; t = squircle(_tile(k, n, dark))
        im.alpha_composite(t, (x, y))
        d.text((x + n / 2, y + n + 6 * scale), lab, fill='white', font=f, anchor='mt')
    return im.convert('RGB')
