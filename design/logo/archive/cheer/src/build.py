"""Regenerates everything for the Cheer concept (round 3):  python3 src/build.py
Geometry: FINAL / SMALL in mark.py. Timelines: motion.py. Home-screen mock: homescreen.py.
The wordmark is imported at build time from /home/user/logo2/wordmark (wordmark.py + src/lockup.py).
Deterministic: no clocks, no randomness; every output is rebuilt from the constants in mark.py / motion.py."""
import io, json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'src'))
from mark import *  # noqa
from mark import _doc, GROUNDS, INK, BONE
from kit import squircle, android_preview, safe_zone_check, font
import cairosvg
import motion
from homescreen import homescreen
from PIL import Image, ImageDraw, ImageChops, ImageFilter

D = lambda *p: os.path.join(HERE, *p)
for sub in ('svg', 'svg/icon-composer', 'png', 'motion', 'lockups', 'check', 'explorations/r3'):
    os.makedirs(D(sub), exist_ok=True)

def save_svg(name, s): open(D('svg', name), 'w').write(s)
def save_png(name, im): im.save(D('png', name))
def raster(svg, w, h=None):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=w, output_height=h or w))).convert('RGBA')

def mark_svg(g, style, ground, vb):
    """Mark only, transparent, any viewBox (x0,y0,w,h)."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(str(v) for v in vb)}" '
            f'width="{vb[2]:.0f}" height="{vb[3]:.0f}">{paint(g, style, ground)}</svg>')

# ------------------------------------------------------------------ geometry
G = fit(FINAL)                                   # iOS master, 1024: longest side 600, stroke 80, head 184, gaps 45
GS = fit(SMALL)                                  # <=40 px cut
ANDROID_R = 288                                  # farthest ink radius on the 108dp layer (band 280-295 of 312.9)
GA = place_circle(G, ANDROID_R)
GAS = place_circle(GS, ANDROID_R)
SPLASH_R = 330                                   # of 384 on the 1152 Android-12 splash canvas (limit 345)
GSP = place_circle(G, SPLASH_R, c=(576, 576))

def snap_stem_48(g):
    """Android 48 px: lengthen/shorten the stem by < 1 output px so its bottom terminal lands on a pixel edge.
    android_preview crops the 72dp window [170, 853) of the 1024 layer, then it is resized to 48."""
    k = 48/683; yb = g['S'][1] + g['w']/2; yp = (yb-170)*k; dy = (round(yp)-yp)/k
    dx_, dy_ = g['S'][0]-g['V'][0], g['S'][1]-g['V'][1]; L = math.hypot(dx_, dy_); dl = dy*L/dy_
    o = dict(g); o['S'] = (g['V'][0]+dx_*(L+dl)/L, g['V'][1]+dy_*(L+dl)/L); return o, round(dy, 2)
GAS, SNAP48 = snap_stem_48(GAS)

# ------------------------------------------------------------------ default ground (ROUND3 rule, computed)
CONTRAST = {gr: contrast(G, gr) for gr in ('cream', 'amber', 'night')}
CONTRAST['tinted'] = contrast(G, 'black', 'tinted')
AMBER_OK = min(CONTRAST['amber'].values()) >= 1.8
DEFAULT_OVERRIDE = None                          # set to 'amber' to ship amber as default despite the head contrast
DEFAULT = DEFAULT_OVERRIDE or ('amber' if AMBER_OK else 'cream')   # amber is the set default unless the mark fails on it
OTHER = 'cream' if DEFAULT == 'amber' else 'amber'
ST = 'ink'

def run():
    stats = dict(default_ground=DEFAULT, contrast_vs_ground=CONTRAST, amber_passes_1_8=AMBER_OK)
    construction()

    # ---- iOS: light on both grounds, dark, dark transparent, tinted (+ <=40 px cuts)
    ios = {'light-cream': icon_svg(G, ST, 'cream'), 'light-amber': icon_svg(G, ST, 'amber'),
           'dark': icon_svg(G, ST, 'night'), 'dark-transparent': icon_svg(G, ST, 'night', bg=False),
           'tinted': icon_svg(G, 'tinted', 'black')}
    for k, s in ios.items():
        save_svg(f'ios-{k}.svg', s); save_png(f'ios-{k}-1024.png', png(s, 1024))
    small = {'light-cream': icon_svg(GS, ST, 'cream'), 'light-amber': icon_svg(GS, ST, 'amber'),
             'dark': icon_svg(GS, ST, 'night'), 'tinted': icon_svg(GS, 'tinted', 'black')}
    for k, s in small.items(): save_svg(f'ios-{k}-small.svg', s)
    BIG = {k: png(ios[k], 1024) for k in ('light-cream', 'light-amber', 'dark', 'tinted')}
    SM = {k: png(s, 1024) for k, s in small.items()}
    for k in ('light-cream', 'light-amber', 'dark', 'tinted'):
        for px in (180, 120, 87, 80, 60, 58, 40, 29):
            save_png(f'ios-{k}-{px}.png', (SM[k] if px <= 40 else BIG[k]).resize((px, px), Image.LANCZOS))
    ic = D('svg', 'icon-composer')
    for gr in ('cream', 'amber', 'night'):
        open(f'{ic}/0-background-{gr}.svg', 'w').write(bg_svg(gr))
    open(f'{ic}/1-body.svg', 'w').write(icon_svg(G, ST, 'cream', bg=False, parts=('body',)))
    open(f'{ic}/1-body-dark.svg', 'w').write(icon_svg(G, ST, 'night', bg=False, parts=('body',)))
    open(f'{ic}/2-head.svg', 'w').write(icon_svg(G, ST, 'cream', bg=False, parts=('head',)))
    open(f'{ic}/2-head-dark.svg', 'w').write(icon_svg(G, ST, 'night', bg=False, parts=('head',)))

    x0, y0, x1, y1 = bbox(G); cx, cy = centroid(G); ox, oy = optical_centre(G)
    stats['mark'] = dict(w=round(x1-x0), h=round(y1-y0), bbox_centre=[round((x0+x1)/2), round((y0+y1)/2)],
                         centroid=[round(cx), round(cy)], optical_centre=[round(ox, 1), round(oy, 1)],
                         stroke=round(G['w'], 1), head_d=round(2*G['r'], 1), head_to_stroke=round(2*G['r']/G['w'], 2),
                         head_gaps=head_gaps(G), fillet_crotch=round(G['rf_top'], 1), fillet_shoulders=round(G['rf_low'], 1),
                         ink_cover=round(ink_cover(G), 3), small_stroke_at_29px=round(GS['w']*29/1024, 2),
                         small_head_gaps=head_gaps(GS))

    # ---- Android adaptive (fg is the same on every light ground now: one head colour)
    fg = icon_svg(GA, ST, 'cream', bg=False); mono = icon_svg(GA, f'mono:{INK}', bg=False)
    save_svg('android-fg.svg', fg); save_svg('android-mono.svg', mono)
    save_svg('android-fg-dark.svg', icon_svg(GA, ST, 'night', bg=False))
    for gr in ('amber', 'cream', 'night'): save_svg(f'android-bg-{gr}.svg', bg_svg(gr))
    for px in (432, 1024):
        save_png(f'android-fg-{px}.png', png(fg, px)); save_png(f'android-mono-{px}.png', png(mono, px))
        for gr in ('amber', 'cream'): save_png(f'android-bg-{gr}-{px}.png', png(bg_svg(gr), px))
    stats['android'] = dict(max_radius=round(max_radius(GA), 1), max_radius_small=round(max_radius(GAS), 1),
                            stroke=round(GA['w'], 1), safe_r=312.9,
                            outside_safe=dict(fg=safe_zone_check(fg), mono=safe_zone_check(mono),
                                              fg_small=safe_zone_check(icon_svg(GAS, ST, DEFAULT, bg=False))),
                            stem_snap_48px_shift_px1024=SNAP48)
    comp = png(bg_svg(DEFAULT), 1024); comp.alpha_composite(png(fg, 1024))
    a_circle = android_preview(comp.copy(), 'circle'); a_square = android_preview(comp.copy(), 'squircle')
    comp_o = png(bg_svg(OTHER), 1024); comp_o.alpha_composite(png(fg, 1024))
    themed = png(_doc(f'<rect width="{W}" height="{W}" fill="#fbf1dc"/>'), 1024)
    themed.alpha_composite(png(icon_svg(GA, 'mono:#3a2b10', bg=False), 1024)); a_themed = android_preview(themed, 'circle')
    themed_d = png(_doc(f'<rect width="{W}" height="{W}" fill="#2b2516"/>'), 1024)
    themed_d.alpha_composite(png(icon_svg(GA, 'mono:#ffc35a', bg=False), 1024))
    save_png('android-preview-circle.png', a_circle); save_png('android-preview-rounded.png', a_square)
    save_png(f'android-preview-circle-{OTHER}.png', android_preview(comp_o, 'circle'))
    save_png('android-preview-themed.png', a_themed); save_png('android-preview-themed-dark.png', android_preview(themed_d, 'circle'))
    comp_s = png(bg_svg(DEFAULT), 1024); comp_s.alpha_composite(png(icon_svg(GAS, ST, DEFAULT, bg=False), 1024))
    save_png('android-48.png', android_preview(comp_s, 'circle').resize((48, 48), Image.LANCZOS))

    # ---- splash + launch marks
    for mode, gr in (('light', 'cream'), ('dark', 'night')):
        s = mark_svg(GSP, ST, gr, (0, 0, 1152, 1152)); save_svg(f'splash-android12-{mode}.svg', s)
        raster(s, 1152).save(D('png', f'splash-android12-{mode}-1152.png'))
        x0, y0, x1, y1 = bbox(G); pad = 0.04*(y1-y0)
        save_svg(f'launch-mark-{mode}.svg', mark_svg(G, ST, gr, (round(x0-pad, 1), round(y0-pad, 1),
                                                                 round(x1-x0+2*pad, 1), round(y1-y0+2*pad, 1))))
    stats['splash_max_radius_in_1152'] = round(max_radius(GSP, (576, 576)), 1)

    # ---- motion (reveal = default ground; the other light ground and night also shipped)
    GSPL = place_circle(G, 1024*SPLASH_R/1152)
    runs = (('reveal', 'reveal', G, DEFAULT, True), (f'reveal-{OTHER}', 'reveal', G, OTHER, True),
            ('reveal-dark', 'reveal', G, 'night', True), ('splash', 'splash', GSPL, DEFAULT, False))
    for name, kind, g, gr, bg in runs:
        an = motion.build_lottie(g, kind, gr, bg=bg); jp = D('motion', f'{name}.json'); motion.save_lottie(an, jp)
        motion.gif_from_lottie(jp, D('motion', f'{name}.gif'),
                               under=GROUNDS[gr][0] if gr != 'night' else '#0e0d0b')
        stats[f'{name}_ms'] = round(1000*an.out_point/motion.FPS)
    for name, gr in (('reveal', DEFAULT), (f'reveal-{OTHER}', OTHER), ('reveal-dark', 'night')):
        open(D('motion', f'{name}.svg'), 'w').write(motion.css_svg(G, 'reveal', gr))
    key = {'cream': 'light-cream', 'amber': 'light-amber', 'night': 'dark'}
    for name, gr in (('reveal', DEFAULT), (f'reveal-{OTHER}', OTHER), ('reveal-dark', 'night')):
        last = motion.frame_png(D('motion', f'{name}.json'), motion.timeline('reveal')[1], 512).convert('RGB')
        stat = png(ios[key[gr]], 512).convert('RGB'); diff = ImageChops.difference(last, stat)
        px = list(diff.getdata())
        stats[f'{name}_end_vs_static'] = dict(max=max(max(p) for p in px), px_over_24=sum(1 for p in px if max(p) > 24))
    sp_last = motion.frame_png(D('motion', 'splash.json'), motion.timeline('splash')[1], 512, under=GROUNDS[DEFAULT][0]).convert('RGB')
    sp_stat = Image.new('RGBA', (1024, 1024), GROUNDS[DEFAULT][0]); sp_stat.alpha_composite(png(icon_svg(GSPL, ST, DEFAULT, bg=False), 1024))
    px = list(ImageChops.difference(sp_last, sp_stat.resize((512, 512), Image.LANCZOS).convert('RGB')).getdata())
    stats['splash_end_vs_static'] = dict(max=max(max(p) for p in px), px_over_24=sum(1 for p in px if max(p) > 24))

    # ---- lockups (wordmark imported at build time)
    lk = lockups(); stats['lockups'] = lk

    # ---- home-screen check
    hs = {}
    for name, k, dark in (('light-cream', 'light-cream', False), ('light-amber', 'light-amber', False), ('dark', 'dark', True)):
        for sc in (1, 3):
            im = homescreen([BIG[k]], ['soloyolo'], sc, dark); im.save(D('check', f'homescreen-{name}-{sc}x.png'))
            hs[(name, sc)] = im
    both = homescreen([BIG['light-cream'], BIG['light-amber'], SM['light-cream'], SM['light-amber']],
                      ['cream', 'amber', 'cream', 'amber'], 1, False)
    both.save(D('check', 'homescreen-both-grounds-1x.png'))

    junction()
    hero(BIG)
    sheet(BIG, a_circle, a_themed, SM, hs, lk)
    json.dump(stats, open(D('check', 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats, indent=1))

# ------------------------------------------------------------------ lockups
def tile_icon(ground):
    """callable(x, y, size) for lockup.py: the icon on its tile, corners clipped (lockups only)."""
    def fn(x, y, size):
        r = 1024*0.2237
        return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">'
                f'<clipPath id="tc"><rect width="1024" height="1024" rx="{r:.1f}"/></clipPath>'
                f'<g clip-path="url(#tc)">{bg_rect(ground)}{paint(G, ST, ground)}</g></svg>')
    return fn

def bare_mark(ground):
    def fn(x, y, size):
        return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">'
                f'{paint(G, ST, ground)}</svg>')
    return fn

def tile_separates(tile_ground, page_hex, need=1.25):
    """Does the tile's ground read against the page? (worst point of its vertical gradient)"""
    a, b = GROUNDS[tile_ground]
    return min(ratio(rgb(a), rgb(page_hex)), ratio(rgb(b), rgb(page_hex))) >= need

def lockups():
    for p in ('/home/user/logo2/wordmark', '/home/user/logo2/wordmark/src'):
        if p not in sys.path: sys.path.insert(0, p)
    try:
        import importlib, wordmark, lockup
        importlib.reload(wordmark); importlib.reload(lockup)
    except Exception as e:  # noqa
        print('wordmark import failed:', e); return f'skipped: wordmark import failed ({e})'
    xh = 120; out = {}
    pages = dict(cream=dict(page='#f6f4ef', word=INK, tile='amber'),        # never a cream tile on a cream page
                 night=dict(page='#0e0d0b', word=BONE, tile='night'))
    for pg, c in pages.items():
        use_tile = tile_separates(c['tile'], c['page'])
        out[f'{pg}_page_uses'] = f'{c["tile"]} tile' if use_tile else 'tileless bone mark (dark tile does not separate)'
        for kind, fn, tr, gr in (('horizontal', lockup.horizontal, 2.0, 0.8), ('stacked', lockup.stacked, 3.4, 1.0)):
            if use_tile:
                body, w, h = fn('mono', xh, c['word'], icon=tile_icon(c['tile']), tile_ratio=tr, gap_ratio=gr, y_form='v')
            else:
                body, w, h = fn('mono', xh, c['word'], icon=bare_mark('night'), gap_ratio=gr, y_form='v',
                                mark_stroke=G['w'], mark_bbox=bbox(G))
            pad = xh*1.0          # clear space: 1 x-height
            Wd, Hd = w + 2*pad, h + 2*pad
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd:.2f} {Hd:.2f}" width="{Wd:.0f}" height="{Hd:.0f}">'
                   f'<title>soloyolo</title><rect width="{Wd:.2f}" height="{Hd:.2f}" fill="{c["page"]}"/>'
                   f'<g transform="translate({pad:.2f} {pad:.2f})">{body}</g></svg>')
            name = f'lockup-{kind}-mono-{pg}'
            open(D('lockups', f'{name}.svg'), 'w').write(svg)
            raster(svg, int(round(Wd)), int(round(Hd))).save(D('lockups', f'{name}.png'))
            out[name] = [round(Wd), round(Hd)]
    m = wordmark.info('mono', x_height_px=xh, y_form='v')
    out['letter_stroke_per_tile'] = round(m['stroke']/(2.0*xh)*1024, 1)
    out['icon_stroke_per_tile'] = round(G['w'], 1)
    return out

# ------------------------------------------------------------------ pictures
def construction():
    im = png(icon_svg(G, ST, 'cream'), 1024); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, 1025, 64):
        d.line([(i, 0), (i, 1024)], fill=(22, 21, 15, 28)); d.line([(0, i), (1024, i)], fill=(22, 21, 15, 28))
    d.line([(512, 0), (512, 1024)], fill=(209, 95, 248, 120)); d.line([(0, 512), (1024, 512)], fill=(209, 95, 248, 120))
    x0, y0, x1, y1 = bbox(G); d.rectangle([x0, y0, x1, y1], outline=(255, 123, 2, 200), width=2)
    d.line([G['L'], G['V'], G['R']], fill=(255, 255, 255, 220), width=3); d.line([G['V'], G['S']], fill=(255, 255, 255, 220), width=3)
    for k in ('L', 'V', 'R', 'S'):
        p = G[k]; d.ellipse([p[0]-6, p[1]-6, p[0]+6, p[1]+6], fill=(209, 95, 248, 255))
    for c in corners(G):
        cc, rf = c['C'], c['rf']; d.ellipse([cc[0]-rf, cc[1]-rf, cc[0]+rf, cc[1]+rf], outline=(66, 0, 255, 200), width=2)
    (hx, hy), r = G['H'], G['r']; gp = G['gap']
    d.ellipse([hx-r-gp, hy-r-gp, hx+r+gp, hy+r+gp], outline=(209, 95, 248, 160), width=2)
    ox, oy = optical_centre(G); d.ellipse([ox-7, oy-7, ox+7, oy+7], outline=(66, 0, 255, 255), width=3)
    gaps = head_gaps(G)
    d.text((24, 980), f'mark {x1-x0:.0f} x {y1-y0:.0f}  stroke {G["w"]:.0f} everywhere  head {2*r:.0f}  gaps L {gaps["L"]:.0f} / R {gaps["R"]:.0f}  '
           f'fillets {G["rf_top"]:.0f} / {G["rf_low"]:.0f}  ink {ink_cover(G)*100:.1f}%', font=font(18), fill='#16150f')
    im.save(D('explorations', 'r3', 'construction.png'))

def junction():
    """r2 vs r3 junction at 1024, 2x zoom (only if the r2 export is still there)."""
    old = D('r2', 'png', 'ios-light-cream-1024.png')
    new = png(icon_svg(G, ST, 'cream'), 1024)
    sh = Image.new('RGB', (1680, 900), '#f6f4ef'); d = ImageDraw.Draw(sh)
    box = (300, 420, 700, 820)
    if os.path.exists(old):
        sh.paste(Image.open(old).convert('RGB').crop(box).resize((800, 800), Image.LANCZOS), (30, 70))
        d.text((30, 24), 'round 2: pinched crotch, bulging left shoulder, stem 83 vs arms 89', font=font(22), fill='#16150f')
    sh.paste(new.convert('RGB').crop(box).resize((800, 800), Image.LANCZOS), (850, 70))
    d.text((850, 24), f'round 3: one outline, stroke {G["w"]:.0f} everywhere, fillets {G["rf_top"]:.0f} / {G["rf_low"]:.0f}',
           font=font(22), fill='#16150f')
    sh.save(D('explorations', 'r3', 'junction.png'))

def _shadowed(page, tile, xy):
    a = tile.split()[-1]; sh = Image.new('RGBA', tile.size, (40, 30, 10, 0)); sh.putalpha(a.point(lambda v: v*0.16))
    pad = 40; big = Image.new('RGBA', (tile.size[0]+2*pad, tile.size[1]+2*pad), (0, 0, 0, 0)); big.paste(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(14)); page.alpha_composite(big, (xy[0]-pad, xy[1]-pad+10)); page.alpha_composite(tile, xy)

def hero(BIG):
    W_, H_ = 1600, 900; pg = Image.new('RGBA', (W_, H_), '#f6f4ef')
    n = 360; gap = 96; x = (W_ - 2*n - gap)//2; y = 120
    _shadowed(pg, squircle(BIG[f'light-{DEFAULT}'].resize((n, n), Image.LANCZOS)), (x, y))
    _shadowed(pg, squircle(BIG['dark'].resize((n, n), Image.LANCZOS)), (x + n + gap, y))
    lp = D('lockups', 'lockup-horizontal-mono-cream.png')
    if os.path.exists(lp):
        lk = Image.open(lp).convert('RGBA'); k = 620/lk.size[0]
        lk = lk.resize((620, int(lk.size[1]*k)), Image.LANCZOS)
        pg.alpha_composite(lk, ((W_-lk.size[0])//2, y + n + (H_ - y - n - lk.size[1])//2 - 10))
    pg.convert('RGB').save(D('hero.png'))

def sheet(BIG, AC, AT, SM, hs, lk):
    W_, H_ = 1720, 1040; sh = Image.new('RGB', (W_, H_), '#f6f4ef'); d = ImageDraw.Draw(sh)
    ink, mut = '#16150f', '#6b675e'; dk = f'light-{DEFAULT}'
    d.text((48, 32), 'Cheer', font=font(42, True), fill=ink)
    d.text((48, 88), 'A Y for yolo: one person, arms up on their own. The arms are a tick in one pen stroke (a promise kept); '
           'the head is the sun.', font=font(20), fill=mut)
    y = 132; x = 48
    for k, lab in ((dk, f'iOS light, {DEFAULT} (default)'), ('dark', 'iOS dark'), ('tinted', 'iOS tinted')):
        t = squircle(BIG[k]).resize((220, 220), Image.LANCZOS); sh.paste(t, (x, y), t)
        d.text((x, y + 228), lab, font=font(16), fill=mut); x += 244
    for im, lab in ((AC, 'Android'), (AT, 'Android themed')):
        t = im.resize((170, 170), Image.LANCZOS); sh.paste(t, (x, y + 25), t)
        d.text((x, y + 228), lab, font=font(16), fill=mut); x += 194
    lx = x + 6
    for px in (120, 80, 58):
        src = BIG[dk]
        t = squircle(src.resize((px, px), Image.LANCZOS)); sh.paste(t, (lx, y + 120 - px), t); lx += px + 16
    lx = x + 6
    for gr in (DEFAULT, OTHER):
        for px in (60, 40, 29):
            src = SM[f'light-{gr}'] if px <= 40 else BIG[f'light-{gr}']
            t = squircle(src.resize((px, px), Image.LANCZOS)); sh.paste(t, (lx, y + 200 - px), t); lx += px + 12
        lx += 4
    d.text((x + 6, y + 228), f'60/40/29 @1x, {DEFAULT} | {OTHER} (<=40 px cut)', font=font(16), fill=mut)
    # row 2: grounds, lockups, home screen
    y = 400
    d.text((48, y), 'Both grounds', font=font(18, True), fill=ink)
    for i, gr in enumerate((DEFAULT, OTHER)):
        t = squircle(BIG[f'light-{gr}']).resize((150, 150), Image.LANCZOS); sh.paste(t, (48 + i*166, y + 34), t)
        d.text((48 + i*166, y + 190), gr + (' (default)' if gr == DEFAULT else ''), font=font(15), fill=mut)
    lx = 400
    d.text((lx, y), 'Lockups: amber tile on cream, bare mark on night', font=font(18, True), fill=ink)
    if isinstance(lk, dict):
        hc = Image.open(D('lockups', 'lockup-horizontal-mono-cream.png')); hn = Image.open(D('lockups', 'lockup-horizontal-mono-night.png'))
        sc = Image.open(D('lockups', 'lockup-stacked-mono-cream.png')); sn = Image.open(D('lockups', 'lockup-stacked-mono-night.png'))
        yy = y + 34
        for im in (hc, hn):
            t = im.resize((270, int(im.size[1]*270/im.size[0])), Image.LANCZOS); sh.paste(t, (lx, yy)); yy += t.size[1] + 8
        ks = 196/max(sc.size[1], sn.size[1]); xx = lx + 284
        for im in (sc, sn):
            t = im.resize((int(im.size[0]*ks), int(im.size[1]*ks)), Image.LANCZOS); sh.paste(t, (xx, y + 34)); xx += t.size[0] + 10
    else:
        d.text((lx, y + 40), str(lk), font=font(16), fill=mut)
    hx = 1290
    d.text((hx, y), f'Home screen, 1x ({DEFAULT} | {OTHER})', font=font(18, True), fill=ink)
    a = hs[(dk, 1)].convert('RGB'); c = hs[(f'light-{OTHER}', 1)].convert('RGB')
    sh.paste(a.crop((8, 30, 208, 200)), (hx, y + 34)); sh.paste(c.crop((8, 30, 208, 200)), (hx + 206, y + 34))
    d.text((hx, y + 210), 'neighbours: Messages, Mail, Calendar, Gmail, Maps', font=font(13), fill=mut)
    # motion strip
    y2 = 650
    d.text((48, y2), 'Reveal 1.4 s: the tick is written in one stroke, the body drops out of V, the flick settles, the '
           'junction closes, the sun rises 40 px as it pops (1.1x).', font=font(18, True), fill=ink)
    x = 48
    for fr in (10, 18, 26, 38, 50, 58, 66, 84):
        t = squircle(motion.frame_png(D('motion', 'reveal.json'), fr, 178, under=GROUNDS[DEFAULT][0])); sh.paste(t, (x, y2 + 38), t)
        d.text((x, y2 + 222), f'{fr/60:.2f} s', font=font(15), fill=mut); x += 178 + 22
    d.text((48, y2 + 256), 'Splash cut 0.8 s, same story. Lottie 60 fps; every GIF is rendered from its saved Lottie JSON; '
           'reveal*.svg are CSS-animated with a reduced-motion end frame.', font=font(16), fill=mut)
    d.text((48, y2 + 284), f'Default ground: {DEFAULT} (head contrast on amber '
           f'{CONTRAST["amber"]["head"]}:1, rule 1.8:1). {OTHER} ships as ios-light-{OTHER}. Junction fix: explorations/r3/junction.png',
           font=font(16), fill=mut)
    sh = sh.crop((0, 0, W_, y2 + 320)); sh.save(D('sheet.png'))

if __name__ == '__main__':
    run()
