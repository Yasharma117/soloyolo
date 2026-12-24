import sys, io
sys.path.insert(0, '/home/user/logo2/wordmark/src')
import cairosvg
from PIL import Image
import mono
from geom import *

def sheet(variants, out, scale=0.32, pad=60):
    rows = []
    for label, word, kw in variants:
        chains, width = mono.outlined(word, **kw)
        x0, y0, x1, y1 = bbox(chains)
        rows.append((label, chains, x0, y0, x1, y1))
    W = max(r[4]-r[2] for r in rows)*scale + 2*pad
    hs = [(r[5]-r[3])*scale + pad for r in rows]
    Ht = sum(hs) + pad
    body = []; y = pad
    for (label, chains, x0, y0, x1, y1), h in zip(rows, hs):
        tx = pad - x0*scale; ty = y - y0*scale
        # guides: baseline, x-height, ascender, descender
        for gy, col in [(0, '#c9a'), (-500, '#c9a'), (-mono.ASC, '#ddd'), (mono.DESC, '#ddd')]:
            body.append(f'<line x1="0" x2="{W}" y1="{ty+gy*scale}" y2="{ty+gy*scale}" stroke="{col}" stroke-width="1"/>')
        body.append(f'<path transform="translate({tx} {ty}) scale({scale})" d="{to_d(chains)}" fill="#16150f"/>')
        body.append(f'<text x="8" y="{y-12}" font-family="DejaVu Sans" font-size="16" fill="#888">{label}</text>')
        y += h
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Ht}"><rect width="100%" height="100%" fill="#f6f4ef"/>{"".join(body)}</svg>'
    open(out, 'wb').write(cairosvg.svg2png(bytestring=svg.encode()))

if __name__ == '__main__':
    sheet([('V-y', 'soloyolo', {}), ('cup-y', 'soloYolo', {})], '/home/user/logo2/wordmark/work/mono_v1.png')
