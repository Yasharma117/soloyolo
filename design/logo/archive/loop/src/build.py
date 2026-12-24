"""Regenerates everything for the 'One loop' concept, round 3: python3 src/build.py (from anywhere).
Deterministic and self-contained apart from the wordmark, which is imported at build time.
Round-1 and round-2 outputs live in r1/ and r2/ and are not touched."""
import sys, os, io, math, json, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw
from kit import T, W, C, png, squircle, android_preview, safe_zone_check, font, ANDROID_SAFE_R
from mark import geometry, art, PAL, SPEC, SIZE_CUT, GROUNDS, DEFAULT_LIGHT, tile_icon, INK, BONE
import motion
from homescreen import homescreen

S = lambda *p: os.path.join(ROOT, 'svg', *p)
P = lambda *p: os.path.join(ROOT, 'png', *p)
M = lambda *p: os.path.join(ROOT, 'motion', *p)
LK = lambda *p: os.path.join(ROOT, 'lockups', *p)
CK = lambda *p: os.path.join(ROOT, 'check', *p)
for d in ('svg', 'svg/icon-composer', 'png', 'png/icon-composer', 'motion', 'lockups', 'check'):
    os.makedirs(os.path.join(ROOT, d), exist_ok=True)
def put(path, s): open(path, 'w').write(s); return s

G = {k: geometry(k) for k in SPEC}
ANDROID_FIT = 288                       # furthest ink from the centre on the 1024 grid (set: 280-295 of 312.9)
GA = geometry('master', fit_r=ANDROID_FIT)
SPLASH_FIT = 300                        # on the 1024 grid; the splash is served at 1152, so 337.5 of 384 there
GSPL = geometry('master', fit_r=SPLASH_FIT)
MODES = ('light-amber', 'light-cream', 'dark', 'tinted')
LADDER = (29, 40, 58, 60, 80, 87, 120)

# ---------- iOS ----------
for mode in MODES:
    for kind, suf in (('master', ''), ('small', '-small'), ('micro', '-micro')):
        s = put(S(f'ios-{mode}{suf}.svg'), art(mode, g=G[kind]))
        if kind == 'master': png(s, 1024).save(P(f'ios-{mode}-1024.png'))
    for px in LADDER:            # each slot gets its own cut: master >= 58, open loop at 40, heavier open loop at 29
        png(art(mode, g=G[SIZE_CUT(px)]), px).save(P(f'ios-{mode}-{px}.png'))
s = put(S('ios-dark-transparent.svg'), art('dark', g=G['master'], ground=False)); png(s, 1024).save(P('ios-dark-transparent-1024.png'))
lay = {'0-background-amber': art('light-amber', g=G['master'], parts=()),
       '0-background-cream': art('light-cream', g=G['master'], parts=()),
       '1-thread': art('light-amber', g=G['master'], ground=False, parts=('thread',)),
       '2-sun': art('light-amber', g=G['master'], ground=False, parts=('sun',))}
for k, s in lay.items(): put(S('icon-composer', f'{k}.svg'), s); png(s, 1024).save(P('icon-composer', f'{k}.png'))

# ---------- Android adaptive ----------
bg = put(S('android-bg.svg'), art('light-amber', g=GA, parts=()))
bgc = put(S('android-bg-cream.svg'), art('light-cream', g=GA, parts=()))
fg = put(S('android-fg.svg'), art('light-amber', g=GA, ground=False))
mono = put(S('android-mono.svg'), art('light-amber', g=GA, ground=False, mono='#ffffff'))
for px in (432, 1024):
    for nm, sv in (('bg', bg), ('bg-cream', bgc), ('fg', fg), ('mono', mono)): png(sv, px).save(P(f'android-{nm}-{px}.png'))
SAFE = {'fg': safe_zone_check(fg), 'mono': safe_zone_check(mono)}
comp = png(bg, 1024); comp.alpha_composite(png(fg, 1024))
android_preview(comp, 'circle').save(P('android-preview-circle.png'))
android_preview(comp, 'squircle').save(P('android-preview-rounded.png'))
th = Image.new('RGBA', (1024, 1024), T['marigold50']); th.alpha_composite(png(art('light-amber', g=GA, ground=False, mono=T['marigold900']), 1024))
android_preview(th, 'circle').save(P('android-preview-themed.png'))

# ---------- Splash / launch ----------
spl = art('light-amber', g=GSPL, ground=False).replace('width="1024" height="1024"', 'width="1152" height="1152"')
put(S('splash-android12.svg'), spl); png(spl, 1152).save(P('splash-android12-1152.png'))
g = G['master']; V = g['Q'][g['S'] >= g['s_start']]
ink = np.vstack([V-g['sw']/2, V+g['sw']/2, [g['c']-g['r'], g['c']+g['r']]]); mn, mx = ink.min(0), ink.max(0); pad = 24
vb = f'{mn[0]-pad:.0f} {mn[1]-pad:.0f} {mx[0]-mn[0]+2*pad:.0f} {mx[1]-mn[1]+2*pad:.0f}'
for nm, mode in (('launch-mark', 'light-amber'), ('launch-mark-dark', 'dark')):
    put(S(f'{nm}.svg'), art(mode, g=g, ground=False).replace('viewBox="0 0 1024 1024" width="1024" height="1024"', f'viewBox="{vb}"'))

# ---------- Measurements ----------
def measure(mode, kind):
    a = np.asarray(png(art(mode, g=G[kind], ground=False), 1024))[:, :, 3].astype(float)/255
    ys, xs = np.nonzero(a > 0.5); cover = float(a.mean())
    cen = ((a.sum(0)*np.arange(1024)).sum()/a.sum(), (a.sum(1)*np.arange(1024)).sum()/a.sum())
    bbc = ((xs.min()+xs.max())/2, (ys.min()+ys.max())/2)
    opt = ((bbc[0]+cen[0])/2, (bbc[1]+cen[1])/2)
    return dict(cover=round(cover, 4), box=[int(xs.max()-xs.min()+1), int(ys.max()-ys.min()+1)],
                bbox_centre=[round(v, 1) for v in bbc], ink_centroid=[round(v, 1) for v in cen],
                optical_centre=[round(v, 1) for v in opt],
                optical_offset_px=round(math.hypot(opt[0]-512, opt[1]-512), 1))
MEAS = {k: measure('light-amber', k) for k in SPEC}
GEOM = {k: {x: (round(v, 2) if isinstance(v, float) else v) for x, v in G[k]['info'].items()} for k in SPEC}
STROKE_PX = {px: round(G[SIZE_CUT(px)]['sw']*px/1024, 2) for px in LADDER}

# ---------- Motion ----------
END = {}
def motion_set(kind, mode, name):
    an = motion.lottie(G['master'], kind, mode); motion.save_lottie(an, M(f'{name}.json'))
    motion.gif_from_lottie(an, M(f'{name}.gif'))
    last = np.asarray(motion.frame_png(an, an.out_point-1, 256).convert('RGB')).astype(int)
    stat = np.asarray(png(art(mode, g=G['master']), 256).convert('RGB')).astype(int)
    END[name] = round(float(np.abs(last-stat).mean()), 3); return an
an_r = motion_set('reveal', 'light-cream', 'reveal')
an_rd = motion_set('reveal', 'dark', 'reveal-dark')
an_ra = motion_set('reveal', 'light-amber', 'reveal-amber')
an_s = motion_set('splash', 'light-amber', 'splash')
put(M('reveal.svg'), motion.css_svg(G['master'], 'reveal', 'light-amber'))
_, KF = motion.fronts(G['master'], 'reveal')

# ---------- Lockups (wordmark imported at build time) ----------
LOCK = {'status': 'skipped'}
def load_wordmark():
    sys.path.insert(0, '/home/user/logo2/wordmark'); sys.path.insert(0, '/home/user/logo2/wordmark/src')
    for m in ('wordmark', 'lockup', 'mono', 'geom'):
        if m in sys.modules and m != 'geom': importlib.reload(sys.modules[m])
    import lockup, wordmark
    return lockup, wordmark
try:
    try:
        lockup, wordmark = load_wordmark()
    except Exception as e:
        print('wordmark import failed, retrying in 60 s:', e); time.sleep(60); lockup, wordmark = load_wordmark()
    LOCK = {'status': 'ok', 'files': []}
    XH = 120; CLEAR = 1.0
    gm = G['master']; V_ = gm['Q'][gm['S'] >= gm['s_start']]
    ink_ = np.vstack([V_-gm['sw']/2, V_+gm['sw']/2, gm['c']-gm['r'], gm['c']+gm['r']])
    MBOX = tuple(float(v) for v in (*ink_.min(0), *ink_.max(0)))
    def bare_icon(mode, pre):
        d, b = __import__('mark').inner(mode, gm, False, pre=pre)
        return lambda x, y, size: (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" '
                                   f'viewBox="0 0 1024 1024"><defs>{d}</defs>{b}</svg>')
    # cream page: the amber tile (never a cream tile on a cream page); night page: the dark tile does not
    # separate from #0e0d0b, so the tileless bone mark, its stroke matched to the letter stroke.
    for ground, gcol, word, mode, tiled in (('cream', T['paper50'], INK, 'light-amber', True),
                                            ('night', T['night0'], BONE, 'dark', False)):
        for kind, fn, tr in (('horizontal', lockup.horizontal, 2.0), ('stacked', lockup.stacked, 3.4)):
            pre = f'lk{ground}{kind[0]}-'
            gap = 0.8 if kind == 'horizontal' else 1.0
            if tiled:
                body, w, h = fn('mono', XH, word, icon=tile_icon(mode, gm, pre), tile_ratio=tr, gap_ratio=gap)
            else:
                # stacked: the mark grows by the same 3.4/2.0 the tiled lockups use, so it is not a crumb over the word
                k_ = 1.0 if kind == 'horizontal' else 3.4/2.0
                body, w, h = fn('mono', XH, word, icon=bare_icon(mode, pre), gap_ratio=gap,
                                mark_stroke=gm['sw']/k_, mark_bbox=MBOX)
            p = CLEAR*XH; Wd, Ht = w+2*p, h+2*p
            sv = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd:.2f} {Ht:.2f}" width="{Wd:.0f}" height="{Ht:.0f}">'
                  f'<title>soloyolo</title><rect width="{Wd:.2f}" height="{Ht:.2f}" fill="{gcol}"/>'
                  f'<g transform="translate({p:.2f} {p:.2f})">{body}</g></svg>')
            nm = f'lockup-{kind}-{ground}'; put(LK(f'{nm}.svg'), sv)
            import cairosvg
            Image.open(io.BytesIO(cairosvg.svg2png(bytestring=sv.encode(), output_width=int(Wd*2), output_height=int(Ht*2)))).save(LK(f'{nm}.png'))
            LOCK['files'].append(nm)
    LOCK['rule'] = ('cream page: amber tile, horizontal tile 2.0 x-height gap 0.8, stacked tile 3.4 gap 1.0; '
                    'night page: tileless bone mark, stroke = letter stroke, gaps from the ink; clear space 1 x-height')
    LOCK['icon_stroke_vs_letter_on_tile'] = round(G['master']['sw']/1024*2.0, 3)
    LOCK['letter_stroke_xh'] = round(wordmark.info('mono', x_height_px=1)['stroke'], 3)
except Exception as e:
    LOCK = {'status': f'skipped: {e!r}'}
    print('lockups skipped:', e)

# ---------- Home-screen check ----------
for scale in (1, 3):
    for mode in ('light-amber', 'light-cream', 'dark'):
        hs = homescreen([(art(mode, g=G['master']), 'soloyolo')], scale, dark=(mode == 'dark'))
        hs.save(CK(f'homescreen-{mode}-{scale}x.png'))
    L2 = [['messages', 'OURS0', 'mail', 'OURS2'], ['photos', 'calendar', 'OURS1', 'notion'],
          ['gmail', 'whatsapp', 'maps', 'instagram'], ['amazon', 'settings', 'spotify', 'uber']]
    hs = homescreen([(art('light-amber', g=G['master']), 'amber'), (art('light-cream', g=G['master']), 'cream'),
                     (art('dark', g=G['master']), 'dark')], scale, layout=L2)
    hs.save(CK(f'homescreen-grounds-{scale}x.png'))

# ---------- Sun contrast (WCAG luminance ratio against the ground under the sun) ----------
def _lum(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    c = [x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
    return 0.2126*c[0]+0.7152*c[1]+0.0722*c[2]
def _mix(a, b, t):
    a = [int(a[i:i+2], 16) for i in (1, 3, 5)]; b = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#'+''.join(f'{round(x*(1-t)+y*t):02x}' for x, y in zip(a, b))
def _cr(a, b):
    a, b = _lum(a), _lum(b); return round((max(a, b)+0.05)/(min(a, b)+0.05), 2)
_ty = G['master']['c'][1]/1024
SUNC = {'amber': _cr(T['tangerine'], _mix(*GROUNDS['amber'], _ty)), 'cream': _cr(T['tangerine'], _mix(*GROUNDS['cream'], _ty)),
        'night': _cr(T['sun'], _mix(*GROUNDS['night'], _ty)),
        'moat_to_tip_px': round(G['master']['p']['sun_gap'], 1), 'moat_in_strokes': round(G['master']['p']['sun_gap']/G['master']['sw'], 2)}

# ---------- Hero ----------
hero = Image.new('RGB', (1600, 900), T['paper50'])
for i, mode in enumerate((DEFAULT_LIGHT, 'dark')):
    im = squircle(png(art(mode, g=G['master']), 360)); hero.paste(im, (400+i*440, 130), im)
if LOCK['status'] == 'ok':
    import cairosvg
    sv = open(LK('lockup-horizontal-cream.svg')).read()
    vw, vh = [float(v) for v in sv.split('viewBox="')[1].split('"')[0].split()[2:]]
    lw = 760; lh = round(lw*vh/vw)
    lk = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=sv.encode(), output_width=lw, output_height=lh))).convert('RGB')
    hero.paste(lk, ((1600-lw)//2, 490+(410-lh)//2))
hero.save(os.path.join(ROOT, 'hero.png'))

# ---------- Sheet ----------
BG = T['paper50']; MUTED = T['paper700']
sh = Image.new('RGB', (1720, 1010), BG); d = ImageDraw.Draw(sh)
d.text((60, 30), 'One loop', fill=INK, font=font(42, True))
d.text((60, 84), 'One thread goes once round an o, crosses over its own way in and throws the sun: the o of solo and yolo, the string on your finger.',
       fill=MUTED, font=font(17))
y0 = 126; sz = 200; x = 60
def tile(im, x, y, label, s=sz):
    sh.paste(im, (x, y), im); d.text((x, y+s+8), label, fill=MUTED, font=font(14))
for mode, lab in (('light-amber', 'iOS light, amber (default)'), ('dark', 'iOS dark'), ('tinted', 'iOS tinted')):
    tile(squircle(png(art(mode, g=G['master']), sz)), x, y0, lab); x += sz+28
c = Image.open(P('android-preview-circle.png')).resize((sz, sz), Image.LANCZOS); tile(c, x, y0, 'Android, circle mask'); x += sz+28
t = Image.open(P('android-preview-themed.png')).resize((sz, sz), Image.LANCZOS); tile(t, x, y0, 'Android themed (mono)'); x += sz+50
lx = x; d.text((lx, y0-6), 'Size ladder (1x)', fill=INK, font=font(17, True))
for row, mode in enumerate(('light-amber', 'light-cream', 'dark')):
    xx = lx; yy = y0+22+row*62
    for px in (60, 40, 29):
        im = squircle(png(art(mode, g=G[SIZE_CUT(px)]), px)); sh.paste(im, (xx, yy+(60-px)), im); xx += px+22
d.text((lx, y0+210), 'knot at every size; 40 and 29 cut at stroke 92', fill=MUTED, font=font(13))
d.text((lx, y0+226), 'stroke px ' + ', '.join(f'{p}: {STROKE_PX[p]}' for p in (60, 40, 29)), fill=MUTED, font=font(13))
ym = 372; d.text((60, ym), f'Reveal {an_ra.out_point/60:.2f} s (frames from reveal-amber.json): one pen, in path order: stub, round the o, over the knot, up the bow; then the sun',
                 fill=INK, font=font(16, True))
fw = 178
for i, f in enumerate([9, 18, 32, 46, 60, 70, 80, 106]):
    im = squircle(motion.frame_png(an_ra, f, fw)); sh.paste(im, (60+i*(fw+22), ym+30), im)
    d.text((60+i*(fw+22), ym+30+fw+4), f'{f/60:.2f} s', fill=MUTED, font=font(13))
ys = 612; d.text((60, ys+20), f'Splash {an_s.out_point/60:.2f} s', fill=INK, font=font(16, True)); d.text((60, ys+42), 'from splash.json', fill=MUTED, font=font(13))
for i, f in enumerate([4, 8, 15, 22, 30, 38, 50]):
    im = squircle(motion.frame_png(an_s, f, 64)); sh.paste(im, (220+i*98, ys+6), im)
    d.text((220+i*98+68, ys+28), f'{f/60:.2f}', fill=MUTED, font=font(12))
gm = GEOM['master']
d.text((930, ys+8), 'End frame = static icon (mean abs diff /255): ' + ', '.join(f'{k} {v}' for k, v in END.items()), fill=MUTED, font=font(13))
d.text((930, ys+28), f"Knot gap {gm['gap_in_px']:.1f} / {gm['gap_out_px']:.1f} px, stroke {G['master']['sw']}, exit bow 18 deg, sun lifted 30 px; sun on amber {SUNC['amber']}:1, cream {SUNC['cream']}:1.", fill=MUTED, font=font(13))
d.text((930, ys+48), f"Ink {MEAS['master']['box'][0]} x {MEAS['master']['box'][1]}, cover {MEAS['master']['cover']*100:.1f}%, optical centre off by {MEAS['master']['optical_offset_px']} px; Android safe zone {SAFE['fg']:.1f}.", fill=MUTED, font=font(13))
yr = 702; d.text((60, yr), 'Grounds', fill=INK, font=font(16, True))
for i, mode in enumerate(('light-amber', 'light-cream')):
    im = squircle(png(art(mode, g=G['master']), 140)); sh.paste(im, (60+i*158, yr+30), im)
    d.text((60+i*158, yr+176), mode.replace('light-', '') + (' (default)' if mode == DEFAULT_LIGHT else ''), fill=MUTED, font=font(13))
d.text((400, yr), 'Lockups, mono wordmark imported at build', fill=INK, font=font(16, True))
if LOCK['status'] == 'ok':
    def fit(path, maxw, maxh):
        im = Image.open(path).convert('RGB'); k = min(maxw/im.width, maxh/im.height)
        return im.resize((int(im.width*k), int(im.height*k)), Image.LANCZOS)
    a = fit(LK('lockup-horizontal-cream.png'), 330, 120); sh.paste(a, (400, yr+30))
    b_ = fit(LK('lockup-horizontal-night.png'), 330, 120); sh.paste(b_, (400, yr+30+a.height+10))
    c = fit(LK('lockup-stacked-cream.png'), 180, 260); sh.paste(c, (750, yr+30))
    e = fit(LK('lockup-stacked-night.png'), 180, 260); sh.paste(e, (750+c.width+10, yr+30))
else:
    d.text((400, yr+40), 'lockups skipped: '+LOCK['status'][:80], fill=MUTED, font=font(13))
d.text((1150, yr), 'Home screen at true 1x (60 px), crop', fill=INK, font=font(16, True))
hs = Image.open(CK('homescreen-grounds-1x.png')); hc = hs.crop((0, 0, hs.width, 236)); sh.paste(hc, (1150, yr+30))
sh.save(os.path.join(ROOT, 'sheet.png'))

json.dump({'sun_contrast': SUNC, 'splash_fit_1024': SPLASH_FIT, 'splash_r_at_1152': round(SPLASH_FIT*1152/1024, 1),
           'safe_zone_out_share': SAFE, 'android_fit_radius': ANDROID_FIT, 'lottie_end_vs_static_mean_abs_diff': END,
           'geometry': GEOM, 'measure_light_amber': MEAS, 'stroke_px_at_1x': STROKE_PX,
           'reveal_fronts': {k: round(float(v), 1) for k, v in KF.items()}, 'lockups': LOCK, 'default_light': DEFAULT_LIGHT},
          open(os.path.join(ROOT, 'png', 'checks.json'), 'w'), indent=1, default=str)
print('safe', SAFE, 'end', END, 'meas', MEAS['master'], 'lock', LOCK['status'])
