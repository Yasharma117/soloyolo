"""Direction B: instance Newsreader (OFL, from google/fonts ofl/newsreader) and dump the outlines of s, o, l, y
to serif_glyphs.json so wordmark.py needs no font or fontTools at runtime.
Run: python3 -I serif_build.py <variable-font.ttf> [opsz] [wght]"""
import sys, json
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

def gpos_pairs(font, pairs):
    cmap = font.getBestCmap(); out = {}
    if 'GPOS' not in font: return out
    gpos = font['GPOS'].table
    names = {c: cmap[ord(c)] for c in set(''.join(a+b for a, b in pairs))}
    for lk in gpos.LookupList.Lookup:
        for st in lk.SubTable:
            if lk.LookupType == 9: st = st.ExtSubTable
            if getattr(st, 'LookupType', lk.LookupType) != 2 and lk.LookupType not in (2, 9): continue
            if not hasattr(st, 'Format') or not hasattr(st, 'Coverage'): continue
            cov = st.Coverage.glyphs
            for a, b in pairs:
                ga, gb = names[a], names[b]
                if ga not in cov or (a, b) in out: continue
                v = None
                if st.Format == 1:
                    ps = st.PairSet[cov.index(ga)]
                    for r in ps.PairValueRecord:
                        if r.SecondGlyph == gb and r.Value1 is not None:
                            v = getattr(r.Value1, 'XAdvance', 0) or 0
                elif st.Format == 2:
                    c1 = st.ClassDef1.classDefs.get(ga, 0); c2 = st.ClassDef2.classDefs.get(gb, 0)
                    r = st.Class1Record[c1].Class2Record[c2]
                    if r.Value1 is not None: v = getattr(r.Value1, 'XAdvance', 0) or 0
                if v: out[(a, b)] = v
    return out

def build(path, opsz=36, wght=500):
    vf = TTFont(path)
    f = instancer.instantiateVariableFont(vf, {'opsz': opsz, 'wght': wght})
    gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f['head'].unitsPerEm
    glyphs = {}
    for ch in 'soly':
        gn = cmap[ord(ch)]
        pen = SVGPathPen(gs); gs[gn].draw(pen)
        bp = BoundsPen(gs); gs[gn].draw(bp)
        glyphs[ch] = dict(d=pen.getCommands(), adv=gs[gn].width, bounds=bp.bounds)
    kern = gpos_pairs(f, [('s','o'),('o','l'),('l','o'),('o','y'),('y','o')])
    os2 = f['OS/2']
    return dict(upm=upm, opsz=opsz, wght=wght, xh=os2.sxHeight, cap=os2.sCapHeight,
                glyphs=glyphs, kern={a+b: v for (a, b), v in kern.items()})

if __name__ == '__main__':
    p = sys.argv[1]; opsz = float(sys.argv[2]) if len(sys.argv) > 2 else 36; wght = float(sys.argv[3]) if len(sys.argv) > 3 else 500
    data = build(p, opsz, wght)
    out = sys.argv[4] if len(sys.argv) > 4 else '/home/user/logo2/wordmark/src/serif_glyphs.json'
    json.dump(data, open(out, 'w'))
    print(out, data['xh'], data['cap'], data['kern'], {k: (v['adv'], v['bounds']) for k, v in data['glyphs'].items()})
