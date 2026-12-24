"""Motion for 'Pulled out': Lottie (reveal + splash), GIFs rendered FROM the Lottie, and a CSS-animated SVG.
Story (reveal, 1.6 s): a round bubble lands (scales in from 0.85 over 180 ms, from its tail tip), holding a short thread of three lines.
The last line warms into the promise gradient, the other two fall away, and the promise is pulled out
through the bubble's side, stretching into the hero line. Splash (0.9 s): land + pull, nothing else."""
import io, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/logo2/kit')
from kit import T, png
import cairosvg
from PIL import Image
from lottie import objects, NVector, Color
from lottie.objects import easing
from lottie.exporters.core import export_lottie
from lottie.exporters.svg import export_svg
from mark import bubble_nodes, tail_tip, INK, BONE, PAPER, G_LIGHT, G_NIGHT, AMBER, CREAM, NIGHT

FPS = 60

def hexc(h):
    h = h.lstrip('#'); return Color(*(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)))

class CB:
    """CSS-style cubic-bezier easing for the segment that starts at this keyframe."""
    def __init__(self, x1, y1, x2, y2): self.v = (x1, y1, x2, y2)
    def __call__(self, kf):
        kf.out_value = easing.KeyframeBezierHandle(self.v[0], self.v[1])
        kf.in_value = easing.KeyframeBezierHandle(self.v[2], self.v[3])
OUT = CB(0.16, 1, 0.3, 1)       # ease-out (entrances)
INOUT = CB(0.65, 0, 0.35, 1)
PULL = CB(0.5, 0, 0.15, 1)      # a tug: slow first millimetre, then it comes free and decelerates
LIN = easing.Linear()
HOLD = easing.Jump()

# frame timings (60 fps). pop = (start, end) of the 0.85 -> 1 scale-in; every (a, b) is a segment.
TIMES = dict(reveal=dict(n=96, pop=(0, 11), type=(12, 24), warm=(26, 40), fall=(28, 46), pull=(34, 78), settle=(78, 86)),
             splash=dict(n=54, pop=(0, 9), type=(6, 14), warm=(8, 18), fall=None, pull=(16, 46), settle=(46, 52)))

def bez_from_nodes(nodes, closed=True):
    b = objects.Bezier(); b.closed = closed
    for n in nodes: b.add_point(NVector(n[0], n[1]), NVector(n[2], n[3]), NVector(n[4], n[5]))
    return b

def seg(x0, y, x1):
    b = objects.Bezier(); b.closed = False
    b.add_point(NVector(x0, y)); b.add_point(NVector(x1, y)); return b

def anim_prop(prop, keys, wrap=lambda v: v):
    """keys: list of (frame, value, easing)."""
    for f, v, e in keys: prop.add_keyframe(f, wrap(v), e)

def layer(name, n):
    L = objects.ShapeLayer(); L.name = name; L.in_point = 0; L.out_point = n; return L

def grad_colors(stops):
    gc = objects.GradientColors(); gc.set_stops([(o, hexc(c)) for o, c in stops]); return gc

def stroke_line(group, keys_seg, keys_w, paint, cap_round=True):
    """A round-capped line whose endpoints and width are keyframed. paint: ('solid', hex) or
    ('grad', stops, keys_points) where keys_points = [(f, (x0,y0), (x1,y1), e)]."""
    p = objects.Path()
    if len(keys_seg) == 1: p.shape.value = seg(*keys_seg[0][1])
    else: anim_prop(p.shape, keys_seg, lambda v: seg(*v))
    group.add_shape(p)
    if paint[0] == 'solid':
        s = objects.Stroke(hexc(paint[1]), 1)
    else:
        s = objects.GradientStroke(); s.colors = grad_colors(paint[1]); s.gradient_type = objects.GradientType.Linear
        kp = paint[2]
        if len(kp) == 1: s.start_point.value = NVector(*kp[0][1]); s.end_point.value = NVector(*kp[0][2])
        else:
            anim_prop(s.start_point, [(f, a, e) for f, a, b, e in kp], lambda v: NVector(*v))
            anim_prop(s.end_point, [(f, b, e) for f, a, b, e in kp], lambda v: NVector(*v))
    s.line_cap = objects.LineCap.Round
    if len(keys_w) == 1: s.width.value = keys_w[0][1]
    else: anim_prop(s.width, keys_w)
    group.add_shape(s)
    return p, s

def build(P, kind='reveal', ground='cream'):
    """P: the placed icon geometry (fit(MASTER)). Returns a lottie Animation whose last frame is the static icon.
    ground: cream | amber | night."""
    T_ = TIMES[kind]; n = T_['n']
    an = objects.Animation(n, FPS); an.width = an.height = 1024; an.name = f'soloyolo pulled {kind} {ground}'
    bgA, bgB = dict(cream=CREAM, amber=AMBER, night=NIGHT)[ground]
    bub_c = BONE if ground == 'night' else INK
    g0, g1 = G_NIGHT if ground == 'night' else G_LIGHT
    # thread lines: cream at 35 % on the ink bubble (ink at 35 % on the bone bubble at night)
    muted, mop = (INK, 35) if ground == 'night' else (PAPER, 35)
    light = ground != 'night'
    py, h, g, xL, xR = P['py'], P['h'], P['g'], P['xL'], P['xR']
    r = h / 2
    fx0, fx1 = xL + r, xR - r                       # final stroke centre-line ends
    th = h * 0.42                                   # a text line's thickness inside the bubble
    cx, R = P['cx'], P['R']
    lx = cx - R * 0.58                              # thread lines: left-aligned inside the circle
    rows = [(py - 2 * h * 0.75, cx + R * 0.50), (py - h * 0.75, cx + R * 0.22)]
    s0 = (lx, cx + R * 0.36)                        # promise line, start (centre-line ends)
    s_a, s_b = T_['settle']

    # 0 background
    L = layer('background', n); gr = objects.Group(); gr.add_shape(objects.Rect(NVector(512, 512), NVector(1024, 1024)))
    gf = objects.GradientFill(); gf.colors = grad_colors([(0, bgA), (1, bgB)]); gf.start_point.value = NVector(0, 0); gf.end_point.value = NVector(0, 1024)
    gr.add_shape(gf); L.add_shape(gr); bg_layer = L

    # 1 bubble (+ thread lines), pops from its tail tip; hands over to the static bubble on the settle frame
    L = layer('bubble', n)
    tip = tail_tip(P)
    L.transform.anchor_point.value = NVector(*tip); L.transform.position.value = NVector(*tip)
    a, b = T_['pop']
    anim_prop(L.transform.scale, [(a, (85, 85), OUT), (b, (100, 100), LIN)], lambda v: NVector(*v))
    anim_prop(L.transform.opacity, [(a, 0, OUT), (a + 6, 100, HOLD), (s_b, 0, LIN)])
    gb = objects.Group(); gb.add_shape(objects.Path(bez_from_nodes(bubble_nodes(P, slit=False)))); gb.add_shape(objects.Fill(hexc(bub_c)))
    if kind == 'reveal':
        f0, f1 = T_['fall']
        for i, (y, xe) in enumerate(rows):
            gl = objects.Group(); d = i * 4
            _, st_ = stroke_line(gl, [(f0 + d, (lx, y, xe), INOUT), (f1 + d, (lx, y, lx + 1), LIN)], [(0, th)], ('solid', muted))
            st_.opacity.value = mop
            anim_prop(gl.transform.opacity, [(f0 + d + 6, 100, LIN), (f1 + d - 4, 0, LIN)])
            L.add_shape(gl)
    L.add_shape(gb)  # shapes listed first draw on top, so the bubble goes last
    bubble_layer = L

    # 1b the static bubble (real slit with filleted mouth), on from the settle frame: the end frame IS the icon
    L = layer('bubble-static', n); gs = objects.Group()
    gs.add_shape(objects.Path(bez_from_nodes(bubble_nodes(P)))); gs.add_shape(objects.Fill(hexc(bub_c)))
    anim_prop(L.transform.opacity, [(0, 0, HOLD), (s_b, 100, LIN)])
    L.add_shape(gs); static_layer = L

    # 2 halo: background-coloured, opens the slit around the line as it is pulled
    p0, p1 = T_['pull']
    over = 14  # the line overshoots by a hair and settles: it came free
    segk = [(p0, (s0[0], py, s0[1]), PULL), (p1, (fx0 + 4, py, fx1 + over), INOUT), (s_b, (fx0, py, fx1), LIN)]
    wk = [(p0, th, PULL), (p1, h, LIN)]
    L = layer('slit', n); gh = objects.Group()
    # on light grounds the slit opens as the paper ring (the static mark keeps it); at night it is the ground itself.
    # Either way it stays on at the end, where it coincides exactly with the static ring / slit.
    hp = ('solid', PAPER) if light else ('grad', [(0, bgA), (1, bgB)], [(0, (0, 0), (0, 1024), LIN)])
    stroke_line(gh, segk, [(p0, th, PULL), (p1, h + 2 * g, LIN)], hp)
    anim_prop(gh.transform.opacity, [(p0, 0, LIN), (p0 + 2, 100, HOLD)])
    L.add_shape(gh); halo_layer = L

    # 3 promise line, grey (as typed) then 4 the same line in the promise gradient on top
    ty0, ty1 = T_['type']
    segk_full = [(ty0, (s0[0], py, s0[0] + 1), OUT)] + [(ty1, (s0[0], py, s0[1]), LIN)] + segk
    L = layer('line-grey', n); gg = objects.Group()
    _, st_ = stroke_line(gg, segk_full, wk, ('solid', muted)); st_.opacity.value = mop
    w0, w1 = T_['warm']  # once the promise gradient is fully on top, retire the grey copy (no AA fringe)
    anim_prop(gg.transform.opacity, [(ty0, 0, LIN), (ty0 + 2, 100, LIN), (w1 + 2, 100, LIN), (w1 + 3, 0, LIN)])
    L.add_shape(gg); grey_layer = L
    L = layer('line-promise', n); gp = objects.Group()
    gk = [(ty0, (s0[0] - th / 2, py), (s0[1] + th / 2, py), LIN), (p0, (s0[0] - th / 2, py), (s0[1] + th / 2, py), PULL),
          (p1, (fx0 + 4 - r, py), (fx1 + over + r, py), INOUT), (s_b, (xL, py), (xR, py), LIN)]
    stroke_line(gp, segk_full, wk, ('grad', [(0, g0), (1, g1)], gk))
    anim_prop(gp.transform.opacity, [(w0, 0, INOUT), (w1, 100, LIN)])
    L.add_shape(gp); promise_layer = L

    for L in (promise_layer, grey_layer, halo_layer, static_layer, bubble_layer, bg_layer): an.add_layer(L)
    return an

def frame_png(an, f, size):
    buf = io.BytesIO(); export_svg(an, buf, f, pretty=False)
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=buf.getvalue(), output_width=size, output_height=size))).convert('RGB')

def gif(an, path, size=480, step=2, hold_ms=1000):
    frames = [frame_png(an, f, size) for f in range(0, int(an.out_point) + 1, step)]
    pat = [30, 30, 40] if step == 2 else [20]
    durs = [pat[i % len(pat)] for i in range(len(frames))]; durs[-1] = hold_ms
    pal = [fr.convert('P', palette=Image.ADAPTIVE, colors=255) for fr in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durs, loop=0, disposal=1, optimize=False)
    return frames

def save_json(an, path):
    with open(path, 'w') as fp: export_lottie(an, fp)
