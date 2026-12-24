"""One loop (round 3): motion. The pen follows the path in the order it is drawn, as one continuous thread:
the stub (way in) first, then round the o, then over the knot and up the bowed exit; then the tip throws the
sun, which lands with a 4 % overshoot. Until the over-strand has covered the crossing, the thread is drawn as ONE
uncut path with round caps (no seams, no gap, a round leading end). At that frame the drawing path hands over to
the static square-cut pieces, so the knot gap opens exactly as the thread passes over it. End frame = the static
mark."""
import sys, io, math
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, '/home/user/logo2/concepts/loop/src')
import numpy as np, cairosvg
from PIL import Image
import kit
from kit import T, W, C
from lottie import objects as lo
from lottie.nvector import NVector
from lottie.exporters.core import export_lottie
from lottie.exporters.svg import export_svg
from loop2 import at, tangent
from mark import PAL, GROUNDS, piece_d, defs_for, svg_doc, sun_fill

def hermite(keys, end_slope=0.0, start_scale=0.6):
    """Monotone cubic through (t, v) keys (Fritsch-Carlson), ease-out to a stop at the last key."""
    t = np.array([k[0] for k in keys], float); v = np.array([k[1] for k in keys], float)
    h = np.diff(t); m = np.diff(v)/h; d = np.zeros(len(t))
    d[0] = m[0]*start_scale; d[-1] = end_slope
    for i in range(1, len(t)-1):
        d[i] = 0 if m[i-1]*m[i] <= 0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/m[i-1]+(h[i]+2*h[i-1])/m[i])
    def f(x):
        if x <= t[0]: return v[0]
        if x >= t[-1]: return v[-1]
        i = int(np.searchsorted(t, x)-1); u = (x-t[i])/h[i]
        h00 = 2*u**3-3*u**2+1; h10 = u**3-2*u**2+u; h01 = -2*u**3+3*u**2; h11 = u**3-u**2
        return h00*v[i]+h10*h[i]*d[i]+h01*v[i+1]+h11*h[i]*d[i+1]
    return f

def back_out(u, s):
    u = min(max(u, 0), 1)-1; return 1+u*u*((s+1)*u+s)
def _s_for_peak(peak):
    lo_, hi = 0.0, 3.0
    for _ in range(60):
        m = (lo_+hi)/2; pk = max(back_out(x/400, m) for x in range(401))
        lo_, hi = (m, hi) if pk < peak else (lo_, m)
    return (lo_+hi)/2
S_OVER = _s_for_peak(1.04)                    # the sun's scale peaks at 1.04
def ease_out(u): u = min(max(u, 0), 1); return 1-(1-u)**3

# frames at 60 fps. d0: pen down; tail: the stub is drawn up to the far side of the knot gap (0.3 s);
# ring: round the o to the tangent point before the knot (0.9 s); tip: over the knot and up the bow (1.2 s);
# s0..s1: the sun's flight; n: last frame (the static mark).
TIMING = {
  'reveal': dict(n=106, d0=1, tail=18, ring=54, tip=72, s0=71, s1=95),
  'splash': dict(n=50, d0=0, tail=8, ring=25, tip=34, s0=33, s1=47),
}

def keypoints(g):
    p = g['p']; sP1, sP2 = g['s_cross']; t = g['R']*math.tan(math.radians(p['phi']))
    a = g['pieces'][1][1]; b = g['pieces'][2][0]
    return dict(sT2=sP2-t, sP2=sP2, a=a, b=b, s0=g['s_start'], L=g['L'])

def fronts(g, kind):
    """One pen front F(frame) along the arc length, keyed on the path's own milestones."""
    k = keypoints(g); tm = TIMING[kind]
    F = hermite([(tm['d0'], k['s0']), (tm['tail'], k['b']), (tm['ring'], k['sT2']), (tm['tip'], k['L'])],
                start_scale=1.0)
    f_cover = next(f/4 for f in range(4*tm['d0'], 4*tm['tip']+1) if F(f/4) >= k['sP2']+g['sw'])
    k.update(f_cover=f_cover)
    return F, k

def state(g, kind, f):
    """-> per piece (start, end) in 0..1, bridge end 0..1 (or None when gone), pen head (pos or None),
    sun centre, sun scale."""
    F, k = fronts(g, kind); tm = TIMING[kind]
    fr = F(f) if f > tm['d0'] else None
    drawing = fr is not None and f < k['f_cover']
    win = []
    for s0, s1, cap in g['pieces']:
        en = 0.0 if (fr is None or drawing) else min(max((fr-s0)/(s1-s0), 0), 1)
        win.append((0.0, en))
    draft = (fr-k['s0'])/(k['L']-k['s0']) if drawing else None      # the uncut drawing path, 0..1
    bridge, head = draft, None
    Q, S = g['Q'], g['S']; tip = Q[-1]
    u = (f-tm['s0'])/(tm['s1']-tm['s0'])
    if u <= 0: pos, sc = tip, 0.0
    elif u >= 1: pos, sc = g['c'], 1.0
    else:
        e = ease_out(min(u*1.25, 1))             # flight lands at 80 % of the window, the scale settles after
        pos = tip+(g['c']-tip)*e; sc = max(0.3, back_out(u, S_OVER))
    return win, bridge, head, pos, sc

def _rgb(h):
    h = h.lstrip('#'); return lo.Color(*(int(h[i:i+2], 16)/255 for i in (0, 2, 4)))

def _bez(g, s0, s1):
    n = max(2, int((s1-s0)/24)+1); ss = np.linspace(s0, s1, n+1); Q, S = g['Q'], g['S']
    b = lo.Bezier(); seg = (s1-s0)/n
    for s in ss:
        q = at(Q, S, s); t = tangent(Q, S, s)*seg/3
        b.add_point(NVector(float(q[0]), float(q[1])), NVector(float(-t[0]), float(-t[1])), NVector(float(t[0]), float(t[1])))
    return b

def lottie(g, kind='reveal', mode='light-amber', ground=True):
    tm = TIMING[kind]; n = tm['n']; pal = PAL[mode]; F, k = fronts(g, kind)
    an = lo.Animation(n, 60); an.width = W; an.height = W; an.name = f'soloyolo one loop {kind} {mode}'
    def dot_group(name, r, col):
        gr = lo.Group(); gr.name = name
        el = lo.Ellipse(); el.position.value = NVector(0, 0); el.size.value = NVector(2*r, 2*r); gr.add_shape(el)
        gr.add_shape(lo.Fill(_rgb(col))); return gr
    sl = lo.ShapeLayer(); sl.name = 'sun'; an.add_layer(sl)
    sun = dot_group('sun', g['r'], pal['sun']); sl.add_shape(sun)
    tl = lo.ShapeLayer(); tl.name = 'thread'; an.add_layer(tl)
    def strand(name, s0, s1, cap):
        gr = lo.Group(); gr.name = name
        gr.add_shape(lo.Path(_bez(g, s0, s1))); tr = lo.Trim(); gr.add_shape(tr)
        st = lo.Stroke(_rgb(pal['thread']), g['sw']); st.line_join = lo.LineJoin.Round
        st.line_cap = lo.LineCap.Round if cap == 'round' else lo.LineCap.Butt
        gr.add_shape(st); tl.add_shape(gr); return gr, tr
    groups = [strand(f'strand {i}', s0, s1, cap) for i, (s0, s1, cap) in enumerate(g['pieces'])]
    bridge = strand('drawing path (uncut, until the knot is covered)', k['s0'], k['L'], 'round')
    if ground:
        a, b = GROUNDS[pal['bg']]
        bl = lo.ShapeLayer(); bl.name = 'ground'; an.add_layer(bl)
        bg = lo.Group(); rc = lo.Rect(); rc.position.value = NVector(C, C); rc.size.value = NVector(W, W)
        bg.add_shape(rc); gf = lo.GradientFill(); gf.start_point.value = NVector(C, 0); gf.end_point.value = NVector(C, W)
        gf.colors.set_stops([(0, _rgb(a)), (1, _rgb(b))]); bg.add_shape(gf); bl.add_shape(bg)
    for f in range(n+1):          # baked per-frame keys, so every player shows the same curve
        win, br, hd, pos, sc = state(g, kind, f)
        for (gr, tr), (st, en) in zip(groups, win):
            tr.start.add_keyframe(f, st*100); tr.end.add_keyframe(f, en*100)
            gr.transform.opacity.add_keyframe(f, 100 if en-st > 0.002 else 0)
        gr, tr = bridge
        tr.start.add_keyframe(f, 0); tr.end.add_keyframe(f, (br or 0)*100)
        gr.transform.opacity.add_keyframe(f, 100 if br and br > 0.002 else 0)
        sun.transform.position.add_keyframe(f, NVector(float(pos[0]), float(pos[1])))
        sun.transform.scale.add_keyframe(f, NVector(sc*100, sc*100))
        sun.transform.opacity.add_keyframe(f, 100 if sc > 0 else 0)
    for l in an.layers: l.in_point = 0; l.out_point = n
    return an

def save_lottie(an, path):
    with open(path, 'w') as fp: export_lottie(an, fp)

def frame_png(an, f, size):
    buf = io.BytesIO(); export_svg(an, buf, f, pretty=False)
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=buf.getvalue(), output_width=size, output_height=size))).convert('RGBA')

def gif_from_lottie(an, path, size=480, step=2, hold_ms=1000):
    n = int(an.out_point); idx = list(range(0, n, step))+[n-1]; frames = []
    for f in idx:
        frames.append(frame_png(an, f, size).convert('RGB').convert('P', palette=Image.ADAPTIVE, colors=255))
    dur = [round(1000/60*step)]*(len(frames)-1)+[hold_ms]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=dur, loop=0, optimize=False, disposal=1)
    return idx

def css_svg(g, kind='reveal', mode='light-amber', hold_s=1.2):
    """Self-contained CSS-animated SVG; the static markup is the final frame (reduced motion shows it)."""
    tm = TIMING[kind]; n = tm['n']; cyc = n/60+hold_s; pre = 'ol_'; F, k = fronts(g, kind)
    defs = defs_for(mode, g, pre); pal = PAL[mode]; col = pal['thread']; sw = g['sw']
    body = f'<rect width="{W}" height="{W}" fill="url(#{pre}bg)"/>'
    for i, (s0, s1, cap) in enumerate(g['pieces']):
        body += (f'<path class="s{i}" pathLength="1" d="{piece_d(g, s0, s1)}" fill="none" stroke="{col}" '
                 f'stroke-width="{sw:.1f}" stroke-linecap="{cap}" stroke-linejoin="round"/>')
    body += (f'<path class="br" pathLength="1" d="{piece_d(g, k["s0"], k["L"])}" fill="none" stroke="{col}" '
             f'stroke-width="{sw:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="0"/>')
    cx, cy = g['c']
    body += f'<circle class="sun" cx="{cx:.1f}" cy="{cy:.1f}" r="{g["r"]:.1f}" fill="{sun_fill(mode, pre)}"/>'
    ks = {f's{i}': [] for i in range(len(g['pieces']))}; ks.update(br=[], sun=[])
    for f in range(0, n+1):
        win, br, hd, pos, sc = state(g, kind, f); pct = f/60/cyc*100
        for i, (st, en) in enumerate(win):
            w = max(en-st, 0)
            ks[f's{i}'].append(f'{pct:.2f}%{{stroke-dasharray:{w:.4f} 2;stroke-dashoffset:{-st:.4f};opacity:{1 if w > 0.002 else 0}}}')
        b_ = br or 0
        ks['br'].append(f'{pct:.2f}%{{stroke-dasharray:{b_:.4f} 2;opacity:{1 if b_ > 0.002 else 0}}}')
        ks['sun'].append(f'{pct:.2f}%{{transform:translate({pos[0]-cx:.1f}px,{pos[1]-cy:.1f}px) scale({sc:.3f});opacity:{1 if sc > 0 else 0}}}')
    end = {'br': 'stroke-dasharray:0 2;opacity:0',
           'sun': 'transform:translate(0px,0px) scale(1);opacity:1'}
    for key in ks:
        ks[key].append('100%{' + end.get(key, 'stroke-dasharray:1 2;stroke-dashoffset:0;opacity:1') + '}')
    css = (f'.sun{{transform-origin:{cx:.1f}px {cy:.1f}px}}@media (prefers-reduced-motion:no-preference){{'
           + ''.join(f'@keyframes k{key}{{{"".join(v)}}}' for key, v in ks.items())
           + ''.join(f'.{key}{{animation:k{key} {cyc:.2f}s linear infinite}}' for key in ks) + '}')
    return svg_doc(f'<style>{css}</style>'+body, defs)
