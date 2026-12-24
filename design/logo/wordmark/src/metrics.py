"""Measurements of the monoline master (all on the glyphs at x-height 500 = 500 px)."""
import io, math
import numpy as np, cairosvg
from PIL import Image
import mono
from geom import to_d, bbox, transform, bez, dbez, ddbez, normal

def raster(chains, pad=40, scale=1.0):
    chains = [transform(c, scale, 0, 0) for c in chains]
    x0, y0, x1, y1 = bbox(chains)
    W = int(x1 - x0 + 2 * pad); H = int(y1 - y0 + 2 * pad)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="#fff"/>'
           f'<path transform="translate({pad - x0} {pad - y0})" d="{to_d(chains)}" fill="#000"/></svg>')
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('L')
    return 1 - np.asarray(im, dtype=float) / 255, (pad - x0, pad - y0)

def box(a, k):
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0))), 0), 1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def density_map(fills):
    """Mean ink in a square window of side 2 strokes, by window centre (glyph units)."""
    k = int(round(2 * mono.SW)); a, off = raster(fills); b = box(a, k)
    ys = np.arange(b.shape[0]) + k / 2 - off[1]; xs = np.arange(b.shape[1]) + k / 2 - off[0]
    return b, xs, ys

def peak(fills, ymin=-1e9, ymax=1e9):
    b, xs, ys = density_map(fills); m = (ys >= ymin) & (ys <= ymax)
    return round(float(b[m].max()), 3)

def spine():
    ch, i = mono.s4_centre(); sp = ch[i]
    # inflection angle
    best = None
    for t in np.linspace(0, 1, 2001):
        d1 = dbez(sp, t); d2 = ddbez(sp, t); cr = abs(d1[0]*d2[1] - d1[1]*d2[0])
        if best is None or cr < best[0]: best = (cr, t)
    d = dbez(sp, best[1]); ang = abs(math.degrees(math.atan2(d[1], d[0])))
    # thickness across the spine middle (4x raster)
    g = mono.glyph_s4(); x0 = bbox([mono.stroke_open(ch, mono.SW)])[0]
    S = 4; a, off = raster(g['fill'], 20, S)
    p = bez(sp, best[1]); p = ((p[0] - x0) * S + off[0], p[1] * S + off[1]); n = normal(sp, best[1]); run = 0
    for sgn in (1, -1):
        for kk in range(1, 2000):
            x = p[0] + sgn * n[0] * kk * 0.25; y = p[1] + sgn * n[1] * kk * 0.25
            if a[int(round(y)), int(round(x))] < 0.5: run += (kk - 1) * 0.25; break
    return round(ang, 1), round(run / S / mono.XH, 3)

def all_metrics(track_xh=-0.02):
    ang, th = spine()
    Y = mono.GLYPHS['Y']()['fill']
    dens = dict(o=peak(mono.GLYPHS['o']()['fill']), s=peak(mono.GLYPHS['s']()['fill']),
                y_crotch=peak(Y, ymax=0.1 * mono.XH), y_hook=peak(Y, ymin=0.1 * mono.XH))
    placed, _ = mono.layout('soloYolo'); gaps = {}
    for (c1, d1, g1), (c2, d2, g2) in zip(placed, placed[1:]):
        b1 = bbox([transform(f, 1, d1, 0) for f in g1['fill']]); b2 = bbox([transform(f, 1, d2, 0) for f in g2['fill']])
        gaps.setdefault(c1 + c2, round((b2[0] - b1[2]) / mono.XH + track_xh, 3))
    px = 8 / mono.XH
    return dict(s_spine_deg=ang, s_spine_xh=th, density=dens, gaps_xh=gaps,
                px8=dict(stroke=round(mono.SW * px, 2), o_counter=round(2 * (mono.P['o_rx'] - mono.H) * px, 2),
                         stroke_r2=round(80 * px, 2), o_counter_r2=round(2 * (222 - 40) * px, 2)))

if __name__ == '__main__':
    import json; print(json.dumps(all_metrics(), indent=1))
