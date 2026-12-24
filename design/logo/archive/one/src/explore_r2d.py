"""Round-2 explorations, pass 4: the sun inline in a short text block (d6), grown to hero size."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from r2 import place, icon, STY
from explore_r2 import sheet, stats
U = 1/190

def inline(r=.95, pitch=.76, t=.24, left=(.62, .38, .72), right=(.4, None, None), gap=48, ugap=44, under=1.0):
    """Text lines at y = 0, pitch, 2*pitch. Left words end at left[i]; the sun sits after them, clear by `gap` px;
    right words (if any) follow the sun on lines 0/1. The underline sits on line 3 under the sun, `under` x its width."""
    xl = max(left) ; sx = xl + gap*U + r
    ly = 2*pitch; sy = ly - (40+ugap)*U - r
    m = [('dash', 0, i*pitch, L, t) for i, L in enumerate(left)]
    for i, L in enumerate(right):
        if L: x0 = sx + r + gap*U; m.append(('dash', x0, i*pitch, x0+L, t))
    hw = r*under - 40*U
    m += [('orb', sx, sy, r), ('line', sx-hw, ly, sx+hw, 0)]
    return m

V = [('d7', 'inline sun r.95', lambda: inline()),
     ('d8', 'inline, underline under the sun only', lambda: inline(left=(.62, .38, .5), right=(.45, .25, None))),
     ('d9', 'inline, no right words', lambda: inline(r=1.0, left=(.7, .42, .62), right=(None, None, None))),
     ('d10', 'inline, 2 lines left + 1 right', lambda: inline(r=.9, left=(.55, .35, .55), right=(.42, None, None), under=1.1))]
if __name__ == '__main__':
    STY['amber']['orb'] = ((0, T['sun']), (.45, T['tangerine']), (1, T['tangerine']))
    items = [(k, l, place(f())) for k, l, f in V]
    sheet(items, 'r2-4')
    for k, l, mm in items:
        o = [e for e in mm if e[0] == 'orb'][0]; print(k, stats(mm), 'orb diam', round(2*o[3]))
