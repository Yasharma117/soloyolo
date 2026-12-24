"""One loop (round 2): the mark. One thread goes once round a true circle (the 'o' of solo/yolo), crosses
cleanly OVER its own way in (knot gap 0.4 stroke, measured both sides), and leaves on a straight tangent that
throws the sun. Small sizes use the open cut: same drawing without the crossing. 1024 grid throughout.
Round-1 code is kept in r1/src-r1."""
import sys, math
sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, '/home/user/logo2/concepts/loop/src')
import numpy as np
from kit import T, lg, lgu, W, C
import loop2
from loop2 import piece_d

INK = T['paper900']; BONE = '#f6f4ef'
CREAM = ('#f6f4ef', '#ebe4d6')        # set decision r2: cream is paper50 -> #ebe4d6 (not creamA/B)
GROUNDS = {'amber': (T['amber200'], T['amber400']), 'cream': CREAM,
           'night': (T['night100'], T['night0']), 'black': ('#000000', '#000000')}
# colourways (round 3 set rule): the sun is SOLID, tangerine on light grounds, sun yellow on night.
# Tinted: the thread is the hero (255), the sun is secondary (160).
PAL = {
  'light-amber': dict(bg='amber', thread=INK, sun=T['tangerine']),
  'light-cream': dict(bg='cream', thread=INK, sun=T['tangerine']),
  'dark':        dict(bg='night', thread=BONE, sun=T['sun']),
  'tinted':      dict(bg='black', thread='#ffffff', sun='#a0a0a0'),
}
DEFAULT_LIGHT = 'light-amber'

# round 3: the exit is a bow (an arc turning 18 deg upward, so it leaves its chord by 9 deg at each end) instead
# of a straight handle; the sun is lifted 30 px off the tip's tangent and sits a 0.31-stroke moat from the tip.
BASE = dict(phi=40, rot=-66, climb=-40, bend=0.5, past=0.05, bow=-18, bow_len=0.65, tail=0.0, lift=30,
            r=74, sun_gap=26, box=660, sw=84)
SPEC = {
  'master': dict(BASE, stub=76, gap=40),                      # >= 58 px: the knot, gap 40 px both sides
  'small':  dict(BASE, stub=88, gap=52, sw=92),               # 40 px: the knot kept, stroke 3.6 px, gap 2.0 px
  'micro':  dict(BASE, stub=96, gap=60, sw=92),               # 29 px: same, stroke 2.6 px, gap 1.7 px
}
SIZE_CUT = lambda px: 'master' if px >= 58 else ('small' if px >= 34 else 'micro')

def geometry(kind='master', fit_r=None):
    g = loop2.mark(**SPEC[kind]); g['kind'] = kind
    if fit_r is not None:     # scale everything (stroke too) so the furthest ink sits at fit_r from the centre
        V = g['Q'][g['S'] >= g['s_start']]
        d = max(np.max(np.hypot(*(V-C).T))+g['sw']/2, np.hypot(*(g['c']-C))+g['r'])
        f = fit_r/d
        g = dict(g); g['Q'] = (g['Q']-C)*f+C; g['S'] = g['S']*f; g['c'] = (g['c']-C)*f+C
        g['sw'] *= f; g['r'] *= f; g['s_start'] *= f; g['L'] *= f
        g['pieces'] = [(a*f, b*f, cp) for a, b, cp in g['pieces']]
        g['s_cross'] = tuple(x*f for x in g['s_cross'])
    return g

def defs_for(mode, g, pre=''):
    pal = PAL[mode]; a, b = GROUNDS[pal['bg']]; d = lg(pre+'bg', a, b, 0, 0, 0, 1)
    if isinstance(pal['sun'], tuple):
        c, r = g['c'], g['r']
        d += lgu(pre+'sun', pal['sun'][0], pal['sun'][1], c[0]-r*.7071, c[1]-r*.7071, c[0]+r*.7071, c[1]+r*.7071)
    return d

def thread_svg(g, col, cls=''):
    out = ''
    for n, (s0, s1, cap) in enumerate(g['pieces']):
        if s1-s0 < 0.5:
            continue
        c = f' class="{cls}{n}"' if cls else ''
        out += (f'<path{c} d="{piece_d(g, s0, s1)}" fill="none" stroke="{col}" stroke-width="{g["sw"]:.1f}" '
                f'stroke-linecap="{cap}" stroke-linejoin="round"/>')
    return out

def sun_fill(mode, pre):
    s = PAL[mode]['sun']; return f'url(#{pre}sun)' if isinstance(s, tuple) else s

def dot_svg(g, fill, cls=''):
    c = f' class="{cls}"' if cls else ''
    return f'<circle{c} cx="{g["c"][0]:.1f}" cy="{g["c"][1]:.1f}" r="{g["r"]:.1f}" fill="{fill}"/>'

def svg_doc(body, defs='', size=W, vb=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" width="{size}" height="{size}">'
            f'<defs>{defs}</defs>{body}</svg>')

def inner(mode, g, ground=True, parts=('thread', 'sun'), mono=None, pre=''):
    body = ''
    if ground: body += f'<rect width="{W}" height="{W}" fill="url(#{pre}bg)"/>'
    if 'thread' in parts: body += thread_svg(g, mono or PAL[mode]['thread'])
    if 'sun' in parts: body += dot_svg(g, mono or sun_fill(mode, pre))
    return defs_for(mode, g, pre), body

def art(mode=DEFAULT_LIGHT, kind='master', ground=True, parts=('thread', 'sun'), g=None, mono=None, pre=None):
    g = g or geometry(kind); pre = pre if pre is not None else f'{mode}-{g["kind"]}-'.replace('light-', 'l')
    d, b = inner(mode, g, ground, parts, mono, pre)
    return svg_doc(b, d)

def tile_icon(mode, g, pre):
    """For lockups: callable(x, y, size) -> the icon as a nested, corner-clipped svg."""
    d, b = inner(mode, g, True, pre=pre)
    def f(x, y, size):
        r = 1024*0.2237
        return (f'<svg x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" viewBox="0 0 1024 1024">'
                f'<defs>{d}<clipPath id="{pre}clip"><rect width="1024" height="1024" rx="{r:.1f}"/></clipPath></defs>'
                f'<g clip-path="url(#{pre}clip)">{b}</g></svg>')
    return f
