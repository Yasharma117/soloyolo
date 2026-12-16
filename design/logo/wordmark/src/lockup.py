"""Lockup geometry for the soloyolo wordmark + icon. All ratios are in x-heights of the wordmark.

Rule (round 2, kept in round 3): match strokes, not heights. Round 3: the letter stroke is 0.17 x-height, and every
lockup uses the MASTER wordmark (wordmark.MASTER: mono, cup y, fixed spacing), so its width/height ratio is the same
in every lockup at every size. y_form='v' is ignored here (the V y is an alternate for standalone use only).
  - Horizontal, icon on its tile: tile = 2.0 x-height, gap 0.8 x-height, tile centred on the x-height middle.
    The letter stroke (0.16 x-height) is then 82/1024 of the tile, the same as an 80/1024 icon stroke.
  - Stacked, icon on its tile: tile = 3.4 x-height, gap 1.0 x-height, both centred on one vertical axis.
  - Without a tile (mark alone): scale the mark so ITS stroke equals the letter stroke, 0.17 x-height.
    Pass mark_stroke (the mark's stroke width in its 1024 drawing units) and mark_bbox (the mark's ink box in
    those units). Gaps (0.8 / 1.0 x-height) are then measured from the mark's ink, not its 1024 canvas.
  - Clear space: 1 x-height on every side. Minimum size: 8 px x-height (mono), 11 px (serif).
    The promise underline (underline=True) is for hero lockups only: x-height 24 px or more.

    import sys; sys.path.insert(0, '/home/user/logo2/wordmark/src'); import lockup
    body, w, h = lockup.horizontal('mono', 48, '#16150f', icon=my_icon)   # my_icon(x, y, size) -> svg markup
"""
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
from wordmark import wordmark, info, MASTER
import mono as _mono

LETTER_STROKE = _mono.SW / _mono.XH     # x-heights (mono): 0.17 in round 3
RULES = {
    'mono':  dict(h_tile=2.0, h_gap=0.8, s_tile=3.4, s_gap=1.0, clear=1.0),
    'serif': dict(h_tile=2.0, h_gap=0.8, s_tile=3.4, s_gap=1.0, clear=1.0),
}
DEFAULT_MARK_BBOX = (212, 212, 812, 812)   # a 600-unit mark centred on the 1024 square (the set standard)

def tile(x, y, size, fill='#e8a317', inner=None):
    r = size * 0.2237
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" rx="{r:.2f}" fill="{fill}"/>' + (inner or '')

def mark_size(xh_px, mark_stroke):
    """Size of the 1024 canvas, in px, that gives a tileless mark the letter stroke (0.16 x-height)."""
    return LETTER_STROKE * xh_px * 1024.0 / mark_stroke

def _icon_box(xh_px, ratio, mark_stroke, mark_bbox):
    """-> (canvas_size, ink_x0, ink_y0, ink_w, ink_h) in px, ink offsets relative to the canvas origin."""
    if mark_stroke:
        size = mark_size(xh_px, mark_stroke); k = size / 1024.0
        bx0, by0, bx1, by1 = mark_bbox or DEFAULT_MARK_BBOX
        return size, bx0 * k, by0 * k, (bx1 - bx0) * k, (by1 - by0) * k
    t = ratio * xh_px
    return t, 0.0, 0.0, t, t

_WARNED = [False]
def _kw(style, y_form, underline, underline_form=None):
    if style == 'mono' and y_form != 'cup' and not _WARNED[0]:
        print("lockup.py: y_form=%r ignored, lockups use the master wordmark (cup y)" % (y_form,)); _WARNED[0] = True
    kw = dict(y_form='cup') if style == 'mono' else {}
    if underline:
        kw['underline'] = underline
        if underline_form: kw['underline_form'] = underline_form
    return kw

def horizontal(style, xh_px, color, icon=None, tile_ratio=None, gap_ratio=None, y_form='cup',
               underline=False, mark_stroke=None, mark_bbox=None, underline_form=None):
    """Returns (markup, width, height) with the lockup's ink top-left at 0,0 (no clear space).
    icon: callable(x, y, size) -> markup drawing the 1024 art into that square; defaults to the placeholder tile.
    mark_stroke / mark_bbox: give these for a mark without its tile (see module docstring)."""
    R = RULES[style]
    size, ix, iy, iw, ih = _icon_box(xh_px, tile_ratio or R['h_tile'], mark_stroke, mark_bbox)
    gp = (gap_ratio or R['h_gap']) * xh_px
    kw = _kw(style, y_form, underline, underline_form)
    m = info(style, x_height_px=xh_px, **kw)
    g, w, h = wordmark(style, color, None, x_height_px=xh_px, **kw)
    # vertical: icon ink centred on the x-height middle (y = 0 here), then shift so the top ink is at 0
    ink_top = -ih / 2; word_top = -(m['ascender'] - m['x_height'] / 2)
    top = min(ink_top, word_top)
    cy = -top                                   # x-height middle, in output coords
    base = cy + m['baseline_offset']
    H = max(cy + ih / 2, base + m['descender'])
    ic = (icon or tile)(-ix, cy - ih / 2 - iy, size)
    body = ic + f'<g transform="translate({iw + gp:.2f} {base:.2f})">{g}</g>'
    return body, iw + gp + w, H

def stacked(style, xh_px, color, icon=None, tile_ratio=None, gap_ratio=None, y_form='cup',
            underline=False, mark_stroke=None, mark_bbox=None, underline_form=None):
    R = RULES[style]
    size, ix, iy, iw, ih = _icon_box(xh_px, tile_ratio or R['s_tile'], mark_stroke, mark_bbox)
    gp = (gap_ratio or R['s_gap']) * xh_px
    kw = _kw(style, y_form, underline, underline_form)
    m = info(style, x_height_px=xh_px, **kw)
    g, w, h = wordmark(style, color, None, x_height_px=xh_px, **kw)
    W = max(w, iw)
    ic = (icon or tile)((W - iw) / 2 - ix, -iy, size)
    base = ih + gp + m['ascender']
    body = ic + f'<g transform="translate({(W - w) / 2:.2f} {base:.2f})">{g}</g>'
    return body, W, base + m['descender']
