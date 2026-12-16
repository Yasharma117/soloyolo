"""Cheer motion (round 3): one timeline spec -> Lottie JSON (python-lottie), GIF rendered from that JSON, CSS-animated SVG.

Story: the tick is WRITTEN as one continuous stroke (trim path: short arm down, through V, long arm up), and the
body drops out of V as the pen passes through it. The flick carries the tick 4 deg past and it settles; only then do
the three fillets close the junction (so the end state is the static outline). The sun head rises 40 px out of the
crook WHILE it scales, with one small overshoot (1.1x), the "yay". The last keyframe is the last frame.
"""
import io, json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from mark import *  # noqa
from mark import GROUNDS, INK, BONE, colours, fillet_pieces, poly_d
from lottie import objects, NVector
from lottie.objects import easing as E
from lottie.utils.color import color_from_hex
from lottie.exporters.core import export_lottie
from lottie.exporters.cairo import export_png
from lottie.parsers.tgs import parse_tgs
from PIL import Image

FPS = 60

class Bez:
    """cubic-bezier(x1,y1,x2,y2) easing for the segment that starts at this keyframe."""
    def __init__(self, x1, y1, x2, y2): self.h = (x1, y1, x2, y2)
    def __call__(self, kf):
        kf.out_value = E.KeyframeBezierHandle(self.h[0], self.h[1])
        kf.in_value = E.KeyframeBezierHandle(self.h[2], self.h[3])
    def css(self): return 'cubic-bezier(%g,%g,%g,%g)' % self.h

OUT = Bez(0.16, 1, 0.3, 1)        # ease-out (entrances)
PEN = Bez(0.42, 0, 0.18, 1)       # the pen gathers speed down the short arm and the flick leaves fast, then eases out
SETTLE = Bez(0.4, 0, 0.2, 1)
FADE = Bez(0.3, 0, 0.3, 1)
RISE = Bez(0.25, 0.7, 0.3, 1)     # a softer ease-out, so the rise is still visibly travelling while the head grows
RISE_PX = 40


def timeline(kind):
    """frames @60 fps. Each track: list of (frame, value, easing to the next keyframe)."""
    if kind == 'reveal':      # 1.4 s = 84 frames; the head settles on the last frame
        t = dict(tick=[(6, 0, PEN), (40, 100, None)],
                 stem=[(20, 0, OUT), (38, 100, None)],          # drops out of V as the pen passes it
                 rot=[(6, 0, SETTLE), (40, -4, SETTLE), (54, 0, None)],
                 fil=[(54, 0, FADE), (57, 100, None)],          # a quick close once the tick has settled
                 head=[(50, 0, OUT), (68, 110, SETTLE), (84, 100, None)],
                 rise=[(50, 0, RISE), (80, 1, None)])           # rises across the whole scale
        return t, 84
    else:                      # splash, 0.8 s = 48 frames
        t = dict(tick=[(0, 0, PEN), (20, 100, None)],
                 stem=[(8, 0, OUT), (19, 100, None)],
                 rot=[(0, 0, SETTLE), (20, -3, SETTLE), (28, 0, None)],
                 fil=[(28, 0, FADE), (30, 100, None)],
                 head=[(24, 0, OUT), (37, 108, SETTLE), (48, 100, None)],
                 rise=[(24, 0, RISE), (46, 1, None)])
        return t, 48

def _kfs(prop, track, conv=lambda v: v):
    for fr, v, ez in track:
        prop.add_keyframe(fr, conv(v), ez or E.Linear())

def _hold_opacity(prop, start):
    """0 until `start`, then 100 (avoids a round-cap dot on a zero-length trimmed stroke)."""
    if start <= 0: prop.value = 100; return
    prop.add_keyframe(0, 0, E.Hold()); prop.add_keyframe(start, 100, E.Hold())

def _stroke(col, w):
    st = objects.Stroke(color_from_hex(col), w)
    st.line_cap = objects.LineCap.Round; st.line_join = objects.LineJoin.Round
    return st

def _path(pts, closed=False):
    p = objects.Path(); bz = p.shape.value
    for q in pts: bz.add_point(NVector(*q))
    bz.closed = closed
    return p

def rise_start(g):
    """The head starts RISE_PX lower, on the line from the head centre down to V."""
    (hx, hy), V = g['H'], g['V']; d = math.dist(g['H'], V)
    return hx + (V[0]-hx)*RISE_PX/d, hy + (V[1]-hy)*RISE_PX/d

def build_lottie(g, kind, ground='cream', bg=True):
    tl, n = timeline(kind)
    an = objects.Animation(n, FPS); an.width = an.height = W; an.name = f'soloyolo cheer {kind} {ground}'
    c = colours('ink', ground); body = c['body']
    (hx, hy), r = g['H'], g['r']; V = g['V']
    # head (top layer): solid sun, rises 40 px while it pops once
    hl = objects.ShapeLayer(); hl.name = 'head'; hg = objects.Group()
    hg.add_shape(objects.Ellipse(NVector(hx, hy), NVector(2*r, 2*r)))
    hg.add_shape(objects.Fill(color_from_hex(c['head'])))
    hg.transform.anchor_point.value = NVector(hx, hy)
    sx, sy = rise_start(g)
    _kfs(hg.transform.position, tl['rise'], lambda q: NVector(sx+(hx-sx)*q, sy+(hy-sy)*q))
    _kfs(hg.transform.scale, tl['head'], lambda s: NVector(s, s))
    _hold_opacity(hg.transform.opacity, tl['head'][0][0])
    hl.add_shape(hg); an.add_layer(hl)
    # body layer: the tick (one trimmed stroke L -> V -> R) rotating about V, the fillets, the stem
    bl = objects.ShapeLayer(); bl.name = 'body'
    tg = objects.Group(); tg.name = 'tick'
    tg.add_shape(_path([g['L'], V, g['R']]))
    tm = objects.Trim(); _kfs(tm.end, tl['tick']); tg.add_shape(tm); tg.add_shape(_stroke(body, g['w']))
    _hold_opacity(tg.transform.opacity, tl['tick'][0][0])
    tg.transform.anchor_point.value = NVector(*V); tg.transform.position.value = NVector(*V)
    _kfs(tg.transform.rotation, tl['rot'])
    bl.add_shape(tg)
    fg = objects.Group(); fg.name = 'fillets'
    for fl in fillet_pieces(g): fg.add_shape(_path(fl, True))
    fg.add_shape(objects.Fill(color_from_hex(body))); _kfs(fg.transform.opacity, [(0, 0, E.Hold())] + tl['fil'])
    bl.add_shape(fg)
    stg = objects.Group(); stg.name = 'stem'; stg.add_shape(_path([V, g['S']]))   # grows down out of V
    tm = objects.Trim(); _kfs(tm.end, tl['stem']); stg.add_shape(tm); stg.add_shape(_stroke(body, g['w']))
    _hold_opacity(stg.transform.opacity, tl['stem'][0][0]); bl.add_shape(stg)
    an.add_layer(bl)
    if bg:
        gl = objects.ShapeLayer(); gl.name = 'background'
        bgg = objects.Group(); bgg.add_shape(objects.Rect(NVector(C, C), NVector(W, W)))
        a, b = GROUNDS[ground]
        f_ = objects.GradientFill([(0, color_from_hex(a)), (1, color_from_hex(b))])
        f_.start_point.value = NVector(0, 0); f_.end_point.value = NVector(0, W)
        bgg.add_shape(f_); gl.add_shape(bgg); an.add_layer(gl)
    return an

def save_lottie(an, path):
    export_lottie(an, path)
    d = json.load(open(path)); json.dump(d, open(path, 'w'), separators=(',', ':'))

def gif_from_lottie(json_path, gif_path, size=480, under='#f6f4ef', step=2, hold_ms=1000):
    """Re-imports the saved JSON and renders each frame through python-lottie's own renderer."""
    an = parse_tgs(json_path)
    frames = []; n = int(an.out_point)
    idx = list(range(0, n, step)) + [n]
    for i in idx:
        buf = io.BytesIO(); export_png(an, buf, i); buf.seek(0)
        im = Image.open(buf).convert('RGBA').resize((size, size), Image.LANCZOS)
        base = Image.new('RGBA', (size, size), under); base.alpha_composite(im)
        frames.append(base.convert('RGB'))
    per = 1000*step/FPS
    durs = [int(round(per/10))*10 if k % 3 else int(per//10)*10 + 10 for k in range(len(frames))]
    durs[-1] = hold_ms
    pal = [fr.quantize(colors=255, method=Image.Quantize.MEDIANCUT) for fr in frames]
    pal[0].save(gif_path, save_all=True, append_images=pal[1:], duration=durs, loop=0, disposal=1, optimize=False)
    return frames, idx

def frame_png(json_path, frame, size=240, under='#f6f4ef'):
    an = parse_tgs(json_path); buf = io.BytesIO(); export_png(an, buf, frame); buf.seek(0)
    im = Image.open(buf).convert('RGBA').resize((size, size), Image.LANCZOS)
    base = Image.new('RGBA', (size, size), under); base.alpha_composite(im); return base

# ---------------------------------------------------------------- CSS-animated SVG

def css_svg(g, kind='reveal', ground='cream', loop_hold=1.4):
    tl, n = timeline(kind); dur = n/FPS; period = dur + loop_hold
    pct = lambda fr: 100*fr/FPS/period
    c = colours('ink', ground); body = c['body']
    (hx, hy), r = g['H'], g['r']; V = g['V']
    sx, sy = rise_start(g)

    def kfrules(name, track, fmt, before=None):
        out = [f'@keyframes {name}{{']
        if before is not None and track[0][0] > 0:
            out.append(f'0%{{{before}animation-timing-function:step-end;}}')
        for fr, v, ez in track:
            tf = f'animation-timing-function:{ez.css()};' if ez else ''
            out.append(f'{pct(fr):.3f}%{{{fmt(v)}{tf}}}')
        out.append(f'100%{{{fmt(track[-1][1])}}}}}')
        return ''.join(out)

    dash = lambda v: f'stroke-dashoffset:{1-v/100:.4f};'
    css = ['.s,.t{stroke-dasharray:1 2;}',
           kfrules('cs', tl['stem'], lambda v: dash(v)+'opacity:1;', 'stroke-dashoffset:1;opacity:0;'),
           kfrules('ct', tl['tick'], lambda v: dash(v)+'opacity:1;', 'stroke-dashoffset:1;opacity:0;'),
           kfrules('crot', tl['rot'], lambda v: f'transform:rotate({v}deg);', 'transform:rotate(0deg);'),
           kfrules('cf', tl['fil'], lambda v: f'opacity:{v/100:.2f};', 'opacity:0;')]
    # head: position and scale share one transform, so sample both tracks at every keyframe of either (linear between)
    frames = sorted({fr for fr, _, _ in tl['head']} | {fr for fr, _, _ in tl['rise']} |
                    set(range(tl['head'][0][0], tl['head'][-1][0], 2)))
    # sample the eased curves (cubic-bezier) numerically so the CSS head follows the Lottie closely
    def eased(track, fr):
        for i, (f0, v0, ez) in enumerate(track):
            if i+1 < len(track) and f0 <= fr <= track[i+1][0]:
                f1, v1, _ = track[i+1]; u = (fr-f0)/(f1-f0) if f1 > f0 else 1
                return v0 + (v1-v0)*(_bez(ez.h, u) if ez else u)
        return track[0][1] if fr < track[0][0] else track[-1][1]
    hk = ['@keyframes ch{', f'0%{{opacity:0;transform:translate({sx-hx:.1f}px,{sy-hy:.1f}px) scale(0);animation-timing-function:step-end;}}']
    for fr in frames:
        q = eased(tl['rise'], fr); s = eased(tl['head'], fr)/100
        hk.append(f'{pct(fr):.3f}%{{opacity:1;transform:translate({(sx-hx)*(1-q):.1f}px,{(sy-hy)*(1-q):.1f}px) scale({s:.3f});}}')
    hk.append('100%{opacity:1;transform:none;}}'); css.append(''.join(hk))
    P = f'{period:.2f}s infinite both'
    css.append(f'.s{{animation:cs {P};}}.t{{animation:ct {P};}}.fl{{animation:cf {P};}}'
               f'.rg{{transform-box:view-box;transform-origin:{V[0]:.1f}px {V[1]:.1f}px;animation:crot {P};}}'
               f'.h{{transform-box:view-box;transform-origin:{hx:.1f}px {hy:.1f}px;animation:ch {P};}}'
               '@media (prefers-reduced-motion:reduce){.s,.t,.fl,.rg,.h{animation:none!important;}'
               '.s,.t{stroke-dasharray:none;stroke-dashoffset:0;opacity:1;}.h,.rg{transform:none;opacity:1;}.fl{opacity:1;}}')
    a, b = GROUNDS[ground]
    defs = lgu('bg', a, b, 0, 0, 0, W)
    fills = ''.join(f'<path d="{poly_d(fl)}" fill="{body}"/>' for fl in fillet_pieces(g))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{W}" height="{W}">'
            f'<title>soloyolo</title><style>{"".join(css)}</style><defs>{defs}</defs>'
            f'<rect width="{W}" height="{W}" fill="url(#bg)"/>'
            + stroke(f'M{V[0]:.1f} {V[1]:.1f} L{g["S"][0]:.1f} {g["S"][1]:.1f}', body, g['w'], 's', ' pathLength="1"')
            + f'<g class="fl">{fills}</g>'
            + '<g class="rg">' + stroke(f'M{P_(g["L"])} L{P_(V)} L{P_(g["R"])}', body, g['w'], 't', ' pathLength="1"') + '</g>'
            + f'<circle class="h" cx="{hx:.1f}" cy="{hy:.1f}" r="{r:.1f}" fill="{c["head"]}"/></svg>')

def _bez(h, x):
    """y of cubic-bezier(h) at progress x (Newton on x(t))."""
    x1, y1, x2, y2 = h
    bx = lambda t: 3*(1-t)**2*t*x1 + 3*(1-t)*t*t*x2 + t**3
    by = lambda t: 3*(1-t)**2*t*y1 + 3*(1-t)*t*t*y2 + t**3
    t = x
    for _ in range(20):
        d = (bx(t+1e-4)-bx(t-1e-4))/2e-4 or 1e-6
        t = max(0, min(1, t - (bx(t)-x)/d))
    return by(t)
