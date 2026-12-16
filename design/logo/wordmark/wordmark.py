"""soloyolo wordmark, always lowercase.

    import sys; sys.path.insert(0, '/home/user/logo2/wordmark'); from wordmark import wordmark, info
    g, w, h = wordmark('mono', '#16150f', 72)        # or 'serif'
    svg = f'<g transform="translate({x} {baseline_y})">{g}</g>'

Coordinates of the returned group: x=0 at the left edge of the ink, baseline at y=0 (y grows down, so the
letters sit at negative y and the y descender at positive y). width_px is the ink width, height_px the full
ink height (top of the l to the bottom of the y).

Size: cap_height_px is the height of the l above the baseline (the word has no capitals; the l is its tallest
letter). Pass x_height_px instead if you size by x-height. info() gives every vertical metric in px, including
baseline_offset: to centre the x-height on an icon whose centre is at cy, put the baseline at cy + baseline_offset.

Round 3: ONE MASTER. The default call (mono, cup y, no underline) gives the same outline at every size, so
width/height = MASTER['ratio'] everywhere (info()['ratio']). Size-dependent spacing is now opt-in (optical=True, for
UI text under a 24 px x-height); lockup.py always uses the master. y_form='v' still works but is an alternate, not
the master. underline=True gives the hero variant, whose ratio is MASTER['ratio_underline'].

Paths are outlined (filled), no strokes or fonts needed. Mono is drawn in mono.py (src/); serif is Newsreader
(SIL OFL 1.1, opsz 36, wght 500) outlined with fontTools into src/serif_glyphs.json.
"""
import os, sys, re, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'src'))

# ---------------------------------------------------------------- mono (direction A)
import mono as _mono
from geom import to_d as _to_d, transform as _tf, bbox as _bbox, line

_MONO = {}
def _mono_units(y_form, track=0.0):
    """track: extra space between letters, in x-heights (see _track)."""
    key = (y_form, round(track, 4))
    if key not in _MONO:
        word = 'soloyolo' if y_form == 'v' else 'soloYolo'
        placed, _ = _mono.layout(word, tracking=track * _mono.XH)
        chains = []; spans = []; yi = None
        for ch, dx, g in placed:
            fl = [_tf(f, 1, dx, 0) for f in g['fill']]
            if ch in 'yY': yi = len(chains)
            chains += fl; spans.append((ch, _bbox(fl)))
        x0, y0, x1, y1 = _bbox(chains)
        chains = [_tf(c, 1, -x0, 0) for c in chains]
        spans = [(ch, (b[0] - x0, b[1], b[2] - x0, b[3])) for ch, b in spans]
        _MONO[key] = dict(chains=chains, width=x1 - x0, top=y0, bottom=y1, spans=spans, x0=x0, y_fill_index=yi,
                          xh=_mono.XH, asc=_mono.ASC, desc=_mono.DESC)
    return _MONO[key]

# ---------------------------------------------------------------- spacing
# Master: one fixed letter space at every size (TRACK_MASTER, in x-heights, on top of mono.GAP / SERIF_PAIR), so every
# export has the same proportions. optical=True opts into size-dependent spacing for small UI text: +0.03 x-height at
# an x-height of 11 px or less, back to the master at 24 px, linear in between.
TRACK_MASTER = -0.02
TRACK_SMALL, TRACK_LARGE = 0.03, TRACK_MASTER
def _track(style, x_height_px, optical=False):
    if not optical: return TRACK_MASTER
    lo, hi = 11.0, 24.0
    if x_height_px <= lo: return TRACK_SMALL
    if x_height_px >= hi: return TRACK_LARGE
    u = (x_height_px - lo) / (hi - lo)
    return TRACK_SMALL + (TRACK_LARGE - TRACK_SMALL) * u

# ---------------------------------------------------------------- serif (direction B)
_SER = json.load(open(os.path.join(HERE, 'src', 'serif_glyphs.json')))
SERIF_XH = 912.0  # flat x-height of Newsreader opsz36 w500 (top of the y arms); round letters overshoot to 934
# Spacing, in font units (upm 2000). Tracking is applied between every pair; PAIR adds optical corrections on top
# of the font's own GPOS kerning (oy -50, yo -51). Tuned by eye at 64-240 px x-height.
SERIF_TRACK = -34.0
SERIF_PAIR = {'so': 6 - 55, 'ol': -4, 'lo': -10, 'oy': -6, 'yo': -14}   # round 2: s-o tightened by 0.06 x-height (55 units)

_TOK = re.compile(r'[MLHVQCZ]|-?\d*\.?\d+(?:e-?\d+)?')
def _xform_d(d, s, dx):
    """Transform an absolute SVGPathPen path (font units, y-up) to px, y-down. H/V become L."""
    out = []; cmd = None; buf = []; cur = [0.0, 0.0]
    def flush():
        if cmd in ('H', 'V'):
            for v in buf:
                if cmd == 'H': cur[0] = v
                else: cur[1] = v
                out.append('L' + f'{cur[0]*s+dx:.2f} {-cur[1]*s:.2f}')
        else:
            pts = [f'{buf[i]*s+dx:.2f} {-buf[i+1]*s:.2f}' for i in range(0, len(buf), 2)]
            if buf: cur[0], cur[1] = buf[-2], buf[-1]
            if cmd: out.append(cmd + ' '.join(pts))
        buf.clear()
    for t in _TOK.findall(d):
        if t in 'MLHVQCZ':
            flush(); cmd = t
            if t == 'Z': out.append('Z'); cmd = None
        else:
            buf.append(float(t))
    flush()
    return ''.join(out)

def _serif_units(track=0.0):
    x = 0.0; prev = None; parts = []
    for ch in 'soloyolo':
        g = _SER['glyphs'][ch]
        if prev:
            x += _SER['kern'].get(prev + ch, 0) + SERIF_PAIR.get(prev + ch, 0) + SERIF_TRACK + track * SERIF_XH
        parts.append((ch, x)); x += g['adv']; prev = ch
    # ink extent
    xs0 = min(px + _SER['glyphs'][c]['bounds'][0] for c, px in parts)
    xs1 = max(px + _SER['glyphs'][c]['bounds'][2] for c, px in parts)
    top = max(_SER['glyphs'][c]['bounds'][3] for c, _ in parts)
    bot = min(_SER['glyphs'][c]['bounds'][1] for c, _ in parts)
    spans = [(c, (px + _SER['glyphs'][c]['bounds'][0] - xs0, px + _SER['glyphs'][c]['bounds'][2] - xs0)) for c, px in parts]
    return dict(parts=parts, x0=xs0, width=xs1 - xs0, top=top, bottom=bot, asc=_SER['glyphs']['l']['bounds'][3],
                xh=SERIF_XH, spans=spans)

# ---------------------------------------------------------------- public API
def _scale(style, cap_height_px, x_height_px, y_form='cup', optical=False):
    if style == 'mono':
        asc, xh = _mono.ASC, _mono.XH
    elif style == 'serif':
        asc, xh = _SER['glyphs']['l']['bounds'][3], SERIF_XH
    else:
        raise ValueError("style must be 'mono' or 'serif'")
    s = (x_height_px / xh) if x_height_px else (cap_height_px / asc)
    tr = _track(style, xh * s, optical)
    u = _mono_units(y_form, tr) if style == 'mono' else _serif_units(tr)
    return u, s

# ---------------------------------------------------------------- the promise underline (hero lockups only)
# The app underlines the owed words of a promise; the wordmark underlines "olo" (the one life you live).
#  'joined' (default, the signature): the y's descender does not hook; it turns right and runs on as the underline,
#           one stroke at the letter weight throughout. The colour stays ink through the turn, then warms to
#           tangerine -> orchid on light grounds (sun -> lilac on night) over 0.3 x-height of the run.
#  'detached': the y keeps its hook; a separate round-capped line, 0.12 x-height thick, centred 0.30 x-height below
#           the baseline, starting 0.10 x-height clear of the descender, under "olo".
# Mono only; serif keeps the detached form. y_form='v' always uses 'detached'.
UL = dict(weight=0.12, depth=0.35, turn=0.25, blend=0.30,      # x-heights: detached weight; joined run depth, turn radius,
          d_depth=0.30, d_clear=0.10)                          # ink -> colour blend length; detached depth, clearance
UL_FORM = 'joined'
UL_COLORS = {'light': ('#ff7b02', '#d15ff8'), 'night': ('#fbc157', '#e299ff')}
_ULN = [0]

def _is_light_ink(color):
    c = color.lstrip('#')
    if len(c) == 3: c = ''.join(ch * 2 for ch in c)
    try:
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return False
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.5

def _form(style, y_form, form):
    form = form or UL_FORM
    if style != 'mono' or y_form == 'v': return 'detached'
    return form

def _ul_units(u, form):
    """Underline geometry in mono units (x-height 500, wordmark x from the ink's left edge, y down from the baseline).
    joined -> dict(kind, chain (centreline from the stem's end), x_stem, x_turn, x_end, w0, w1, bottom)
    detached -> dict(kind, x0, x1, yc, w, bottom)"""
    XH = _mono.XH
    ybox = [b for ch, b in u['spans'] if ch in 'yY'][0]
    oend = u['spans'][-1][1][2]
    if form == 'joined':
        xr = ybox[0] + _mono.Y3['xr']                      # the cup y's stem centreline (its glyph starts at x=0)
        d = UL['depth'] * XH; r = UL['turn'] * XH; w1 = _mono.SW
        x_end = oend - w1 / 2
        chain = [((xr, d - r), (xr, d - r + r * 0.5523), (xr + r - r * 0.5523, d), (xr + r, d)),
                 line((xr + r, d), (x_end, d))]
        return dict(kind='joined', chain=chain, x_stem=xr, x_turn=xr + r, x_end=x_end, w0=_mono.SW, w1=w1,
                    bottom=d + _mono.SW / 2, y_stem=d - r)
    w = UL['weight'] * XH; yc = UL['d_depth'] * XH
    x0 = ybox[2] + UL['d_clear'] * XH + w / 2
    return dict(kind='detached', x0=x0, x1=oend - w / 2, yc=yc, w=w, bottom=yc + w / 2)

def _joined_outline(g):
    """Filled outline of the joined tail (constant letter weight, round end cap; its start sits inside the stem)."""
    from geom import stroke_open
    return stroke_open(g['chain'], g['w0'])

def _underline_geom(style, u, s, y_form='cup', form=None):
    """(x0, x1, y_centre, weight) in px of the detached line, or of the joined run (for layout/motion)."""
    form = _form(style, y_form, form)
    if style == 'mono':
        g = _ul_units(u, form)
        if g['kind'] == 'joined':
            return g['x_turn'] * s, g['x_end'] * s, g['chain'][-1][3][1] * s, g['w1'] * s
        return g['x0'] * s, g['x1'] * s, g['yc'] * s, g['w'] * s
    # serif: detached, from the y's right edge
    xh = u['xh'] * s
    yb = [b for ch, b in u['spans'] if ch == 'y'][0]
    w = UL['weight'] * xh; yc = UL['d_depth'] * xh
    x0 = yb[1] * s + UL['d_clear'] * xh + w / 2
    return x0, u['spans'][-1][1][1] * s - w / 2, yc, w

def _ul_bottom(style, u, s, y_form, form):
    form = _form(style, y_form, form)
    if style == 'mono':
        return _ul_units(u, form)['bottom'] * s
    x0, x1, yc, w = _underline_geom(style, u, s, y_form, form)
    return max(yc + w / 2, -u['bottom'] * s)

def underline_markup(style, color, cap_height_px, x_height_px=None, y_form='cup', ground=None, form=None):
    """The underline alone (gradient defs + shape), in wordmark coordinates. For 'joined' this is the y's tail."""
    u, s = _scale(style, cap_height_px, x_height_px, y_form)
    form = _form(style, y_form, form)
    ground = ground or ('night' if _is_light_ink(color) else 'light')
    a, b = UL_COLORS[ground]
    _ULN[0] += 1; gid = f'soloyolo-ul-{_ULN[0]}'
    if style == 'mono' and form == 'joined':
        g = _ul_units(u, form)
        d = _to_d([_tf(_joined_outline(g), s, 0, 0)])
        xa = g['x_turn'] * s; xb = (g['x_turn'] + UL['blend'] * _mono.XH) * s; xe = (g['x_end'] + g['w1'] / 2) * s
        o1 = (xb - xa) / (xe - xa)
        return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{xa:.2f}" y1="0" x2="{xe:.2f}" y2="0">'
                f'<stop offset="0" stop-color="{color}"/><stop offset="{o1:.4f}" stop-color="{a}"/>'
                f'<stop offset="1" stop-color="{b}"/></linearGradient><path d="{d}" fill="url(#{gid})"/>')
    x0, x1, yc, w = _underline_geom(style, u, s, y_form, form)
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x0 - w/2:.2f}" y1="0" x2="{x1 + w/2:.2f}" y2="0">'
            f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
            f'<path d="M{x0:.2f} {yc:.2f}H{x1:.2f}" fill="none" stroke="url(#{gid})" stroke-width="{w:.2f}" stroke-linecap="round"/>')

def _chains(style, u, s, y_form, form):
    """Outline chains (mono) for the ink, with the joined-form y when asked."""
    if form == 'joined':
        g = _ul_units(u, 'joined'); out = []
        yb = [b for ch, b in u['spans'] if ch in 'yY'][0]
        Y = _mono.glyph_y_cup3(tail='joined', ul=dict(depth=g['y_stem'] + UL['turn'] * _mono.XH, r=UL['turn'] * _mono.XH,
                                                       x_end=g['x_end']))
        # swap the hooked y for the joined one (same bowl, same stem x)
        n_hook = len(_mono.glyph_y_cup3()['fill'])
        ys = u['y_fill_index']
        out = u['chains'][:ys] + [_tf(c, 1, yb[0], 0) for c in Y['fill']] + u['chains'][ys + n_hook:]
        return [_tf(c, s, 0, 0) for c in out]
    return [_tf(c, s, 0, 0) for c in u['chains']]

def info(style, cap_height_px=None, x_height_px=None, y_form='cup', underline=False, optical=False, underline_form=None):
    """Vertical and horizontal metrics in px for a wordmark of this size (all measured from the baseline, up = +).
    With underline=True, descender/height include the promise underline. ratio = width / height."""
    u, s = _scale(style, cap_height_px, x_height_px, y_form, optical)
    if style == 'mono':
        top, bottom, width = -u['top'] * s, u['bottom'] * s, u['width'] * s
    else:
        top, bottom, width = u['top'] * s, -u['bottom'] * s, u['width'] * s
    if underline:
        bottom = _ul_bottom(style, u, s, y_form, underline_form)
    xh = u['xh'] * s
    return dict(scale=s, x_height=xh, cap_height=u['asc'] * s, ascender=top, descender=bottom,
                width=width, height=top + bottom, ratio=width / (top + bottom),
                xmid=-xh / 2,                 # y of the x-height middle in wordmark coords (negative = above baseline)
                baseline_offset=xh / 2,       # baseline y = icon_centre_y + baseline_offset
                tracking=_track(style, xh, optical),   # extra letter space at this size, in x-heights
                stroke=(_mono.SW * s if style == 'mono' else None),
                master=(style == 'mono' and y_form == 'cup' and not optical))

def wordmark(style, color, cap_height_px, x_height_px=None, y_form='cup', underline=False, optical=False,
             underline_form=None):
    """Returns (svg_group_markup, width_px, height_px). See module docstring for the coordinate system.
    y_form only affects 'mono': 'cup' (default, the master) or 'v' (straight-armed y, an alternate).
    underline: False (default), True (gradient picked from the ink: dark ink -> light-ground colours, light ink ->
    night colours), or 'light' / 'night' to choose. underline_form: 'joined' (default) or 'detached'.
    Use the underline on hero lockups only, never below a 24 px x-height.
    optical: True opts into size-dependent spacing (small UI text); False (default) = the master."""
    u, s = _scale(style, cap_height_px, x_height_px, y_form, optical)
    form = _form(style, y_form, underline_form) if underline else None
    if style == 'mono':
        d = _to_d(_chains(style, u, s, y_form, form))
        ink_h = (u['bottom'] - u['top']) * s
    else:
        ds = []
        for ch, px in u['parts']:
            ds.append(_xform_d(_SER['glyphs'][ch]['d'], s, (px - u['x0']) * s))
        d = ''.join(ds)
        ink_h = (u['top'] - u['bottom']) * s
    if underline:
        ul = underline_markup(style, color, cap_height_px, x_height_px, y_form,
                              ground=underline if underline in UL_COLORS else None, form=form)
        g = f'<g fill="{color}"><path d="{d}"/></g>' + ul
        top = -u['top'] * s if style == 'mono' else u['top'] * s
        ink_h = top + _ul_bottom(style, u, s, y_form, form)
    else:
        g = f'<g fill="{color}"><path d="{d}"/></g>'
    return g, u['width'] * s, ink_h

def svg_doc(style, color, cap_height_px, pad=None, bg=None, **kw):
    """A standalone SVG of the wordmark with padding (default = 0.5 x-height) and an optional background."""
    g, w, h = wordmark(style, color, cap_height_px, **kw)
    m = info(style, cap_height_px, **{k: v for k, v in kw.items() if k in ('x_height_px', 'y_form', 'optical')})
    p = m['x_height'] * 0.5 if pad is None else pad
    W = w + 2 * p; Ht = h + 2 * p
    rect = f'<rect width="{W:.2f}" height="{Ht:.2f}" fill="{bg}"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.2f} {Ht:.2f}" width="{W:.0f}" height="{Ht:.0f}">'
            f'<title>soloyolo</title>{rect}<g transform="translate({p:.2f} {p + m["ascender"]:.2f})">{g}</g></svg>')

# ---------------------------------------------------------------- the master
def _master():
    m = info('mono', x_height_px=100.0); mu = info('mono', x_height_px=100.0, underline=True)
    return dict(style='mono', y_form='cup', tracking=TRACK_MASTER, ratio=round(m['ratio'], 4),
                ratio_underline=round(mu['ratio'], 4), height_xh=round(m['height'] / 100, 4),
                width_xh=round(m['width'] / 100, 4), ascender_xh=round(m['ascender'] / 100, 4),
                descender_xh=round(m['descender'] / 100, 4), descender_underline_xh=round(mu['descender'] / 100, 4),
                stroke_xh=round(_mono.SW / _mono.XH, 4), files='svg/wordmark-mono-{ink,bone}.svg (+ -underline)')
MASTER = _master()
