"""Regenerates everything for the 'Pulled out' concept, round 3: the icon set (both light grounds), Android, splash,
motion (Lottie + GIFs rendered from it + CSS SVG), lockups with the shared wordmark (imported at build time),
the home-screen check, sheet.png and hero.png. Deterministic; no explorations.   Run: python3 src/build.py"""
import os, sys, io, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import *
from geom import to_d, bbox
import mark as Mk
from mark import (MASTER, MASTER_FIX, SMALL, SMALL_FIX, fit, fit_in_circle, bubble_nodes, pill_nodes, ring_nodes, grad,
                  max_radius, measures, optical, bounds, INK, BONE, PAPER, G_LIGHT, G_NIGHT, AMBER, CREAM, NIGHT)
import motion, homescreen

SV, PN, MO, LK, CK = (os.path.join(ROOT, d) for d in ('svg', 'png', 'motion', 'lockups', 'check'))
for d in (SV, PN, MO, LK, CK, f'{SV}/icon-composer'): os.makedirs(d, exist_ok=True)
def w(path, s): open(path, 'w').write(s); return s

M = fit(MASTER, 640, MASTER_FIX)                  # iOS master: longest side 640, bar 88, moat 28, optical centre (512,512)
S = fit(SMALL, 656, SMALL_FIX)                    # hinted cut for <=40 px: bar 112 (3.2 px at 29), moat 38
A, KA = fit_in_circle(M, 292, fix=dict(g=30), ring=True)      # Android fg (paper ring is ink): farthest point r=292 of 312.9
AM, KM = fit_in_circle(M, 288, fix=dict(g=32))                # Android mono (knock-out, no ring): bar end at r=288
SPL = 340 * 1024 / 1152                                       # splash: farthest ink 340 of 384 at 1152
AS, KS = fit_in_circle(M, SPL, ring=True)                     # light splash (with ring)
ASD, KSD = fit_in_circle(M, SPL)                              # night splash (knock-out)
GROUNDS = dict(cream=CREAM, amber=AMBER, dark=NIGHT)

def paints(mode):
    """(ground pair or None, bubble colour, line paint kind) for an appearance."""
    if mode in ('cream', 'amber'): return GROUNDS[mode], INK, G_LIGHT     # + the paper ring (see icon_parts)
    if mode == 'dark': return NIGHT, BONE, G_NIGHT
    if mode == 'tinted': return ('#000000', '#000000'), '#a0a0a0', '#ffffff'   # secondary 160, hero 255
    if mode == 'mono': return None, '#ffffff', '#ffffff'

def icon_parts(P, mode, bg=True, pre=''):
    """(defs, body) so the art can be embedded (lockups) or wrapped (icons). pre prefixes the ids."""
    gr, bub, line = paints(mode); defs = body = ''
    if bg and gr:
        defs += lg(pre + 'bg', gr[0], gr[1], 0, 0, 0, 1); body += f'<rect width="1024" height="1024" fill="url(#{pre}bg)"/>'
    if isinstance(line, tuple): defs += grad(pre + 'u', P, line); lp = f'url(#{pre}u)'
    else: lp = line
    body += f'<path id="{pre}bubble" d="{to_d(bubble_nodes(P))}" fill="{bub}"/>'
    if mode in ('cream', 'amber'): body += f'<path id="{pre}moat" d="{to_d(ring_nodes(P))}" fill="{PAPER}"/>'
    body += f'<path id="{pre}promise" d="{to_d(pill_nodes(P))}" fill="{lp}"/>'
    return defs, body

def icon(P, mode, bg=True):
    d, b = icon_parts(P, mode, bg); return wrap(b, d)

def save_png(svg, path, size): im = png(svg, size); im.save(path); return im

# ---------------------------------------------------------------- static set
LADDER = (1024, 180, 120, 87, 80, 60, 58)
def static():
    out = {}
    names = {'cream': 'ios-light-cream', 'amber': 'ios-light-amber', 'dark': 'ios-dark', 'tinted': 'ios-tinted'}
    for mode, nm in names.items():
        out[nm] = w(f'{SV}/{nm}.svg', icon(M, mode)); out[nm + '-small'] = w(f'{SV}/{nm}-small.svg', icon(S, mode))
        for sz in LADDER: save_png(out[nm], f'{PN}/{nm}-{sz}.png', sz)
        for sz in (40, 29): save_png(out[nm + '-small'], f'{PN}/{nm}-{sz}.png', sz)   # hinted art at the two smallest sizes
    out['ios-dark-transparent'] = w(f'{SV}/ios-dark-transparent.svg', icon(M, 'dark', bg=False))
    save_png(out['ios-dark-transparent'], f'{PN}/ios-dark-transparent-1024.png', 1024)
    # Icon Composer layers: one background per ground, the bubble and the line as separate foreground groups
    for g, (a, b) in GROUNDS.items():
        w(f'{SV}/icon-composer/0-bg-{g}.svg', wrap('<rect width="1024" height="1024" fill="url(#bg)"/>', lg('bg', a, b, 0, 0, 0, 1)))
    w(f'{SV}/icon-composer/1-bubble.svg', wrap(f'<path d="{to_d(bubble_nodes(M))}" fill="{INK}"/>'))
    w(f'{SV}/icon-composer/1-bubble-dark.svg', wrap(f'<path d="{to_d(bubble_nodes(M))}" fill="{BONE}"/>'))
    w(f'{SV}/icon-composer/2-line.svg', wrap(f'<path d="{to_d(ring_nodes(M))}" fill="{PAPER}"/><path d="{to_d(pill_nodes(M))}" fill="url(#u)"/>', grad('u', M, G_LIGHT)))
    w(f'{SV}/icon-composer/2-line-dark.svg', wrap(f'<path d="{to_d(pill_nodes(M))}" fill="url(#u)"/>', grad('u', M, G_NIGHT)))
    # Android adaptive (amber background recommended; cream kept as the alternative)
    fg = w(f'{SV}/android-fg.svg', icon(A, 'amber', bg=False))
    bgs = {g: w(f'{SV}/android-bg-{g}.svg', wrap('<rect width="1024" height="1024" fill="url(#bg)"/>', lg('bg', *GROUNDS[g], 0, 0, 0, 1))) for g in ('amber', 'cream')}
    mono = w(f'{SV}/android-mono.svg', icon(AM, 'mono', bg=False))
    for sz in (432, 1024):
        save_png(fg, f'{PN}/android-fg-{sz}.png', sz); save_png(mono, f'{PN}/android-mono-{sz}.png', sz)
        for g, s in bgs.items(): save_png(s, f'{PN}/android-bg-{g}-{sz}.png', sz)
    out.update(fg=fg, mono=mono, bg_amber=bgs['amber'], bg_cream=bgs['cream'])
    out['safe_fg'] = safe_zone_check(fg); out['safe_mono'] = safe_zone_check(mono)
    out['r_fg'] = max_radius(A, ring=True); out['r_mono'] = max_radius(AM)
    # Android 12 splash (no icon background; window background = the ground) + iOS / Expo launch marks
    sp = w(f'{SV}/android12-splash.svg', icon(AS, 'amber', bg=False)); save_png(sp, f'{PN}/android12-splash-1152.png', 1152)
    spd = w(f'{SV}/android12-splash-dark.svg', icon(ASD, 'dark', bg=False)); save_png(spd, f'{PN}/android12-splash-dark-1152.png', 1152)
    out['safe_splash'] = safe_zone_check(sp, r=1024 * 192 / 288 / 2); out['r_splash'] = max_radius(AS, ring=True)
    out['r_splash_dark'] = max_radius(ASD)
    for mode, nm in (('amber', 'light'), ('dark', 'dark')):
        s = icon(M, mode, bg=False)
        b = bbox(bubble_nodes(M)); p = bbox(ring_nodes(M)); x0, y0, x1, y1 = min(b[0], p[0]) - 24, min(b[1], p[1]) - 24, max(b[2], p[2]) + 24, max(b[3], p[3]) + 24
        s = s.replace('viewBox="0 0 1024 1024" width="1024" height="1024"', f'viewBox="{x0:.0f} {y0:.0f} {x1-x0:.0f} {y1-y0:.0f}" width="{x1-x0:.0f}" height="{y1-y0:.0f}"')
        w(f'{SV}/launch-mark-{nm}.svg', s)
    return out

# ---------------------------------------------------------------- CSS-animated reveal.svg
def reveal_css(P, ground='cream'):
    """Self-contained CSS-animated SVG, same story and timing as the Lottie. The un-animated attributes are the final
    frame, so prefers-reduced-motion (or no CSS) shows the static icon."""
    T_ = motion.TIMES['reveal']; n = T_['n']; D = n / 60 + 1.2      # play, then hold the mark 1.2 s, loop
    gA, gB = dict(cream=CREAM, amber=AMBER)[ground]
    py, h, g, xL, xR = P['py'], P['h'], P['g'], P['xL'], P['xR']; r = h / 2; cx, R = P['cx'], P['R']
    th = h * 0.42; lx = cx - R * 0.58; s1 = cx + R * 0.36
    rows = [(py - 2 * h * .75, cx + R * .50), (py - h * .75, cx + R * .22)]
    X0, X1 = lx, xR - r + 14
    L = X1 - X0; fx0, fx1 = xL + r, xR - r
    def dash(a, b): return f'stroke-dasharray:{b-a:.1f} {L+400:.1f};stroke-dashoffset:{-(a-X0):.1f}'
    tip = Mk.tail_tip(P)
    pc = lambda fr: f'{fr / 60 / D * 100:.2f}%'
    (pa, pb), (ty0, ty1), (w0, w1), (f0, f1), (p0, p1), (sa, sb) = (T_[k] for k in ('pop', 'type', 'warm', 'fall', 'pull', 'settle'))
    E_OUT, E_IO, E_PULL = 'cubic-bezier(.16,1,.3,1)', 'cubic-bezier(.65,0,.35,1)', 'cubic-bezier(.5,0,.15,1)'
    css = f'''
.a{{animation-duration:{D:.3f}s;animation-iteration-count:infinite;animation-fill-mode:both}}
#bub{{transform-box:view-box;transform-origin:{tip[0]:.0f}px {tip[1]:.0f}px;animation-name:pop}}
@keyframes pop{{0%{{transform:scale(.85);opacity:0;animation-timing-function:{E_OUT}}} {pc(pa + 6)}{{opacity:1}} {pc(pb)}{{transform:scale(1);opacity:1}} {pc(sb - .5)}{{opacity:1}} {pc(sb)},100%{{transform:scale(1);opacity:0}}}}
#stat{{animation-name:stat}} @keyframes stat{{0%,{pc(sb - .5)}{{opacity:0}} {pc(sb)},100%{{opacity:1}}}}
.row{{animation-name:fall}} .row2{{animation-delay:{4/60:.3f}s}}
@keyframes fall{{0%,{pc(f0)}{{stroke-dashoffset:0;opacity:1;animation-timing-function:{E_IO}}} {pc(f1)},100%{{stroke-dashoffset:1;opacity:0}}}}
#halo{{animation-name:halo}} #prom{{animation-name:pull}} #grey{{animation-name:pullg}}
@keyframes pull{{0%,{pc(ty0)}{{{dash(X0, X0+.1)};stroke-width:{th:.1f}px;opacity:0;animation-timing-function:{E_OUT}}}
 {pc(w0)}{{opacity:0}} {pc(ty1)}{{{dash(X0, s1)}}} {pc(p0)}{{{dash(X0, s1)};stroke-width:{th:.1f}px;opacity:1;animation-timing-function:{E_PULL}}}
 {pc(p1)}{{{dash(fx0+4, fx1+14)};stroke-width:{h:.1f}px;animation-timing-function:{E_IO}}} {pc(sb)},100%{{{dash(fx0, fx1)};stroke-width:{h:.1f}px;opacity:1}}}}
@keyframes pullg{{0%,{pc(ty0)}{{{dash(X0, X0+.1)};stroke-width:{th:.1f}px;opacity:0;animation-timing-function:{E_OUT}}}
 {pc(ty0+2)}{{opacity:1}} {pc(ty1)}{{{dash(X0, s1)}}} {pc(p0)}{{{dash(X0, s1)};stroke-width:{th:.1f}px;animation-timing-function:{E_PULL}}}
 {pc(w1+2)}{{opacity:1}} {pc(w1+3)},100%{{opacity:0}}}}
@keyframes halo{{0%,{pc(p0)}{{{dash(X0, s1)};stroke-width:{th:.1f}px;opacity:0;animation-timing-function:{E_PULL}}} {pc(p0+2)}{{opacity:1}}
 {pc(p1)}{{{dash(fx0+4, fx1+14)};stroke-width:{h+2*g:.1f}px;animation-timing-function:{E_IO}}} {pc(sb)},100%{{{dash(fx0, fx1)};stroke-width:{h+2*g:.1f}px;opacity:1}}}}
@media (prefers-reduced-motion: reduce){{.a{{animation:none!important}} .row,#bub,#grey{{opacity:0}} #stat,#halo{{opacity:1}}}}
'''
    base = lambda a, b: f'stroke-dasharray="{b-a:.1f} {L+400:.1f}" stroke-dashoffset="{-(a-X0):.1f}"'
    rows_svg = ''.join(f'<path class="a row{" row2" if i else ""}" d="M{lx:.1f} {y:.1f}H{xe:.1f}" pathLength="1" stroke-dasharray="1 2" stroke="{PAPER}" stroke-opacity=".35" stroke-width="{th:.1f}" stroke-linecap="round" fill="none" opacity="0"/>' for i, (y, xe) in enumerate(rows))
    line = lambda i, paint, wd, op=1, extra='': f'<path id="{i}" class="a" d="M{X0:.1f} {py:.1f}H{X1:.1f}" fill="none" stroke="{paint}" stroke-width="{wd:.1f}" stroke-linecap="round" opacity="{op}" {extra}{base(fx0, fx1)}/>'
    defs = lg('bg', gA, gB, 0, 0, 0, 1) + grad('u', P, G_LIGHT) + f'<style>{css}</style>'
    body = (f'<rect width="1024" height="1024" fill="url(#bg)"/>'
            f'<g id="bub" class="a" opacity="0"><path d="{to_d(bubble_nodes(P, slit=False))}" fill="{INK}"/>{rows_svg}</g>'
            + f'<path id="stat" class="a" d="{to_d(bubble_nodes(P))}" fill="{INK}"/>' + line('halo', PAPER, h + 2 * g)
            + line('grey', PAPER, h, 0, 'stroke-opacity=".35" ') + line('prom', 'url(#u)', h))
    return wrap(body, defs)

def motion_all():
    import PIL.ImageChops as IC
    res = {}
    for kind, ground, nm in (('reveal', 'cream', 'reveal'), ('reveal', 'amber', 'reveal-amber'), ('splash', 'cream', 'splash'), ('splash', 'amber', 'splash-amber')):
        an = motion.build(M, kind, ground)
        motion.save_json(an, f'{MO}/{nm}.json')
        frames = motion.gif(an, f'{MO}/{nm}.gif', 480)
        last = motion.frame_png(an, an.out_point, 512); stat = png(icon(M, ground), 512).convert('RGB')
        diff = IC.difference(last, stat)
        hist = diff.convert('L').histogram()
        res[nm] = dict(an=an, enddiff_share=sum(hist[24:]) / (512 * 512),
                       mean=sum(i * c for i, c in enumerate(hist)) / (512 * 512), dur=an.out_point / 60)
    w(f'{MO}/reveal.svg', reveal_css(M, 'cream'))
    w(f'{MO}/reveal-amber.svg', reveal_css(M, 'amber'))
    return res

# ---------------------------------------------------------------- lockups (wordmark imported at build time)
def import_wordmark():
    for attempt in (0, 1):
        try:
            sys.path.insert(0, '/home/user/logo2/wordmark'); sys.path.insert(0, '/home/user/logo2/wordmark/src')
            import importlib
            # the wordmark has its own geom.py; load it in isolation so it does not shadow ours
            saved = sys.modules.pop('geom', None)
            try:
                wm = importlib.import_module('wordmark'); lk = importlib.import_module('lockup')
            finally:
                sys.modules['wm_geom'] = sys.modules.get('geom')
                if saved is not None: sys.modules['geom'] = saved
            return wm, lk
        except Exception as e:
            print('wordmark import failed:', repr(e))
            if attempt == 0: time.sleep(60)
    return None, None

def lockups():
    """Cream page (#f6f4ef): the amber tile (never a tile on a page of its own colour). Night page: the dark tile ends in
    #0e0d0b, the page colour, so it does not separate; the tileless bone mark is used, its stroke matched to the letters."""
    wm, lk = import_wordmark()
    if wm is None: return None
    out = {}
    xh = 120
    pages = dict(cream=(PAPER, INK, 'amber'), night=(T['night0'], BONE, 'dark'))
    mb = bounds(M)
    for page, (pbg, wcol, mode) in pages.items():
        for kind in ('horizontal', 'stacked'):
            pre = f'{kind[0]}{page[0]}'
            if page == 'cream':
                def ic(x, y, size, pre=pre):
                    d, b = icon_parts(M, 'amber', True, pre=pre); rx = 1024 * 0.2237
                    return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">'
                            f'<defs>{d}<clipPath id="{pre}clip"><rect width="1024" height="1024" rx="{rx:.1f}"/></clipPath></defs>'
                            f'<g clip-path="url(#{pre}clip)">{b}</g></svg>')
                kw = dict(tile_ratio=2.0, gap_ratio=0.8) if kind == 'horizontal' else dict(tile_ratio=3.4, gap_ratio=1.0)
            else:
                def ic(x, y, size, pre=pre):
                    d, b = icon_parts(M, 'dark', False, pre=pre)
                    return f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024" overflow="visible"><defs>{d}</defs>{b}</svg>'
                kw = dict(gap_ratio=0.8 if kind == 'horizontal' else 1.0, mark_stroke=M['h'], mark_bbox=mb)
            fn = lk.horizontal if kind == 'horizontal' else lk.stacked
            body, W_, H_ = fn('mono', xh, wcol, icon=ic, **kw)
            pad = xh * 1.0   # clear space: 1 x-height
            Wt, Ht = W_ + 2 * pad, H_ + 2 * pad
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wt:.2f} {Ht:.2f}" width="{Wt:.0f}" height="{Ht:.0f}">'
                   f'<title>soloyolo</title><rect width="{Wt:.2f}" height="{Ht:.2f}" fill="{pbg}"/><g transform="translate({pad:.2f} {pad:.2f})">{body}</g></svg>')
            nm = f'lockup-{kind}-{page}'
            w(f'{LK}/{nm}.svg', svg)
            im = Image.open(io.BytesIO(__import__('cairosvg').svg2png(bytestring=svg.encode(), output_width=int(Wt)))).convert('RGBA')
            im.save(f'{LK}/{nm}.png'); out[nm] = im
    out['stroke_ratio'] = wm.info('mono', x_height_px=xh)['stroke'] / (2.0 * xh)   # letter stroke / tile, horizontal
    return out

# ---------------------------------------------------------------- home-screen check
def check():
    """The reviewer's home-screen idea, rebuilt here: light (amber, cream, amber) and dark, at 1x and 3x."""
    res = {}
    for nm, modes, dark in (('light', ('amber', 'cream', 'amber'), False), ('dark', ('dark',) * 3, True)):
        for sc in (1, 3):
            subj = [('soloyolo' if m != 'cream' else 'cream', png(icon(M, m), 60 * sc)) for m in modes]
            im = homescreen.mock(subj, sc, dark); im.save(f'{CK}/homescreen-{nm}-{sc}x.png'); res[f'{nm}-{sc}'] = im
    # spotlight / settings-row sizes on the light grounds, hinted art, at 1x and 3x
    strip = Image.new('RGB', (420, 70), '#f6f4ef'); x = 10
    for mode in ('amber', 'cream', 'dark'):
        for sz in (40, 29):
            t = squircle(png(icon(S, mode), sz)); strip.paste(t, (x, 10 + (40 - sz)), t); x += sz + 14
        x += 20
    strip.save(f'{CK}/small-1x.png'); strip.resize((1260, 210), Image.NEAREST).save(f'{CK}/small-3x-nearest.png')
    return res

# ---------------------------------------------------------------- sheet
def sheet(st, mo, lk, hs):
    Wd, Hd = 1720, 1070
    im = Image.new('RGB', (Wd, Hd), T['paper50']); d = ImageDraw.Draw(im)
    d.text((48, 30), 'Pulled out  (round 3)', fill=T['paper900'], font=font(40, True))
    d.text((48, 84), 'A speech bubble, the o of solo, with one promise pulled out through its side in the promise gradient, in a paper moat. Amber is the default ground.',
           fill=T['paper700'], font=font(18))
    lab = lambda t, x, y: d.text((x, y), t, fill=T['paper700'], font=font(16))
    y = 130; x = 48; S_ = 190
    for key, nm in (('ios-light-amber', 'iOS light, amber (default)'), ('ios-dark', 'iOS dark'), ('ios-tinted', 'iOS tinted')):
        t = squircle(png(st[key], S_)); im.paste(t, (x, y), t); lab(nm, x, y + S_ + 8); x += S_ + 26
    comp = png(st['bg_amber'], 384); comp.alpha_composite(png(st['fg'], 384))
    av = android_preview(comp, 'circle').resize((S_, S_), Image.LANCZOS); im.paste(av, (x, y), av); lab('Android (circle mask)', x, y + S_ + 8); x += S_ + 26
    tb = Image.new('RGBA', (384, 384), '#e6e1d0'); mono = png(st['mono'], 384)
    tb.paste(Image.new('RGBA', (384, 384), '#4a4430'), (0, 0), mono.split()[-1])
    tv = android_preview(tb, 'circle').resize((S_, S_), Image.LANCZOS); im.paste(tv, (x, y), tv); lab('Android themed*', x, y + S_ + 8); x += S_ + 26
    lx = x + 6
    for mode, yy in (('ios-light-amber', y - 4), ('ios-light-cream', y + 64), ('ios-dark', y + 132)):
        xx = lx
        for sz, key in ((60, mode), (40, mode + '-small'), (29, mode + '-small')):
            t = squircle(png(st[key], sz)); im.paste(t, (xx, yy + (60 - sz)), t); xx += sz + 16
        t = squircle(png(st[mode + '-small'], 29).resize((58, 58), Image.NEAREST)); im.paste(t, (xx + 6, yy + 2), t)
    lab('60 / 40 / 29 / 29 at 2x: amber, cream, dark', lx, y + S_ + 14); lab('40 and 29 use the hinted cut', lx, y + S_ + 34)
    # motion strip
    y2 = y + S_ + 62; d.text((48, y2), 'Reveal, 1.6 s (frames from reveal-amber.json); splash 0.9 s', fill=T['paper900'], font=font(20, True))
    an = mo['reveal-amber']['an']; fr = [0, 10, 24, 40, 60, 96]
    names = ['0 ms', '170 ms: lands', '400 ms: a thread', '670 ms: one line warms', '1.0 s: pulled out', '1.6 s: the mark']
    xs = 48; FS = 200
    for f, nm in zip(fr, names):
        t = squircle(motion.frame_png(an, f, FS).convert('RGBA')); im.paste(t, (xs, y2 + 36), t); lab(nm, xs, y2 + 36 + FS + 6); xs += FS + 78
    # grounds, lockups, home screen
    y3 = y2 + 36 + FS + 50; d.text((48, y3), 'Both light grounds, lockups (mono wordmark), home screen at 1x', fill=T['paper900'], font=font(20, True))
    y3 += 36; x = 48
    for key, nm in (('ios-light-amber', 'amber'), ('ios-light-cream', 'cream')):
        t = squircle(png(st[key], 150)); im.paste(t, (x, y3), t); lab(nm, x, y3 + 156); x += 166
    if lk:
        h1 = lk['lockup-horizontal-cream']; k = 120 / h1.height; h1 = h1.resize((int(h1.width * k), 120), Image.LANCZOS); im.paste(h1, (x, y3), h1)
        h2 = lk['lockup-horizontal-night']; h2 = h2.resize((int(h2.width * k), 120), Image.LANCZOS); im.paste(h2, (x, y3 + 130), h2)
        x2 = x + h1.width + 16
        for nm in ('lockup-stacked-cream', 'lockup-stacked-night'):
            s_ = lk[nm]; kk = 250 / s_.height; s_ = s_.resize((int(s_.width * kk), 250), Image.LANCZOS); im.paste(s_, (x2, y3), s_); x2 += s_.width + 12
        x = x2 + 10
    else:
        lab('lockups skipped: wordmark import failed', x, y3 + 40); x += 400
    crop = hs['light-1'].crop((0, 24 + 100 * 0, 26 + 88 * 2 + 60 + 20, 24 + 100 * 3))   # 1x, unscaled
    crop2 = crop.resize((crop.width * 1, crop.height * 1))
    if x + crop2.width < Wd: im.paste(crop2, (x, y3)); lab('1x, real pixels', x, y3 + crop2.height + 4)
    d.text((48, Hd - 34), ('Android fg r %.0f / mono r %.0f of 312.9, splash r %.0f/384 at 1152, reveal end frame vs icon: %.3f%% px differ.   *themed preview uses a guessed Material You palette.' %
           (st['r_fg'], st['r_mono'], st['r_splash'] * 1152 / 1024, mo['reveal-amber']['enddiff_share'] * 100)), fill=T['paper500'], font=font(15))
    im = im.crop((0, 0, Wd, Hd)); im.save(os.path.join(ROOT, 'sheet.png'))

# ---------------------------------------------------------------- hero
def hero(st, lk):
    im = Image.new('RGB', (1600, 900), PAPER); S_ = 360; gap = 120
    x0 = (1600 - 2 * S_ - gap) // 2; y0 = 120
    for i, key in enumerate(('ios-light-amber', 'ios-dark')):
        t = squircle(png(st[key], S_)); im.paste(t, (x0 + i * (S_ + gap), y0), t)
    if lk:
        h1 = lk['lockup-horizontal-cream']; k = 190 / h1.height; h1 = h1.resize((int(h1.width * k), 190), Image.LANCZOS)
        im.paste(h1, ((1600 - h1.width) // 2, y0 + S_ + 80), h1)
    im.save(os.path.join(ROOT, 'hero.png'))

def lum(hx):
    c = [int(hx.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
def cr(a, b): la, lb = sorted((lum(a), lum(b))); return round((lb + 0.05) / (la + 0.05), 2)

if __name__ == '__main__':
    st = static(); mo = motion_all(); lk = lockups(); hs = check(); sheet(st, mo, lk, hs); hero(st, lk)
    mm = measures(M)
    rep = dict(longest=round(mm['longest'], 1), cover_pct=round(mm['cover'] * 100, 2), bbox_centre=[round(v, 1) for v in mm['bc']],
               centroid=[round(v, 1) for v in mm['cen']], optical=[round(v, 1) for v in optical(mm)],
               bar=M['h'], bar_px_29=round(S['h'] * 29 / 1024, 2), moat_small=S['g'],
               android_fg_r=round(st['r_fg'], 1), android_k=round(KA, 3), safe_fg=st['safe_fg'], safe_mono=st['safe_mono'],
               splash_r_1024=round(st['r_splash'], 1), splash_r_1152=round(st['r_splash'] * 1152 / 1024, 1), safe_splash=st['safe_splash'],
               splash_dark_r_1152=round(st['r_splash_dark'] * 1152 / 1024, 1), android_mono_r=round(st['r_mono'], 1),
               optical_set_rule=[round((mm['bc'][i] + mm['cen'][i]) / 2, 1) for i in (0, 1)], tail_out=round(M['tl'], 1),
               moat=M['g'], R=round(M['R'], 1),
               contrast=dict(ink_amber=[cr(INK, c) for c in AMBER], ink_cream=[cr(INK, c) for c in CREAM],
                             tangerine_paper=cr(T['tangerine'], PAPER), orchid_paper=cr(T['orchid'], PAPER),
                             tangerine_amber_no_moat=cr(T['tangerine'], AMBER[1]), paper_amber=[cr(PAPER, c) for c in AMBER],
                             bone_night=cr(BONE, NIGHT[0]), sun_night=cr(T['sun'], NIGHT[0]), lilac_night=cr(T['lilac'], NIGHT[0])),
               motion={k: dict(dur=v['dur'], enddiff_share=round(v['enddiff_share'], 6), mean=round(v['mean'], 4)) for k, v in mo.items()},
               lockup_stroke_ratio=(round(lk['stroke_ratio'], 4) if lk else None))
    json.dump(rep, open(os.path.join(HERE, 'last_build.json'), 'w'), indent=1); print(json.dumps(rep, indent=1))
