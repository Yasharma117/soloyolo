"""Round-2 explorations, pass 5: back to dots (lines + a sun read as a sunset or haze). 2x3 messages, the sun
taking the right column's top two cells, its underline sitting on the bottom row, clear of the sun."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from r2 import place, icon, STY
from explore_r2 import sheet, stats

def b3(pitch=.78, dr=.14, r=1.0, g=.3, ugap=44, k=180, under=1.0, cols=2, dy=0):
    U = 1/k; m = [('dot', c*pitch, rr*pitch, dr) for rr in range(3) for c in range(cols)]
    sx = (cols-1)*pitch + dr + g + r; ly = 2*pitch
    sy = ly - (40+ugap)*U - r + dy; hw = r*under - 40*U
    return m + [('orb', sx, sy, r), ('line', sx-hw, ly, sx+hw, 0)]
V = [('b3', '2x3, sun clear of its line', lambda: b3()),
     ('b3w', 'wider underline', lambda: b3(under=1.12)),
     ('b3d', 'bigger dots', lambda: b3(dr=.17, pitch=.82)),
     ('b3s', 'shorter underline', lambda: b3(under=.8, ugap=40))]
if __name__ == '__main__':
    STY['amber']['orb'] = ((0, T['sun']), (.45, T['tangerine']), (1, T['tangerine']))
    items = [(k, l, place(f())) for k, l, f in V]
    sheet(items, 'r2-5')
    for k, l, mm in items:
        o = [e for e in mm if e[0] == 'orb'][0]; print(k, stats(mm), 'orb diam', round(2*o[3]), [e for e in mm if e[0]=='dot'][0])
