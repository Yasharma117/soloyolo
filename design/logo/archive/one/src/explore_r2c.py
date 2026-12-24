"""Round-2 explorations, pass 3: the message-lines family. The sun lifts clear of its underline (a word and its
underline, not an egg on a stand), and the underline sits on a text line so the block reads as a sentence."""
import sys, os; sys.path.insert(0, '/home/user/logo2/kit'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from r2 import place, icon, STY
from explore_r2 import sheet, stats
U = 1/200   # ~1 px at the 600 extent, in lattice units (k ~ 200 px per unit)
T_ = .22    # dash thickness

def sun_over(x, line_y, r, gap=44):  # sun centre above a line at line_y, clear gap in px
    return ('orb', x, line_y - (40+gap)*U - r, r)

def d2f():  # d2 fixed: paragraph, sun clear of its underline
    return [('dash', 0, 0, .7, T_), ('dash', 1.0, 0, 1.45, T_), ('dash', 0, .72, .45, T_), ('dash', 0, 1.44, .9, T_),
            sun_over(2.15, 1.44, .86), ('line', 1.6, 1.44, 2.7, 0)]
def d4():  # sentence: the underline continues line 3 after a word, the sun above the underlined part
    return [('dash', 0, 0, .8, T_), ('dash', 1.08, 0, 1.6, T_), ('dash', 0, .72, 1.1, T_), ('dash', 0, 1.44, .5, T_),
            sun_over(1.75, 1.44, .78), ('line', 1.2, 1.44, 2.3, 0)]
def d5():  # as d4, the text block short (two lines + the underlined line), sun bigger
    return [('dash', 0, 0, .55, T_), ('dash', .83, 0, 1.15, T_), ('dash', 0, .72, .75, T_), ('dash', 0, 1.44, .35, T_),
            sun_over(1.62, 1.44, .9), ('line', 1.05, 1.44, 2.2, 0)]
def d6():  # sun in the text flow, lines on both sides (left text, the sun, right text continues on line 1)
    return [('dash', 0, 0, .6, T_), ('dash', 2.55, .0, 2.95, T_), ('dash', 0, .72, .4, T_), ('dash', 0, 1.44, .65, T_),
            sun_over(1.72, 1.44, .78), ('line', 1.12, 1.44, 2.32, 0)]
V = [('d2f', 'paragraph, sun lifted', d2f), ('d4', 'sentence, underline on line 3', d4),
     ('d5', 'short text, bigger sun', d5), ('d6', 'text both sides', d6)]
if __name__ == '__main__':
    STY['amber']['orb'] = ((0, T['sun']), (.45, T['tangerine']), (1, T['tangerine']))
    items = [(k, l, place(f())) for k, l, f in V]
    sheet(items, 'r2-3')
    for k, l, mm in items: print(k, stats(mm))
