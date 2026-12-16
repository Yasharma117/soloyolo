"""Lottie builders for the Wink r3 reveal and splash, plus the CSS-animated reveal.svg.
Story: two o's open -> the right one closes vertically to a lid line (stroke stays 80, width stays) -> on the cut the
lid line IS the check lying flat: its two arms rotate up about the vertex and lengthen into the check -> the
underline draws in left to right. No frame shows the eye and the check together. End frame == static master."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit'); import kit  # noqa
from kit import T
from lottie import objects
from lottie.objects import easing
from lottie.nvector import NVector as V
import wink_mark as MK

FPS = 60
EO = easing.Bezier(V(0.22, 0.9), V(0.3, 1))      # ease-out (entrances, the check settling)
EI = easing.Bezier(V(0.55, 0), V(0.9, 0.4))      # ease-in (lid closing)
EF = easing.Bezier(V(0.45, 0), V(0.2, 1))        # the fold: eases in and lands softly, so it reads (r3)
LIN = easing.Linear(); HOLD = easing.Hold

def col(h): h = h.lstrip('#'); return objects.Color(*[int(h[i:i+2], 16) / 255 for i in (0, 2, 4)])

def choreo(g):
    """Shared geometry of the blink: right-eye centre, lid line, and the check's arms (flat and final)."""
    cx, cy, ry = g['ring']; rx = ry * MK.O_ASPECT
    p0, v, p2 = g['tick']
    xc = (min(p0[0], v[0], p2[0]) + max(p0[0], v[0], p2[0])) / 2     # right eye sits over the check's span
    Ls = math.hypot(p0[0] - v[0], p0[1] - v[1]); Ll = math.hypot(p2[0] - v[0], p2[1] - v[1])
    a = 2 * rx * Ls / (Ls + Ll); b = 2 * rx - a                        # the lid split at the same ratio as the arms
    return dict(rx=rx, ry=ry, ex=xc, ey=cy, v0=(xc - rx + a, cy), v1=v, Ls=Ls, Ll=Ll, a=a, b=b,
                rs0=180.0, rs1=math.degrees(math.atan2(p0[1] - v[1], p0[0] - v[0])) % 360,
                rl0=0.0, rl1=math.degrees(math.atan2(p2[1] - v[1], p2[0] - v[0])))

def stroke(c, w):
    s = objects.Stroke(col(c), w); s.line_cap = objects.LineCap.Round; s.line_join = objects.LineJoin.Round; return s

def kf(prop, pts, ease=EO):
    for i, (t, v) in enumerate(pts):
        vv = V(*v) if isinstance(v, (tuple, list)) else v
        prop.add_keyframe(t, vv, ease if i < len(pts) - 1 else LIN)

def visible(gr, on, off=None):
    gr.transform.opacity.add_keyframe(0, 0, HOLD()); gr.transform.opacity.add_keyframe(on, 100, HOLD())
    if off is not None: gr.transform.opacity.add_keyframe(off, 0, HOLD())

def build(tm, mode='cream', bg=True, g=None, size=1024, name='reveal'):
    g = g or MK.master(); p = MK.PAL[mode]; sw = g['sw']; op = tm['end']; c = choreo(g)
    an = objects.Animation(op, FPS); an.width = an.height = size; an.name = f'soloyolo wink {name}'
    lay = objects.ShapeLayer(); lay.name = 'mark'; an.add_layer(lay)
    root = objects.Group(); root.name = 'face'
    root.transform.anchor_point.value = V(512, 512); root.transform.position.value = V(size / 2, size / 2)
    root.transform.scale.value = V(100 * size / 1024, 100 * size / 1024)
    # mouth: the promise underline, drawn left to right
    segs = g['grin']; gg = objects.Group(); gg.name = 'grin'; bz = objects.Bezier()
    pts = [segs[0][0]] + [s[3] for s in segs]
    for i, q in enumerate(pts):
        tin = V(segs[i - 1][2][0] - q[0], segs[i - 1][2][1] - q[1]) if i > 0 else V(0, 0)
        tout = V(segs[i][1][0] - q[0], segs[i][1][1] - q[1]) if i < len(segs) else V(0, 0)
        bz.add_point(V(*q), tin, tout)
    gg.add_shape(objects.Path(bz)); tr = objects.Trim(); gg.add_shape(tr)
    kf(tr.end, [(tm['grin'][0], 0), (tm['grin'][1], 100)]); visible(gg, tm['grin'][0] + 1)
    a, b = p['grin']
    if a != b:
        gs = objects.GradientStroke(sw); gs.line_cap = objects.LineCap.Round; gs.line_join = objects.LineJoin.Round
        gs.start_point.value = V(pts[0][0] - sw / 2, 0); gs.end_point.value = V(pts[-1][0] + sw / 2, 0)
        gs.colors.set_stops([(0, col(a)), (1, col(b))]); gg.add_shape(gs)
    else: gg.add_shape(stroke(a, sw))
    # the check: two arms about the vertex. Flat on the lid line at the cut, then rotate up and lengthen.
    t0, t1 = tm['check']; arms = []
    for nm, L, r0, r1, l0 in (('short', c['Ls'], c['rs0'], c['rs1'], c['a']), ('long', c['Ll'], c['rl0'], c['rl1'], c['b'])):
        ag = objects.Group(); ag.name = 'check-' + nm; bz = objects.Bezier(); bz.add_point(V(0, 0)); bz.add_point(V(L, 0))
        ag.add_shape(objects.Path(bz)); trm = objects.Trim(); ag.add_shape(trm); ag.add_shape(stroke(p['eye'], sw))
        ag.transform.anchor_point.value = V(0, 0)
        kf(ag.transform.position, [(t0, c['v0']), (t1, c['v1'])], EF)
        kf(ag.transform.rotation, [(t0, r0), (t1, r1)], EF)
        kf(trm.end, [(t0, 100 * l0 / L), (t1, 100)], EF)
        visible(ag, t0 - 0.5); arms.append(ag)       # on from the cut frame in every player
    # right eye: opens, holds, closes vertically to the lid line (ellipse height -> 0, stroke unchanged), cut
    rg = objects.Group(); rg.name = 'eyeR'
    el = objects.Ellipse(V(c['ex'], c['ey']), V(2 * c['rx'], 2 * c['ry'])); rg.add_shape(el); rg.add_shape(stroke(p['eye'], sw))
    rg.transform.anchor_point.value = V(c['ex'], c['ey']); rg.transform.position.value = V(c['ex'], c['ey'])
    e0, e1 = tm['eyeR']; b0, b1 = tm['blink']
    kf(rg.transform.scale, [(e0, (0, 0)), (e1, (100, 100))])
    el.size.add_keyframe(b0, V(2 * c['rx'], 2 * c['ry']), EI); el.size.add_keyframe(b1, V(2 * c['rx'], 0), LIN)
    visible(rg, e0, t0 - 0.5)                    # off on the same cut: the eye and the check never share a frame
    # left eye: the o
    cx, cy, ry = g['ring']; lg_ = objects.Group(); lg_.name = 'eyeL'
    lg_.add_shape(objects.Ellipse(V(cx, cy), V(2 * ry * MK.O_ASPECT, 2 * ry))); lg_.add_shape(stroke(p['eye'], sw))
    lg_.transform.anchor_point.value = V(cx, cy); lg_.transform.position.value = V(cx, cy)
    l0, l1 = tm['eyeL']; kf(lg_.transform.scale, [(l0, (0, 0)), (l1, (100, 100))])
    for s in (lg_, rg, *arms, gg): root.add_shape(s)
    lay.add_shape(root)
    if bg and p['bg']:
        bl = objects.ShapeLayer(); bl.name = 'background'; an.add_layer(bl)
        bl.add_shape(objects.Rect(V(size / 2, size / 2), V(size, size)))
        a, b = p['bg']; gf = objects.GradientFill(); gf.start_point.value = V(0, 0); gf.end_point.value = V(0, size)
        gf.colors.set_stops([(0, col(a)), (1, col(b))]); bl.add_shape(gf)
    for l in an.layers: l.in_point = 0; l.out_point = op
    return an

# frames @60fps (r3). Eyes open by 22; 6 f (100 ms) hold; blink 6 f (100 ms) ease-in; the fold 15 f (250 ms),
# ease-in-out so the line visibly turns into the check; the underline draws 36 f (600 ms) from mid-fold.
REVEAL = dict(eyeL=(0, 18), eyeR=(4, 22), blink=(28, 34), check=(34, 49), grin=(44, 80), end=96)    # 1.60 s
SPLASH = dict(eyeL=(0, 10), eyeR=(2, 12), blink=(14, 18), check=(18, 31), grin=(26, 46), end=54)   # 0.90 s

def css_svg(mode='cream', g=None, tm=REVEAL, cycle=3.0):
    """Self-contained CSS-animated SVG, loops. Base styles are the final frame, so reduced motion (and renderers
    without CSS animation) show the static icon. The lid closes by scaleY on the ring (CSS cannot animate an
    ellipse's ry everywhere), cut where the flattened ring is as tall as the lid line (sw / (2 ry + sw))."""
    g = g or MK.master(); c = choreo(g); p = MK.PAL[mode]; sw = g['sw']
    defs, eyes, grin = MK.parts(mode, g, pfx='r', cls=True)
    bd, bgr = MK.bg_svg(mode, pfx='r')
    eyeL = eyes[:eyes.index('<path')]
    Lg = MK.seg_len(g['grin'])
    pc = lambda f: f'{100 * f / FPS / cycle:.2f}%'
    t0, t1 = tm['check']; b0, b1 = tm['blink']; e0, e1 = tm['eyeR']; sq = sw / (2 * c['ry'] + sw)
    vx, vy = c['v1']; dx, dy = c['v0'][0] - vx, c['v0'][1] - vy
    arm = lambda cls, L, r1: (f'<g class="{cls}" transform="translate({vx:.2f} {vy:.2f}) rotate({r1:.2f})"><path class="{cls}-p" d="M0 0 L{L:.2f} 0" '
                          f'fill="none" stroke="{p["eye"]}" stroke-width="{sw}" stroke-linecap="round"/></g>')
    eyeR = (f'<ellipse class="eyeR" cx="{c["ex"]:.2f}" cy="{c["ey"]:.2f}" rx="{c["rx"]:.2f}" ry="{c["ry"]:.2f}" fill="none" '
            f'stroke="{p["eye"]}" stroke-width="{sw}"/>')
    def armcss(cls, L, r0, r1, l0):
        return (f".{cls}-p{{stroke-dasharray:{L:.1f} {2*L:.1f}}}"
                f"@keyframes {cls}{{0%,{pc(t0)}{{opacity:0;transform:translate({vx+dx:.2f}px,{vy+dy:.2f}px) rotate({r0:.2f}deg)}}"
                f"{pc(t0+.01)}{{opacity:1;transform:translate({vx+dx:.2f}px,{vy+dy:.2f}px) rotate({r0:.2f}deg)}}"
                f"{pc(t1)},100%{{opacity:1;transform:translate({vx:.2f}px,{vy:.2f}px) rotate({r1:.2f}deg)}}}}"
                f"@keyframes {cls}-p{{0%,{pc(t0)}{{stroke-dashoffset:{L-l0:.1f}}}{pc(t1)},100%{{stroke-dashoffset:0}}}}"
                f".{cls}{{animation:{cls} {cycle}s cubic-bezier(.45,0,.2,1) infinite}}"
                f".{cls}-p{{animation:{cls}-p {cycle}s cubic-bezier(.45,0,.2,1) infinite}}")
    css = f"""
.eyeL,.eyeR{{transform-box:fill-box;transform-origin:center}}
.eyeR{{opacity:0}}
.grin{{stroke-dasharray:{Lg:.1f} {2*Lg:.1f}}}
@keyframes eyeL{{0%{{transform:scale(0)}}{pc(tm['eyeL'][1])},100%{{transform:scale(1)}}}}
@keyframes eyeR{{0%,{pc(e0)}{{transform:scale(0);opacity:1}}{pc(e1)},{pc(b0)}{{transform:scale(1);opacity:1;animation-timing-function:cubic-bezier(.55,0,.9,.4)}}{pc(b1)}{{transform:scale(1,{sq:.3f});opacity:1}}{pc(b1+.01)},100%{{opacity:0;transform:scale(1,{sq:.3f})}}}}
@keyframes grin{{0%,{pc(tm['grin'][0])}{{stroke-dashoffset:{Lg:.1f};opacity:0}}{pc(tm['grin'][0]+.5)}{{opacity:1}}{pc(tm['grin'][1])},100%{{stroke-dashoffset:0}}}}
.eyeL{{animation:eyeL {cycle}s cubic-bezier(.22,.9,.3,1) infinite}}
.eyeR{{animation:eyeR {cycle}s cubic-bezier(.22,.9,.3,1) infinite}}
.grin{{animation:grin {cycle}s cubic-bezier(.22,.9,.3,1) infinite}}
{armcss('ck-s', c['Ls'], c['rs0'], c['rs1'], c['a'])}
{armcss('ck-l', c['Ll'], c['rl0'], c['rl1'], c['b'])}
@media (prefers-reduced-motion:reduce){{.eyeL,.eyeR,.grin,.ck-s,.ck-l,.ck-s-p,.ck-l-p{{animation:none}}}}
"""
    body = bgr + eyeL + eyeR + arm('ck-s', c['Ls'], c['rs1']) + arm('ck-l', c['Ll'], c['rl1']) + grin
    return MK.wrap(f'<style>{css}</style>' + body, defs + bd)
