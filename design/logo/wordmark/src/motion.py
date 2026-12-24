"""Write-on of the monoline wordmark, as Lottie (trim paths along the centreline strokes) + a GIF rendered from it.

Story: one pen writes "soloyolo" left to right, letter by letter, each stroke in its natural direction. A 120 ms
beat. Then the promise underline draws under "olo" in 300 ms (ease-out): in the joined form (default) the pen picks
up where the y's descender stopped, turns right and runs on, warming from ink to tangerine -> orchid; in the detached
form a separate line draws left to right. Over the last 100 ms the strokes cross-fade to the outlined wordmark (same
ink, same place; it differs only where the s spine and the y join thin), so the end frame is exactly the static logo.
Run: python3 src/motion.py [outdir]
"""
import sys, os, io, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
import kit  # noqa: F401  (adds python-lottie to sys.path)
import cairosvg
from PIL import Image
from lottie import objects as lo
from lottie.nvector import NVector
from lottie.exporters.core import export_lottie
from lottie.exporters.svg import export_svg
import wordmark as WM, mono
from geom import arc, transform, bbox

FPS = 60
CW, CH = 1200, 520           # canvas
XHPX = 150.0                 # x-height of the wordmark in the film
INK = '#16150f'; CREAM = ('#fff8ef', '#f3eadd')
# frames (60 fps): letters write 2..64; beat 64..71 (120 ms); underline 71..89 (300 ms, ease-out);
# cross-fade to the outlines 89..95 (100 ms); hold; last frame 98 (1.65 s). Plain: no underline, fade 64..70, end 73.
T = dict(n=99, w0=2, w1=64, u0=71, u1=89, swap=95, fade=6)
LIFT = 0.35                  # pen-lift between strokes, in x-heights of travel (gives the writing a rhythm)

def bez_ease(x1, y1, x2, y2):
    def f(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        a, b = 0.0, 1.0
        for _ in range(40):
            t = (a + b) / 2
            xt = 3*(1-t)**2*t*x1 + 3*(1-t)*t*t*x2 + t**3
            a, b = (t, b) if xt < x else (a, t)
        return 3*(1-t)**2*t*y1 + 3*(1-t)*t*t*y2 + t**3
    return f
PEN = bez_ease(0.3, 0.0, 0.2, 1.0)       # the pen starts gently and settles (ease-out at the end)
LINE = bez_ease(0.0, 0.0, 0.58, 1.0)      # the underline: CSS ease-out

def _rgb(h):
    h = h.lstrip('#'); return lo.Color(*(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)))

def geometry(xh=XHPX, y_form='cup', form='joined'):
    """Centreline strokes (in film px, wordmark coords: x from the ink's left, baseline y=0), stroke width, the
    outline chains, the underline geometry, and the wordmark metrics. form: 'joined' | 'detached' | None (plain)."""
    u, s = WM._scale('mono', None, xh, y_form)
    tr = WM._track('mono', xh)
    word = 'soloYolo' if y_form == 'cup' else 'soloyolo'
    placed, _ = mono.layout(word, tracking=tr * mono.XH)
    ul = None
    if form == 'joined':
        g = WM._ul_units(u, 'joined'); r = WM.UL['turn'] * mono.XH
        ul = dict(kind='joined', chain=transform(g['chain'], s, 0, 0), w=g['w0'] * s,
                  x_turn=g['x_turn'] * s, x_end=(g['x_end'] + g['w1'] / 2) * s)
    elif form == 'detached':
        x0, x1, yc, w = WM._underline_geom('mono', u, s, y_form, 'detached')
        ul = dict(kind='detached', chain=[((x0, yc), (x0 + (x1 - x0) / 3, yc), (x0 + 2 * (x1 - x0) / 3, yc), (x1, yc))], w=w,
                  x_turn=x0 - w / 2, x_end=x1 + w / 2)
    strokes = []
    for ch, dx, gl in placed:
        if ch == 'Y' and form == 'joined':
            gu = WM._ul_units(u, 'joined')
            gl = mono.glyph_y_cup3(tail='joined', ul=dict(depth=gu['y_stem'] + WM.UL['turn'] * mono.XH,
                                                          r=WM.UL['turn'] * mono.XH, x_end=gu['x_end']))
        for kind, chain, w in gl['centre']:
            chain = transform(chain, 1, dx, 0)
            if kind == 'closed':      # the o: start at one o'clock and go anticlockwise, like a pen
                x0, y0, x1, y1 = bbox([chain])
                cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
                a0 = -math.radians(60)
                chain = arc(cx, cy, rx, ry, a0, a0 - 2 * math.pi)
            strokes.append(transform(chain, s, -u['x0'] * s, 0))
    outl = WM._chains('mono', u, s, y_form, form if form == 'joined' else None)
    m = WM.info('mono', None, xh, y_form=y_form, underline=bool(form), underline_form=form)
    return dict(strokes=strokes, sw=mono.SW * s, outlines=outl, ul=ul, m=m, width=u['width'] * s, form=form)

def _length(chain, n=40):
    from geom import bez
    L = 0.0
    for c in chain:
        p = c[0]
        for i in range(1, n + 1):
            q = bez(c, i / n); L += math.dist(p, q); p = q
    return L

def _bezier(chain, closed=False):
    b = lo.Bezier(); b.closed = closed
    pts = [chain[0][0]] + [c[3] for c in chain]
    for i, p in enumerate(pts):
        if closed and i == len(pts) - 1: break
        tin = (chain[i - 1][2][0] - p[0], chain[i - 1][2][1] - p[1]) if i > 0 else (0, 0)
        if closed and i == 0: tin = (chain[-1][2][0] - p[0], chain[-1][2][1] - p[1])
        tout = (chain[i][1][0] - p[0], chain[i][1][1] - p[1]) if i < len(chain) else (0, 0)
        b.add_point(NVector(p[0], p[1]), NVector(*tin), NVector(*tout))
    return b

def schedule(G):
    """Trim end (0..1) per stroke for each frame, and the underline's."""
    lens = [_length(c) for c in G['strokes']]
    lift = LIFT * XHPX
    starts = []; acc = 0.0
    for L in lens:
        starts.append(acc); acc += L + lift
    total = acc - lift
    def at(f):
        p = PEN((f - T['w0']) / (T['w1'] - T['w0'])) * total
        ends = [min(max((p - a) / L, 0.0), 1.0) for a, L in zip(starts, lens)]
        ue = LINE((f - T['u0']) / (T['u1'] - T['u0'])) if G['ul'] else 0.0
        return ends, ue
    return at

def timing(form):
    if form: return T['n'], T['swap'], T['fade']
    return T['w1'] + 10, T['w1'] + 6, T['fade']

def build(form='joined', ground=True):
    """form 'joined' (default) | 'detached' = letters + underline; None = letters only."""
    G = geometry(form=form); at = schedule(G)
    n, swap, fade = timing(form)
    an = lo.Animation(n, FPS); an.width = CW; an.height = CH
    an.name = f'soloyolo wordmark write-on ({form or "plain"})'
    m = G['m']
    ox = (CW - G['width']) / 2
    oy = (CH - m['height']) / 2 + m['ascender']
    def placed_layer(name):
        L = lo.ShapeLayer(); L.name = name
        L.transform.position.value = NVector(ox, oy)
        an.add_layer(L); return L
    # top: outlined wordmark (the static logo) incl. its underline, faded in over the strokes at the end
    OL = placed_layer('wordmark (outlined)')
    og = lo.Group(); og.name = 'soloyolo'
    for c in G['outlines']:
        og.add_shape(lo.Path(_bezier(c, closed=True)))
    og.add_shape(lo.Fill(_rgb(INK))); OL.add_shape(og)
    a, b = WM.UL_COLORS['light']
    ul_out = None
    if G['ul']:
        ug = lo.Group(); ug.name = 'underline (outlined)'
        if G['ul']['kind'] == 'joined':
            gu = WM._ul_units(WM._scale('mono', None, XHPX)[0], 'joined'); s_ = WM._scale('mono', None, XHPX)[1]
            ug.add_shape(lo.Path(_bezier(transform(WM._joined_outline(gu), s_, 0, 0), closed=True)))
        else:
            from geom import stroke_open
            ug.add_shape(lo.Path(_bezier(stroke_open(G['ul']['chain'], G['ul']['w']), closed=True)))
        gf = lo.GradientFill(); gf.start_point.value = NVector(G['ul']['x_turn'], 0); gf.end_point.value = NVector(G['ul']['x_end'], 0)
        gf.colors.set_stops(_ul_stops(G)); ug.add_shape(gf); OL.add_shape(ug); ul_out = ug
    # the pen: underline stroke, then the letter strokes
    SL = placed_layer('wordmark (write-on strokes)')
    ul_groups = []
    if G['ul']:
        gr = lo.Group(); gr.name = 'underline'
        gr.add_shape(lo.Path(_bezier(G['ul']['chain'])))
        tm = lo.Trim(); gr.add_shape(tm)
        gs = lo.GradientStroke(G['ul']['w']); gs.line_cap = lo.LineCap.Round; gs.line_join = lo.LineJoin.Round
        gs.start_point.value = NVector(G['ul']['x_turn'], 0); gs.end_point.value = NVector(G['ul']['x_end'], 0)
        gs.colors.set_stops(_ul_stops(G))
        gr.add_shape(gs); SL.add_shape(gr); ul_groups.append((gr, tm))
    groups = []
    for k, c in enumerate(G['strokes']):
        gr = lo.Group(); gr.name = f'stroke {k}'
        gr.add_shape(lo.Path(_bezier(c)))
        tm = lo.Trim(); gr.add_shape(tm)
        st = lo.Stroke(_rgb(INK), G['sw']); st.line_cap = lo.LineCap.Round; st.line_join = lo.LineJoin.Round
        gr.add_shape(st); SL.add_shape(gr); groups.append((gr, tm))
    if ground:
        BL = lo.ShapeLayer(); BL.name = 'cream ground'; an.add_layer(BL)
        bg = lo.Group(); rc = lo.Rect(); rc.position.value = NVector(CW / 2, CH / 2); rc.size.value = NVector(CW, CH)
        bg.add_shape(rc); gf = lo.GradientFill()
        gf.start_point.value = NVector(CW / 2, 0); gf.end_point.value = NVector(CW / 2, CH)
        gf.colors.set_stops([(0, _rgb(CREAM[0])), (1, _rgb(CREAM[1]))]); bg.add_shape(gf); BL.add_shape(bg)
    # bake keyframes per frame (linear between), so every player shows the same curve
    for f in range(n + 1):
        ends, ue = at(f)
        xf = min(max((f - (swap - fade)) / fade, 0.0), 1.0)          # 0 -> 1 over the cross-fade
        xf = xf * xf * (3 - 2 * xf)
        for (gr, tm), e in zip(groups, ends):
            tm.end.add_keyframe(f, e * 100)
            gr.transform.opacity.add_keyframe(f, (100 * (1 - xf)) if e > 0.002 else 0)
        for gr, tm in ul_groups:
            tm.end.add_keyframe(f, ue * 100)
            gr.transform.opacity.add_keyframe(f, (100 * (1 - xf)) if ue > 0.002 else 0)
        og.transform.opacity.add_keyframe(f, 100 * xf)
        if ul_out: ul_out.transform.opacity.add_keyframe(f, 100 * xf)
    for L in an.layers: L.in_point = 0; L.out_point = n
    return an

def _ul_stops(G):
    a, b = WM.UL_COLORS['light']
    if G['ul']['kind'] == 'joined':
        x_t, x_e = G['ul']['x_turn'], G['ul']['x_end']
        o1 = (WM.UL['blend'] * XHPX) / (x_e - x_t)
        return [(0, _rgb(INK)), (o1, _rgb(a)), (1, _rgb(b))]
    return [(0, _rgb(a)), (1, _rgb(b))]

def frame_png(an, f, width):
    buf = io.BytesIO(); export_svg(an, buf, f, pretty=False)
    h = round(width * CH / CW)
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=buf.getvalue(), output_width=width, output_height=h))).convert('RGB')

def gif(an, path, width=600, step=2, hold_ms=1000):
    n = int(an.out_point); idx = list(range(0, n, step)) + [n - 1]
    frames = [frame_png(an, f, width).convert('P', palette=Image.ADAPTIVE, colors=255) for f in idx]
    dur = [round(1000 / FPS * step)] * (len(frames) - 1) + [hold_ms]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=dur, loop=0, optimize=False, disposal=1)
    return idx

def static_png(width, form='joined'):
    """The static wordmark on the same canvas, for the end-frame check."""
    G = geometry(form=form); m = G['m']
    ox = (CW - G['width']) / 2
    oy = (CH - m['height']) / 2 + m['ascender']
    g, w, h = WM.wordmark('mono', INK, None, x_height_px=XHPX, underline='light' if form else False,
                          underline_form=form)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{width}" height="{round(width*CH/CW)}">'
           f'<defs><linearGradient id="bgc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CREAM[0]}"/>'
           f'<stop offset="1" stop-color="{CREAM[1]}"/></linearGradient></defs><rect width="{CW}" height="{CH}" fill="url(#bgc)"/>'
           f'<g transform="translate({ox:.3f} {oy:.3f})">{g}</g></svg>')
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB')

VARIANTS = [('joined', 'write-on'), ('detached', 'write-on-detached'), (None, 'write-on-plain')]

def export_all(out):
    import numpy as np
    os.makedirs(out, exist_ok=True); report = {}
    for form, name in VARIANTS:
        an = build(form)
        with open(f'{out}/{name}.json', 'w') as fp: export_lottie(an, fp)
        gif(an, f'{out}/{name}.gif')
        last = np.asarray(frame_png(an, int(an.out_point) - 1, CW), dtype=float)
        ref = np.asarray(static_png(CW, form), dtype=float)
        diff = np.abs(last - ref).max(axis=2)
        report[name] = dict(frames=int(an.out_point), seconds=round(int(an.out_point) / FPS, 2),
                            end_max_diff=float(diff.max()), px_over_24=int((diff > 24).sum()))
        fr = [frame_png(an, f, 400) for f in range(0, int(an.out_point), 8)] + [frame_png(an, int(an.out_point) - 1, 400)]
        strip = Image.new('RGB', (400 * 2, (len(fr) + 1) // 2 * 174), 'white')
        for i, im in enumerate(fr): strip.paste(im, ((i % 2) * 400, (i // 2) * 174))
        strip.save(f'{out}/{name}-frames.png')
    return report

if __name__ == '__main__':
    print(export_all(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'motion')))
