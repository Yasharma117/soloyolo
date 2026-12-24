"""The one (round 3): regenerates every deliverable in /home/user/logo2/concepts/one.
    python3 src/build.py
Deterministic and self-contained: geometry and SVG writers in r3.py, home-screen mock in check.py, the wordmark and
lockup rules imported from /home/user/logo2/wordmark at build time. Round-1/2 outputs live in r1/ and r2/ (not rebuilt);
explorations/ is written by the explore*.py scripts, not by this build."""
import sys, os, io, math, json, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, HERE)
from kit import *
import r3
from r3 import STY, icon, master, small, parts, nested, bbox, area_centroid, ink_area, optical_centre
from check import homescreen
from PIL import Image, ImageDraw, ImageChops
import cairosvg

SVG = f'{ROOT}/svg'; PNG = f'{ROOT}/png'; MOT = f'{ROOT}/motion'; LCK = f'{ROOT}/lockups'; CHK = f'{ROOT}/check'
for d in (SVG, PNG, MOT, LCK, CHK, f'{SVG}/composer', f'{SVG}/small', f'{PNG}/small', f'{PNG}/composer'):
    os.makedirs(d, exist_ok=True)

# Default ground. The set wants amber unless the mark fails on it: with the solid #ff7b02 sun it measures 1.5-1.7:1
# against amber (needs 1.8) and a ground-coloured moat cannot add contrast against the ground itself. So: cream.
DEFAULT = 'cream'
LIGHTS = ('cream', 'amber')
def save(path, s): open(path, 'w').write(s); return s
def savepng(s, path, size): im = png(s, size); im.save(path); return im

M = master()               # 1024 master: longest side 600, optical centre on (512, 512)
HINT_ALPHA = 1.25          # small cuts: 3-4 px dots read lighter than they are

def hinted_icon(px, mode, bg=True):
    return icon(small(px), mode, bg=bg, p=f'h{px}{mode}_', sec_a_scale=HINT_ALPHA if mode != 'tinted' else 1.0)
def ios_name(mode): return {'cream': 'ios-light-cream', 'amber': 'ios-light-amber'}.get(mode, f'ios-{mode}')

# ------------------------------------------------------------------ metrics
def lum(c):
    f = lambda v: v/12.92 if v <= 0.03928 else ((v+0.055)/1.055)**2.4
    return 0.2126*f(c[0]/255)+0.7152*f(c[1]/255)+0.0722*f(c[2]/255)
def contrast(a, b): a, b = lum(a), lum(b); return (max(a, b)+.05)/(min(a, b)+.05)
def metrics(mode, px=40):
    """Contrast of each element against the ground right beside it, measured on the 40 px render (hinted cut).
    sun: worst of its top and bottom edge; promise: its two ends; dots: the darkest pixel of the top-left dot."""
    k = px/1024; m = small(px) if px in r3.HINTS else M
    im = png(icon(m, mode, p='mx_', sec_a_scale=HINT_ALPHA if px in r3.HINTS else 1.0), px).convert('RGB'); P = im.load()
    g = lambda x, y: P[min(px-1, max(0, int(x))), min(px-1, max(0, int(y)))]
    dots, orb, line = parts(m); _, ox, oy, R = orb; _, lx1, ly, lx2, lw = line
    sun = min(contrast(g(ox*k, (oy-R*.6)*k), g(ox*k, (oy-R)*k-1.5)), contrast(g(ox*k, (oy+R*.6)*k), g((ox+R)*k+1.5, oy*k)))
    ends = min(contrast(g(x*k, ly*k), g(x*k, (ly+lw/2)*k+1.5)) for x in (lx1, lx2))
    _, dx, dy, dr = dots[0]
    dl = min((g(dx*k+i, dy*k+j) for i in (-.5, 0, .5) for j in (-.5, 0, .5)), key=lum)
    dot = contrast(dl, g((dx-dr)*k-1.5, dy*k))
    return dict(sun=round(sun, 2), promise_ends=round(ends, 2), dots=round(dot, 2))

def rmax(m, c=C):
    out = 0
    for e in m:
        if e[0] in ('dot', 'orb'): out = max(out, math.hypot(e[1]-c, e[2]-c)+e[3])
        else:
            for x in (e[1], e[3]): out = max(out, math.hypot(x-c, e[2]-c)+e[4]/2)
    return out

def fit_extent(target_r):
    """The longest side that puts the farthest ink at target_r from the centre (mark centred optically on 512)."""
    ext = 600.0
    for _ in range(8): ext *= target_r/rmax(master(extent=ext))
    return round(ext, 1)

# ------------------------------------------------------------------ iOS
def build_ios():
    for mode in LIGHTS + ('dark', 'tinted'):
        s = save(f'{SVG}/{ios_name(mode)}.svg', icon(M, mode, p=f'i{mode}_'))
        savepng(s, f'{PNG}/{ios_name(mode)}-1024.png', 1024)
    s = save(f'{SVG}/ios-dark-transparent.svg', icon(M, 'dark', bg=False, p='idt_'))
    savepng(s, f'{PNG}/ios-dark-transparent-1024.png', 1024)
    # Icon Composer: a background per ground + two foreground layers on the same 1024 square:
    # 1-messages (the six dots) and 2-the-one (sun + promise; identical on both light grounds now the sun is solid).
    for mode in LIGHTS:
        a, b = STY[mode]['bg']
        s = save(f'{SVG}/composer/0-background-{mode}.svg', wrap(f'<rect width="1024" height="1024" fill="url(#bg)"/>', lg('bg', a, b, 0, 0, 0, 1)))
        savepng(s, f'{PNG}/composer/0-background-{mode}.png', 1024)
    s = save(f'{SVG}/composer/1-messages.svg', icon(M, DEFAULT, bg=False, p='c0_', only=('dot',)))
    savepng(s, f'{PNG}/composer/1-messages.png', 1024)
    s = save(f'{SVG}/composer/2-the-one.svg', icon(M, DEFAULT, bg=False, p='c1_', only=('orb', 'line')))
    savepng(s, f'{PNG}/composer/2-the-one.png', 1024)
    for px in (29, 40, 48):           # hinted cuts
        for mode in LIGHTS + ('dark', 'tinted'):
            s = save(f'{SVG}/small/{ios_name(mode)}-{px}.svg', hinted_icon(px, mode))
            savepng(s, f'{PNG}/small/{ios_name(mode)}-{px}.png', px)
    for px in (58, 60, 80, 87, 120, 180):
        for mode in LIGHTS + ('dark',):
            savepng(icon(M, mode, p=f'l{px}{mode}_'), f'{PNG}/small/{ios_name(mode)}-{px}.png', px)

# ------------------------------------------------------------------ Android
A_R = 288      # farthest ink, of the 312.9 safe radius (set: 280-295)
def build_android():
    ext = fit_extent(A_R); MA = master(extent=ext)
    res = dict(extent=ext)
    for mode in LIGHTS:
        sfx = '' if mode == DEFAULT else f'-{mode}'
        fg = icon(MA, mode, bg=False, p=f'afg{mode}_'); a, b = STY[mode]['bg']
        bg = wrap(f'<rect width="1024" height="1024" fill="url(#bg)"/>', lg('bg', a, b, 0, 0, 0, 1))
        for name, s in ((f'fg{sfx}', fg), (f'bg{sfx}', bg)):
            save(f'{SVG}/android-{name}.svg', s)
            for px in (432, 1024): savepng(s, f'{PNG}/android-{name}-{px}.png', px)
        res[f'fg_{mode}'] = safe_zone_check(fg)
    # monochrome (themed icons): one colour; the sun at 100%, messages and the promise at 60% (review: bar at 60%)
    for name, mode in (('mono', 'mono'), ('mono-solid', 'mono-solid')):
        s = save(f'{SVG}/android-{name}.svg', icon(MA, mode, bg=False, p=f'a{name}_'))
        for px in (432, 1024): savepng(s, f'{PNG}/android-{name}-{px}.png', px)
    res['mono'] = safe_zone_check(icon(MA, 'mono-solid', bg=False, p='amz_'))
    save(f'{SVG}/android-fg-dark.svg', icon(MA, 'dark', bg=False, p='afd_'))
    res['rmax'] = round(rmax(MA), 1)
    return MA, res

# ------------------------------------------------------------------ Splash / launch
S_R = 335      # on the 1152 canvas: <= 345 of the 384 circle
def build_splash():
    ext = fit_extent(S_R); MS = master(extent=ext)   # 1024 art placed in a 1152 viewBox shifted by 64: same px
    for mode in (DEFAULT, 'dark'):
        s = icon(MS, mode, bg=False, p=f'sp{mode}_').replace('viewBox="0 0 1024 1024" width="1024" height="1024"',
             'viewBox="-64 -64 1152 1152" width="1152" height="1152"')
        name = 'splash-android12' + ('' if mode != 'dark' else '-dark')
        save(f'{SVG}/{name}.svg', s)
        Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=1152, output_height=1152))).save(f'{PNG}/{name}-1152.png')
    x0, y0, x1, y1 = bbox(M)
    for mode, sfx in ((DEFAULT, ''), ('dark', '-dark')):
        s = icon(M, mode, bg=False, p=f'lm{mode}_', view=f'{x0:.1f} {y0:.1f} {x1-x0:.1f} {y1-y0:.1f}')
        s = s.replace('width="1024" height="1024"', f'width="{x1-x0:.0f}" height="{y1-y0:.0f}"')
        save(f'{SVG}/ios-launch-mark{sfx}.svg', s)
    return dict(splash_extent=ext, splash_rmax_px=round(rmax(MS), 1))

# ------------------------------------------------------------------ Motion
FPS = 60
def hex2rgb(h): h = h.lstrip('#'); return [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]

def timeline(kind):
    """Messages arrive (a 3 x 3 of dots), a 150 ms beat, then the one is chosen: the middle-right dot swells into
    the sun (400 ms, one small overshoot) and visibly takes in the dots above and below it, while the promise draws
    under the whole row from the first message to the sun. Frames at 60 fps."""
    if kind == 'reveal':   # 1.6 s: arrive 0-0.6 s, beat 0.6-0.75, swell 0.75-1.15, promise 0.95-1.35, hold to 1.6
        return dict(n=96, stagger=2.5, diag=False, arrive=16, slide=40, c0=45, absorb=14, peak=63, settle=69,
                    l0=57, l1=81, dim0=45, dim1=75, over=104)
    # splash 0.9 s: arrive 0-0.3 s on a diagonal, 100 ms beat, 300 ms swell, promise to 0.8 s, hold
    return dict(n=54, stagger=2, diag=True, arrive=10, slide=28, c0=24, absorb=10, peak=37, settle=42,
                l0=30, l1=48, dim0=24, dim1=44, over=104)

def cells():
    """The 3 x 3 the reveal starts from, in reading order: (kind, x, y, r, row, col). The third column sits on the
    dot pitch; its middle dot is the seed of the sun, its top and bottom dots are taken in."""
    dots, orb, line = parts(M); r = dots[0][3]
    xs = [dots[0][1], dots[1][1]]; xs.append(2*xs[1]-xs[0]); ys = [dots[0][2], dots[2][2], dots[4][2]]
    return [('dot' if j < 2 else ('top', 'seed', 'base')[i], xs[j], ys[i], r, i, j) for i in range(3) for j in range(3)]

def t_in(tl, idx, i, j): return round(tl['stagger']*((i+j) if tl['diag'] else idx))

def build_lottie(kind, mode=DEFAULT, bg=True, name=None):
    from lottie import objects
    from lottie.objects import easing
    from lottie.nvector import NVector
    from lottie.exporters.core import export_lottie
    tl = timeline(kind); st = STY[mode]; n = tl['n']
    an = objects.Animation(n, FPS); an.width = an.height = 1024; an.name = f'soloyolo-the-one-{kind}-{mode}'
    an.in_point = 0; an.out_point = n
    layer = objects.ShapeLayer(); layer.name = 'mark'; layer.in_point = 0; layer.out_point = n; an.add_layer(layer)
    eo = easing.EaseOut(0.7); eio = easing.Sigmoid(); lin = easing.Linear(); ei = easing.EaseIn(0.6)
    dots, orb, line = parts(M); _, ox, oy, R = orb; _, lx1, ly, lx2, lw = line
    rest = st['sec_a']*100; present = min(100, rest*1.5)
    cl = cells(); seed = [c for c in cl if c[0] == 'seed'][0]
    # 1) the one (on top): the seed dot, recoloured, swells into the sun and moves to its place
    g = objects.Group(); g.name = 'the-one'
    g.add_shape(objects.Ellipse(NVector(ox, oy), NVector(2*R, 2*R)))
    g.add_shape(objects.Fill(objects.Color(*hex2rgb(st['orb']))))
    g.transform.anchor_point.value = NVector(ox, oy)
    p = g.transform.position
    p.add_keyframe(0, NVector(seed[1], seed[2]), lin); p.add_keyframe(tl['c0'], NVector(seed[1], seed[2]), eio)
    p.add_keyframe(tl['peak'], NVector(ox, oy), lin)
    s0 = seed[3]/R*100; sc = g.transform.scale
    sc.add_keyframe(0, NVector(s0, s0), lin); sc.add_keyframe(tl['c0'], NVector(s0, s0), eo)
    sc.add_keyframe(tl['peak'], NVector(tl['over'], tl['over']), eio); sc.add_keyframe(tl['settle'], NVector(100, 100), lin)
    op = g.transform.opacity; op.add_keyframe(0, 0, lin); op.add_keyframe(tl['c0'], 0, lin); op.add_keyframe(tl['c0']+4, 100, lin)
    layer.add_shape(g)
    # 2) the promise: draws left to right under the whole row, from the first message to the sun's edge
    g = objects.Group(); g.name = 'promise'
    path = objects.Path(); path.shape.value.add_point(NVector(lx1, ly)); path.shape.value.add_point(NVector(lx2, ly)); g.add_shape(path)
    tr = objects.Trim(); tr.start.value = 0
    tr.end.add_keyframe(0, 0, lin); tr.end.add_keyframe(tl['l0'], 0, eo); tr.end.add_keyframe(tl['l1'], 100, lin)
    g.add_shape(tr)
    gs = objects.GradientStroke(); gs.width.value = lw; gs.line_cap = objects.LineCap.Round
    gs.start_point.value = NVector(lx1-lw/2, ly); gs.end_point.value = NVector(lx2+lw/2, ly)
    a, b = st['line']; gs.colors.set_stops([(0, objects.Color(*hex2rgb(a))), (1, objects.Color(*hex2rgb(b)))])
    so = gs.opacity; so.add_keyframe(0, 0, lin); so.add_keyframe(tl['l0'], 0, lin); so.add_keyframe(tl['l0']+3, 100*st['line_a'], lin)
    g.add_shape(gs); layer.add_shape(g)
    # 3) the nine messages
    for idx, (k, x, y, r, i, j) in enumerate(cl):
        g = objects.Group(); g.name = f'{k}-{i}{j}'
        g.add_shape(objects.Ellipse(NVector(x, y), NVector(2*r, 2*r)))
        f = objects.Fill(objects.Color(*hex2rgb(st['sec']))); g.add_shape(f)
        g.transform.anchor_point.value = NVector(x, y)
        ti = t_in(tl, idx, i, j); tu = ti + tl['arrive']
        p = g.transform.position; sc = g.transform.scale; fo = f.opacity
        p.add_keyframe(0, NVector(x-tl['slide'], y), lin); p.add_keyframe(ti, NVector(x-tl['slide'], y), eo); p.add_keyframe(tu, NVector(x, y), lin)
        sc.add_keyframe(0, NVector(55, 55), lin); sc.add_keyframe(ti, NVector(55, 55), eo); sc.add_keyframe(tu, NVector(100, 100), lin)
        fo.add_keyframe(0, 0, lin); fo.add_keyframe(ti, 0, eo); fo.add_keyframe(ti+round(tl['arrive']*0.6), present, lin)
        if k == 'dot':
            fo.add_keyframe(tl['dim0'], present, eio); fo.add_keyframe(tl['dim1'], rest, lin)
        elif k == 'seed':     # hands over to the sun drawn above it
            fo.add_keyframe(tl['c0'], present, lin); fo.add_keyframe(tl['c0']+4, 0, lin)
        else:                 # top / base: pulled into the swelling sun
            ta = tl['c0']+tl['absorb']
            p.add_keyframe(tl['c0'], NVector(x, y), ei); p.add_keyframe(ta, NVector(seed[1], seed[2]), lin)
            sc.add_keyframe(tl['c0'], NVector(100, 100), ei); sc.add_keyframe(ta, NVector(60, 60), lin)
            fo.add_keyframe(tl['c0'], present, ei); fo.add_keyframe(ta, 0, lin)
        layer.add_shape(g)
    if bg and st['bg']:
        bl = objects.ShapeLayer(); bl.name = 'background'; bl.in_point = 0; bl.out_point = n
        bg_g = objects.Group(); bg_g.add_shape(objects.Rect(NVector(512, 512), NVector(1024, 1024)))
        gfb = objects.GradientFill(); gfb.start_point.value = NVector(512, 0); gfb.end_point.value = NVector(512, 1024)
        gfb.colors.set_stops([(0, objects.Color(*hex2rgb(st['bg'][0]))), (1, objects.Color(*hex2rgb(st['bg'][1])))])
        bg_g.add_shape(gfb); bl.add_shape(bg_g); an.add_layer(bl)
    path = f'{MOT}/{name or kind}.json'
    with open(path, 'w') as fp: export_lottie(an, fp)
    return path

def an_n(path): return json.load(open(path))['op']

def lottie_frames(path, size=480, frames=None, alpha=False):
    """Frames rendered FROM the saved Lottie JSON (re-imported) through python-lottie's SVG exporter + cairosvg."""
    from lottie.importers.core import import_lottie
    from lottie.exporters.svg import export_svg
    an = import_lottie(path); n = int(an.out_point)
    frames = range(0, n) if frames is None else frames
    out = []
    for f in frames:
        buf = io.BytesIO(); export_svg(an, buf, frame=min(f, n-1), pretty=False)
        im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=buf.getvalue(), output_width=size, output_height=size)))
        out.append(im.convert('RGBA') if alpha else im.convert('RGB'))
    return an, out

def write_gif(frs, gif_path):
    probe = Image.new('RGB', (frs[0].size[0]*3, frs[0].size[1]))
    for i, k in enumerate((-1, len(frs)*2//3, len(frs)//3)): probe.paste(frs[k], (frs[0].size[0]*i, 0))
    pal = probe.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for f in frs]
    dur = [(30, 30, 40)[i % 3] for i in range(len(q))]; dur[-1] = 1000
    q[0].save(gif_path, save_all=True, append_images=q[1:], duration=dur, loop=0, disposal=1, optimize=False)

def build_gif(path, gif_path, ground=None, size=480):
    """30 fps sampled from the 60 fps Lottie (30/30/40 ms cadence), final frame held 1 s, looping. A transparent
    Lottie (splash) is previewed over its launch ground."""
    n = int(an_n(path)); idx = list(range(0, n, 2)) + [n-1]
    if ground is None:
        _, frs = lottie_frames(path, size, idx)
    else:
        _, raw = lottie_frames(path, size, idx, alpha=True)
        bgim = png(wrap(f'<rect width="1024" height="1024" fill="url(#g)"/>', lg('g', ground[0], ground[1], 0, 0, 0, 1)), size)
        frs = []
        for fr in raw: b = bgim.copy(); b.alpha_composite(fr); frs.append(b.convert('RGB'))
    write_gif(frs, gif_path)

def frame_diff(path, mode, bg=True):
    """Mean abs pixel difference (0-255) between the Lottie's last frame and the static icon, at 512."""
    _, frs = lottie_frames(path, 512, [int(an_n(path))-1], alpha=not bg)
    st = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=icon(M, mode, bg=bg, p='ff_').encode(), output_width=512, output_height=512)))
    a, b = (frs[0], st.convert('RGBA')) if not bg else (frs[0], st.convert('RGB'))
    h = ImageChops.difference(a, b).histogram(); ch = 4 if not bg else 3
    return round(sum(i % 256*v for i, v in enumerate(h))/(512*512*ch), 3)

def build_css_svg(mode=DEFAULT):
    """Self-contained looping CSS reveal, same story and timing as reveal.json, 3.2 s cycle. Static attributes are
    the final frame, so prefers-reduced-motion (animation: none) shows the finished icon."""
    tl = timeline('reveal'); Tc = 3.2; pct = lambda fr: f'{fr/FPS/Tc*100:.2f}%'; hold = f'{(Tc-.25)/Tc*100:.2f}%'
    st = STY[mode]; rest = st['sec_a']; present = min(1, rest*1.5)
    EO = 'cubic-bezier(.2,.7,.3,1)'; EIO = 'cubic-bezier(.45,0,.55,1)'; EI = 'cubic-bezier(.5,0,.8,.4)'
    dots, orb, line = parts(M); _, ox, oy, R = orb; _, lx1, ly, lx2, lw = line; L = lx2-lx1
    css = [f'.a{{transform-box:fill-box;transform-origin:center;animation-duration:{Tc}s;animation-iteration-count:infinite;animation-fill-mode:both}}']
    els = []; cl = cells(); seed = [c for c in cl if c[0] == 'seed'][0]
    for idx, (k, x, y, r, i, j) in enumerate(cl):
        ti = t_in(tl, idx, i, j); tu = ti+tl['arrive']; tm = ti+round(tl['arrive']*.6)
        start = f'0%,{pct(ti)}{{transform:translateX(-{tl["slide"]}px) scale(.55);fill-opacity:0;animation-timing-function:{EO}}}'
        if k == 'dot':
            kf = (f'{start}{pct(tm)}{{fill-opacity:{present:.3f}}}{pct(tu)}{{transform:none}}'
                  f'{pct(tl["dim0"])}{{fill-opacity:{present:.3f};animation-timing-function:{EIO}}}'
                  f'{pct(tl["dim1"])},{hold}{{transform:none;fill-opacity:{rest:.3f};animation-timing-function:ease-in}}100%{{transform:scale(0);fill-opacity:0}}')
            op0 = rest
        elif k == 'seed':
            kf = (f'{start}{pct(tm)}{{fill-opacity:{present:.3f}}}{pct(tu)}{{transform:none}}'
                  f'{pct(tl["c0"])}{{fill-opacity:{present:.3f}}}{pct(tl["c0"]+4)},100%{{transform:none;fill-opacity:0}}')
            op0 = 0
        else:
            ta = tl['c0']+tl['absorb']; dy = seed[2]-y
            kf = (f'{start}{pct(tm)}{{fill-opacity:{present:.3f}}}{pct(tu)}{{transform:none}}'
                  f'{pct(tl["c0"])}{{transform:none;fill-opacity:{present:.3f};animation-timing-function:{EI}}}'
                  f'{pct(ta)},100%{{transform:translateY({dy:.1f}px) scale(.6);fill-opacity:0}}')
            op0 = 0
        css.append(f'@keyframes k{idx}{{{kf}}}')
        els.append(f'<circle class="a" style="animation-name:k{idx}" cx="{x}" cy="{y}" r="{r}" fill="{st["sec"]}" fill-opacity="{op0:.3f}"/>')
    css.append(f'@keyframes kl{{0%,{pct(tl["l0"])}{{stroke-dasharray:0 {L+400:.0f};stroke-opacity:0;animation-timing-function:{EO}}}'
               f'{pct(tl["l0"]+3)}{{stroke-opacity:1}}{pct(tl["l1"])},{hold}{{stroke-dasharray:{L:.1f} {L+400:.0f};stroke-opacity:1;animation-timing-function:ease-in}}'
               f'100%{{stroke-dasharray:{L:.1f} {L+400:.0f};stroke-opacity:0}}}}')
    dx, dy = seed[1]-ox, seed[2]-oy; s0 = seed[3]/R
    css.append(f'@keyframes ko{{0%,{pct(tl["c0"])}{{transform:translate({dx:.1f}px,{dy:.1f}px) scale({s0:.3f});opacity:0;animation-timing-function:{EIO}}}'
               f'{pct(tl["c0"]+4)}{{opacity:1}}{pct(tl["peak"])}{{transform:scale({tl["over"]/100});animation-timing-function:{EIO}}}'
               f'{pct(tl["settle"])},{hold}{{transform:none;opacity:1;animation-timing-function:ease-in}}100%{{transform:none;opacity:0}}}}')
    defs = r3.defs_for(M, mode, 'r_') + lg('r_bg', st['bg'][0], st['bg'][1], 0, 0, 0, 1)
    li = M.index(line)
    els.append(f'<path class="a" style="animation-name:kl" d="M{lx1} {ly}H{lx2}" stroke="url(#r_l{li})" stroke-width="{lw}" stroke-linecap="round" fill="none"/>')
    els.append(f'<circle class="a" style="animation-name:ko" cx="{ox}" cy="{oy}" r="{R}" fill="{st["orb"]}"/>')
    css.append('@media (prefers-reduced-motion: reduce){.a{animation:none!important}}')
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024"><title>soloyolo: the one</title>'
         f'<style>{"".join(css)}</style><defs>{defs}</defs><rect width="1024" height="1024" fill="url(#r_bg)"/>{"".join(els)}</svg>')
    save(f'{MOT}/reveal.svg', s)
    a = png(s, 256).convert('RGB'); b = png(icon(M, mode, p='cc_'), 256).convert('RGB')
    h = ImageChops.difference(a, b).histogram(); return round(sum(i % 256*v for i, v in enumerate(h))/(256*256*3), 3)

def build_motion():
    rep = {}
    films = [('reveal', 'reveal', DEFAULT, True), ('reveal-amber', 'reveal', 'amber', True), ('reveal-cream', 'reveal', 'cream', True),
             ('splash', 'splash', DEFAULT, False), ('splash-dark', 'splash', 'dark', False)]
    out = {}
    for name, kind, mode, bg in films:
        if name == f'reveal-{DEFAULT}': continue      # the same film as reveal.json; copied below
        j = build_lottie(kind, mode, bg=bg, name=name); out[name] = j
        rep[f'{name}_last_frame_vs_static'] = frame_diff(j, mode, bg)
        build_gif(j, f'{MOT}/{name}.gif', ground=None if bg else STY[mode]['bg'])
    shutil.copy(out['reveal'], f'{MOT}/reveal-{DEFAULT}.json'); shutil.copy(f'{MOT}/reveal.gif', f'{MOT}/reveal-{DEFAULT}.gif')
    rep['reveal_s'] = round(an_n(out['reveal'])/FPS, 3); rep['splash_s'] = round(an_n(out['splash'])/FPS, 3)
    tl = timeline('reveal')
    rep['reveal_beats_ms'] = dict(dots_arrive=round((max(t_in(tl, k, *c[4:6]) for k, c in enumerate(cells()))+tl['arrive'])/FPS*1000),
                                  swell_and_promise=round((tl['l1']-tl['c0'])/FPS*1000))
    rep['reveal_svg_static_vs_icon'] = build_css_svg()
    return out['reveal'], rep

# ------------------------------------------------------------------ Lockups (wordmark imported at build time)
def import_wordmark():
    for attempt in (0, 1):
        try:
            for k in [k for k in list(sys.modules) if k in ('wordmark', 'lockup', 'mono', 'geom')]: del sys.modules[k]
            for pth in ('/home/user/logo2/wordmark', '/home/user/logo2/wordmark/src'):
                if pth not in sys.path: sys.path.insert(0, pth)
            import importlib, wordmark, lockup
            return wordmark, lockup
        except Exception as ex:
            print('wordmark import failed:', repr(ex))
            if attempt == 0: time.sleep(60)
    return None, None

PAGES = {'cream': '#f6f4ef', 'night': T['night0']}
def build_lockups():
    """Cream page: the amber tile (never a cream tile on a cream page), tile 2.0 / 3.4 x-height, gap 0.8 / 1.0.
    Night page: the dark tile does not separate from #0e0d0b, so the tileless bone mark, sized so its promise stroke
    equals the letter stroke (its sun then comes out at ~1.0 x-height, the size of the wordmark's o)."""
    wm, lk = import_wordmark()
    if not lk: return dict(lockups='skipped: wordmark import failed twice')
    XH = 80; out = {}; mb = bbox(M); ms = parts(M)[2][4]
    for gname in ('cream', 'night'):
        ink_c = T['paper900'] if gname == 'cream' else '#f6f4ef'
        for kind in ('horizontal', 'stacked'):
            fn = lk.horizontal if kind == 'horizontal' else lk.stacked
            if gname == 'cream':
                ic = lambda x, y, size, _k=kind: nested(M, 'amber', x, y, size, p=f'lk{_k}c_')
                body_, w, h = fn('mono', XH, ink_c, icon=ic, tile_ratio=2.0 if kind == 'horizontal' else 3.4,
                                 gap_ratio=0.8 if kind == 'horizontal' else 1.0)
            else:
                ic = lambda x, y, size, _k=kind: nested(M, 'dark', x, y, size, p=f'lk{_k}n_', clip=False, bg=False)
                body_, w, h = fn('mono', XH, ink_c, icon=ic, gap_ratio=0.8 if kind == 'horizontal' else 1.0,
                                 mark_stroke=ms, mark_bbox=mb)
            pad = XH*1.0; Wt, Ht = w+2*pad, h+2*pad
            s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wt:.1f} {Ht:.1f}" width="{Wt:.0f}" height="{Ht:.0f}">'
                 f'<title>soloyolo</title><rect width="{Wt:.1f}" height="{Ht:.1f}" fill="{PAGES[gname]}"/><g transform="translate({pad} {pad})">{body_}</g></svg>')
            nm = f'{LCK}/lockup-{kind}-{gname}'
            save(nm+'.svg', s)
            Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=int(Wt*2), output_height=int(Ht*2)))).save(nm+'.png')
            out[f'{kind}-{gname}'] = f'{Wt:.0f}x{Ht:.0f}'
    out['night_mark_sun_in_xh'] = round(2*parts(M)[1][3]*(lk.mark_size(XH, ms)/1024)/XH, 2)
    return out

# ------------------------------------------------------------------ Home-screen check
def build_check():
    light = [('cream', png(icon(M, 'cream', p='hc_'), 1024)), ('amber', png(icon(M, 'amber', p='ha_'), 1024))]
    dark = [('dark', png(icon(M, 'dark', p='hd_'), 1024))]
    for sc in (1, 3):
        homescreen(light, sc).save(f'{CHK}/homescreen-light-{sc}x.png')
        homescreen(dark, sc, dark=True).save(f'{CHK}/homescreen-dark-{sc}x.png')
    for nm in ('light', 'dark'):
        im = Image.open(f'{CHK}/homescreen-{nm}-1x.png'); im.resize((im.size[0]*3, im.size[1]*3), Image.NEAREST).save(f'{CHK}/homescreen-{nm}-1x-zoom.png')
    Image.open(f'{CHK}/homescreen-light-1x.png').convert('L').save(f'{CHK}/homescreen-light-1x-grey.png')

# ------------------------------------------------------------------ Sheet + hero
def tint_preview(im, tint=(232, 163, 23)):
    L = im.convert('L'); return Image.composite(Image.new('RGB', im.size, tint), Image.new('RGB', im.size, (18, 16, 12)), L)

def tile_im(mode, size, p, edge=False):
    """A presentation tile: the icon masked to the iOS shape, with a hairline edge where it sits on a page of its own colour."""
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">'
         f'{nested(M, mode, 0, 0, size, p, edge=("#ddd5c5", 1.5*size/360) if edge else None)}</svg>')
    return png(s, size)

def build_sheet(motion_frames):
    Wd, H = 1720, 1060
    sh = Image.new('RGB', (Wd, H), T['paper50']); d = ImageDraw.Draw(sh)
    d.text((48, 32), 'The one', fill=T['paper900'], font=font(44, True))
    d.text((48, 92), 'Messages, and the one that is yours: grown into the sun, the row underlined as a promise.', fill=T['paper700'], font=font(20))
    lab = lambda xx, yy, t, sz=16, c=T['paper700']: d.text((xx, yy), t, fill=c, font=font(sz))
    S = 236; y = 140; x = 48
    for mode, t in ((DEFAULT, 'iOS light (cream, default)'), ('dark', 'iOS dark'), ('tinted', 'iOS tinted')):
        if mode == 'tinted': im = squircle(tint_preview(png(icon(M, mode, p=f'sh{mode}_'), S)).convert('RGBA'))
        else: im = tile_im(mode, S, f'sh{mode}_', edge=(mode == DEFAULT))
        sh.paste(im, (x, y), im); lab(x, y+S+10, t); x += S+30
    comp = png(open(f'{SVG}/android-bg.svg').read(), 1024); comp.alpha_composite(png(open(f'{SVG}/android-fg.svg').read(), 1024))
    a = android_preview(comp).resize((S, S), Image.LANCZOS); sh.paste(a, (x, y), a); lab(x, y+S+10, 'Android'); x += S+30
    th = Image.new('RGBA', (1024, 1024), '#f3e3c3'); mono = png(open(f'{SVG}/android-mono.svg').read(), 1024)
    col = Image.new('RGBA', (1024, 1024), '#4a3410'); col.putalpha(mono.split()[-1]); th.alpha_composite(col)
    a = android_preview(th).resize((S, S), Image.LANCZOS); sh.paste(a, (x, y), a); lab(x, y+S+10, 'Android themed'); x += S+36
    yy = y+4
    for px in (60, 40, 29):
        xx = x
        for mode in ('cream', 'amber', 'dark'):
            im = png(icon(M, mode, p=f'sl{px}{mode}_'), px) if px > 48 else png(hinted_icon(px, mode), px)
            im = squircle(im); sh.paste(im, (xx, yy), im); xx += px+10
        lab(xx+2, yy+px/2-9, f'{px}'); yy += px+20
    lab(x, y+S+10, '60 / 40 / 29 px'); lab(x, y+S+30, '40, 29: hinted 2 x 2 cut', 13, T['paper500'])
    y2 = 470; d.text((48, y2-34), 'Reveal, 1.6 s: messages arrive (0.6 s), a beat, one swells into the sun and takes in its neighbours, the row is underlined',
                     fill=T['paper900'], font=font(17, True))
    fs = 200; gap = (Wd-96-6*fs)/5; xx = 48
    for fr, im in motion_frames:
        im = squircle(im.resize((fs, fs), Image.LANCZOS).convert('RGBA')); sh.paste(im, (int(xx), y2), im)
        lab(int(xx), y2+fs+8, f'{fr/FPS:.2f} s'); xx += fs+gap
    y3 = 750; d.text((48, y3-34), 'Grounds, lockups (mono wordmark), home screen at 1x', fill=T['paper900'], font=font(17, True))
    x = 48
    for mode, t in (('cream', 'cream (default)'), ('amber', 'amber')):
        im = tile_im(mode, 150, f'gr{mode}_', edge=(mode == 'cream')); sh.paste(im, (x, y3), im); lab(x, y3+158, t); x += 170
    x += 10
    lk = [f'{LCK}/lockup-horizontal-cream.png', f'{LCK}/lockup-horizontal-night.png', f'{LCK}/lockup-stacked-cream.png']
    if all(os.path.exists(p) for p in lk):
        h1 = Image.open(lk[0]); k = 300/h1.size[0]; h1 = h1.resize((300, int(h1.size[1]*k)), Image.LANCZOS)
        h2 = Image.open(lk[1]); h2 = h2.resize((300, int(h2.size[1]*300/h2.size[0])), Image.LANCZOS)
        sh.paste(h1.convert('RGB'), (x, y3)); sh.paste(h2.convert('RGB'), (x, y3+h1.size[1]+10))
        st_ = Image.open(lk[2]); k = 190/st_.size[1]; st_ = st_.resize((int(st_.size[0]*k), 190), Image.LANCZOS)
        sh.paste(st_.convert('RGB'), (x+316, y3)); lab(x+316, y3+196, 'horizontal, stacked'); x += 316+st_.size[0]+24
    else:
        lab(x, y3+60, 'lockups skipped (wordmark import failed)'); x += 330
    hs = Image.open(f'{CHK}/homescreen-light-1x.png'); hs = hs.crop((0, 0, hs.size[0], min(hs.size[1], 190)))
    sh.paste(hs, (x, y3)); lab(x, y3+196, 'home screen, 1x (cream, amber)')
    hd = Image.open(f'{CHK}/homescreen-dark-1x.png').crop((0, 0, 200, 190)); sh.paste(hd, (x+hs.size[0]+16, y3)); lab(x+hs.size[0]+16, y3+196, 'dark, 1x')
    lab(48, H-40, 'soloyolo icon concept, round 3. Master on a 1024 grid: longest side 600, dots 80, sun 342, promise 56; Android adaptive 108dp; splash 288dp.', 14, T['paper500'])
    sh.save(f'{ROOT}/sheet.png')

def build_hero():
    """1600 x 900 on #f6f4ef: the default (cream, with a hairline edge so it holds on its own colour) and the dark icon at
    360, the horizontal cream lockup underneath. No other text."""
    Wd, H = 1600, 900; S = 360
    hero = Image.new('RGBA', (Wd, H), '#f6f4ef')
    gap = 120; x0 = (Wd-2*S-gap)//2; y0 = 120
    for i, mode in enumerate((DEFAULT, 'dark')):
        im = tile_im(mode, S, f'hero{mode}_', edge=(mode == DEFAULT)); hero.alpha_composite(im, (x0+i*(S+gap), y0))
    p = f'{LCK}/lockup-horizontal-cream.svg'
    if os.path.exists(p):
        s = open(p).read().replace('fill="#f6f4ef"/>', 'fill="none"/>', 1)
        w0, h0 = [float(v) for v in s.split('viewBox="')[1].split('"')[0].split()[2:]]
        tw = 560; th = int(h0*tw/w0)
        lk = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=tw, output_height=th))).convert('RGBA')
        hero.alpha_composite(lk, ((Wd-tw)//2, y0+S+(H-y0-S-th)//2))
    hero.convert('RGB').save(f'{ROOT}/hero.png')

# ------------------------------------------------------------------ main
if __name__ == '__main__':
    build_ios()
    MA, ares = build_android()
    sres = build_splash()
    rv, mrep = build_motion()
    lres = build_lockups()
    build_check()
    keys = [0, 20, 40, 52, 66, 95]
    _, frs = lottie_frames(rv, 400, keys)
    build_sheet(list(zip(keys, frs)))
    build_hero()
    x0, y0, x1, y1 = bbox(M); gx, gy = area_centroid(M); dots, orb, line = parts(M)
    report = dict(default_ground=DEFAULT,
                  master=dict(bbox=[round(v, 1) for v in (x0, y0, x1, y1)], longest=round(max(x1-x0, y1-y0), 1),
                              ink_cover=round(ink_area(M)/1024**2, 4), bbox_centre=[round((x0+x1)/2, 1), round((y0+y1)/2, 1)],
                              ink_centroid=[round(gx, 1), round(gy, 1)], optical_centre=[round(v, 1) for v in optical_centre(M)],
                              sun_diameter=round(2*orb[3], 1), dot_diameter=round(2*dots[0][3], 1), promise=[round(line[3]-line[1]+line[4], 1), line[4]],
                              dot_px_at_29=dict(master=round(2*dots[0][3]*29/1024, 2), hinted=r3.HINTS[29]['dd'])),
                  contrast_at_40px={m: metrics(m) for m in ('cream', 'amber', 'dark')},
                  android=ares, **sres, **mrep, lockups=lres)
    json.dump(report, open(f'{HERE}/build-report.json', 'w'), indent=1)
    print(json.dumps(report, indent=1))
