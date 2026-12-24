"""Round-1 explorations for 'Underlined you'. Renders explorations/compare.png (1024 + 60/40/29 for each)."""
import sys, math, os
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(__file__))
from kit import *
from geo import *

OUT = os.path.join(os.path.dirname(__file__), '..', 'explorations')
ORB = ('#ffb36b', '#f0567a')   # orbs[0], the orb the app's hash gives the name "Me"

def surface_point(center, widths, x):
    """Top-surface point and upward unit normal of a stroke at x."""
    for i in range(len(center)-1):
        if center[i][0] <= x <= center[i+1][0]: break
    a, b = center[i], center[i+1]; t = (x-a[0])/((b[0]-a[0]) or 1)
    p = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t); w = widths[i]+(widths[i+1]-widths[i])*t
    dx, dy = b[0]-a[0], b[1]-a[1]; d = math.hypot(dx, dy); nx, ny = dy/d, -dx/d
    if ny > 0: nx, ny = -nx, -ny
    return (p[0]+nx*w/2, p[1]+ny*w/2), (nx, ny)

def line_pts(x0, x1, y, w, n=40):
    c = [(x0+(x1-x0)*k/(n-1), y) for k in range(n)]; return c, [w]*n

def e_horizon():
    cx, cy, r = 512, 540, 214; ly, lw, gap = 640, 60, 26
    dome = clip_circle_above(cx, cy, r, ly-lw/2-gap)
    c, w = line_pts(214, 810, ly, lw)
    return [('orb', dome), ('line', stroke_outline(c, w))]

def e_swash():
    n = 60; c = []; w = []
    for k in range(n):
        t = k/(n-1); x = 228+(808-228)*t
        y = 708 - 46*t - 30*math.sin(math.pi*t)*0.6 - 26*max(0, t-0.82)**2/0.0324*0.5
        c.append((x, y)); w.append(78*(1-t)**0.9 + 20*t)
    p, nrm = surface_point(c, w, 520); r = 178
    orb = circle_pts(p[0]+nrm[0]*r, p[1]+nrm[1]*r, r)
    return [('orb', orb), ('line', stroke_outline(c, w))]

def e_part():
    r = 150; cx, cy = 368, 470; ly = cy + r + 30; lw = 60
    c, w = line_pts(cx - 30, 810, ly, lw)
    return [('orb', circle_pts(cx, cy, r)), ('line', stroke_outline(c, w))]

def e_sag():
    n = 80; c = []; w = []; ox = 512; half = 300; dip = 38; y0 = 648; lw = 56
    for k in range(n):
        x = 212 + (812-212)*k/(n-1); u = (x-ox)/half
        y = y0 + (dip*(0.5+0.5*math.cos(math.pi*u)) if abs(u) < 1 else 0)
        c.append((x, y)); w.append(lw)
    r = 182; p, nrm = surface_point(c, w, ox)
    return [('orb', circle_pts(ox, p[1]-r, r)), ('line', stroke_outline(c, w))]

EXPL = [('A horizon', 'orb set into the line: a sun on the horizon', e_horizon),
        ('B swash', 'orb resting on a pen-stroke underline', e_swash),
        ('C part', "the app's own atom: orb, then the owed line", e_part),
        ('D sag', 'the line gives a little under your weight', e_sag)]

def to_svg(shapes, bg=True, dy_opt=-6):
    x0, y0, x1, y1 = bbox([s for _, s in shapes])
    tx = 512-(x0+x1)/2; ty = 512-(y0+y1)/2 + dy_opt
    lx0 = min(p[0] for k, s in shapes if k == 'line' for p in s); lx1 = max(p[0] for k, s in shapes if k == 'line' for p in s)
    defs = lg('o', ORB[0], ORB[1], 0.15, 0.1, 0.9, 0.95) + lgu('u', T['sun'], T['lilac'], lx0, 0, lx1, 0) + lg('bg', T['creamA'], T['creamB'], 0, 0, 0, 1)
    body = (f'<rect width="1024" height="1024" fill="url(#bg)"/>' if bg else '') + f'<g transform="translate({tx:.1f} {ty:.1f})">'
    for k, s in shapes:
        body += f'<path d="{fmt(s)}" fill="url(#{"o" if k=="orb" else "u"})"/>'
    return wrap(body + '</g>', defs), (x1-x0)/1024, (y1-y0)/1024

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.new('RGB', (4*420+40, 640), T['paper50']); d = ImageDraw.Draw(sheet)
    for i, (name, idea, fn) in enumerate(EXPL):
        s, fw, fh = to_svg(fn()); open(f'{OUT}/{name.split()[0]}_{name.split()[1]}.svg', 'w').write(s); png(s, 1024).save(f'{OUT}/{name.split()[0]}_{name.split()[1]}_1024.png')
        x = 30+i*420
        sheet.paste(squircle(png(s, 380)), (x, 70), squircle(png(s, 380)))
        xx = x
        for sz in (60, 40, 29):
            im = squircle(png(s, sz)); sheet.paste(im, (xx, 480+(60-sz)), im); xx += sz+24
        im = squircle(png(s, 120)).resize((60, 60), Image.LANCZOS)
        d.text((x, 20), name, fill=T['paper900'], font=font(26, True))
        d.text((x, 560), idea, fill=T['paper700'], font=font(15))
        d.text((x, 590), f'fill {fw:.0%} x {fh:.0%}', fill=T['paper500'], font=font(14))
    sheet.save(f'{OUT}/compare.png')

# ---------- round 2: refinements of D (sag) ----------
def sag_line(x0=212, x1=812, ox=512, half=300, dip=38, y0=648, lw=56, taper=0.0, lift=0.0, n=90):
    c = []; w = []
    for k in range(n):
        t = k/(n-1); x = x0+(x1-x0)*t; u = (x-ox)/half
        y = y0 + (dip*(0.5+0.5*math.cos(math.pi*u)) if abs(u) < 1 else 0) - lift*t*t
        c.append((x, y)); w.append(lw*(1 - taper*abs(2*t-1)**1.6))
    return c, w

def surf_y(c, w, x):
    return surface_point(c, w, x)[0][1]

def d_cradle(r=182, dip=38, half=300, taper=0.0, lift=0.0, sink=0, gap=22, lw=56):
    c, w = sag_line(half=half, dip=dip, taper=taper, lift=lift, lw=lw)
    p, _ = surface_point(c, w, 512); cy = p[1] - r + sink
    orb = circle_pts(512, cy, r, 160)
    if sink > 0:
        orb = [(x, min(y, surf_y(c, w, min(max(x, 213), 811)) - gap)) for x, y in orb]
    return [('orb', orb), ('line', stroke_outline(c, w))]

REF = [('D1 sag', 'as round 1, tidied', lambda: d_cradle()),
       ('D2 pen', 'tapered ends, deeper narrower dip', lambda: d_cradle(dip=46, half=260, taper=0.55, lw=64)),
       ('D3 lift', 'the lilac end lifts: forward, yolo', lambda: d_cradle(dip=40, half=270, taper=0.45, lift=40, lw=62)),
       ('D4 set-in', 'orb set into the sag: sun in a hammock', lambda: d_cradle(r=196, dip=56, half=280, taper=0.4, sink=70, lw=62))]

def render_round(items, fname):
    sheet = Image.new('RGB', (4*420+40, 640), T['paper50']); d = ImageDraw.Draw(sheet)
    for i, (name, idea, fn) in enumerate(items):
        s, fw, fh = to_svg(fn()); open(f'{OUT}/{name.replace(" ", "_")}.svg', 'w').write(s); png(s, 1024).save(f'{OUT}/{name.replace(" ", "_")}_1024.png')
        x = 30+i*420; im = squircle(png(s, 380)); sheet.paste(im, (x, 70), im); xx = x
        for sz in (60, 40, 29):
            im = squircle(png(s, sz)); sheet.paste(im, (xx, 480+(60-sz)//2), im); xx += sz+24
        d.text((x, 20), name, fill=T['paper900'], font=font(26, True))
        d.text((x, 560), idea, fill=T['paper700'], font=font(15))
        d.text((x, 590), f'fill {fw:.0%} x {fh:.0%}', fill=T['paper500'], font=font(14))
    sheet.save(f'{OUT}/{fname}')

if __name__ == '__main__':
    render_round(REF, 'refine.png')
