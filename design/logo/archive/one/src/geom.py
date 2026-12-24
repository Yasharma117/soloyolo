"""Geometry for "The one": a dot grid where one dot has grown into a sun orb.
Everything is on the 1024 master square. mark(variant) -> dict(dots=[(x,y,r,a)], orb=(x,y,r))."""
import math
W=1024; C=512

def _grid(n, sp, star, orb_r, dot_r, falloff=None, alpha=None):
    """n x n lattice, spacing sp, star=(col,row) becomes the orb.
    falloff(d) -> radius multiplier by lattice distance from the orb; alpha(d) -> opacity."""
    sc, sr = star; dots=[]
    for r in range(n):
        for c in range(n):
            if (c,r)==star: continue
            d=math.hypot(c-sc, r-sr)
            rr=dot_r*(falloff(d) if falloff else 1.0)
            aa=alpha(d) if alpha else 1.0
            dots.append([c*sp, r*sp, rr, aa])
    return dict(dots=dots, orb=[sc*sp, sr*sp, orb_r])

def _place(m, extent=600, nudge=(0,0), opt=0.25):
    """Scale so the union bbox is `extent` wide, centre it, then pull toward the ink centroid by `opt`
    (the orb is heavy; a pure bbox centre leaves the composition top-right heavy)."""
    items=[(x,y,r,1.0) for x,y,r,_ in m['dots']]+[tuple(m['orb'])+(1.0,)]
    x0=min(x-r for x,y,r,_ in items); x1=max(x+r for x,y,r,_ in items)
    y0=min(y-r for x,y,r,_ in items); y1=max(y+r for x,y,r,_ in items)
    k=extent/max(x1-x0,y1-y0)
    # ink centroid (area-weighted, opacity-weighted)
    wts=[(x,y,math.pi*r*r*a) for x,y,r,a in m['dots']]+[(m['orb'][0],m['orb'][1],math.pi*m['orb'][2]**2)]
    tw=sum(w for *_,w in wts); gx=sum(x*w for x,_,w in wts)/tw; gy=sum(y*w for _,y,w in wts)/tw
    bx=(x0+x1)/2; by=(y0+y1)/2
    cx=bx+(gx-bx)*opt; cy=by+(gy-by)*opt
    f=lambda x,y:(C+(x-cx)*k+nudge[0], C+(y-cy)*k+nudge[1])
    dots=[]
    for x,y,r,a in m['dots']:
        X,Y=f(x,y); dots.append((round(X,1),round(Y,1),round(r*k,1),round(a,3)))
    X,Y=f(m['orb'][0],m['orb'][1])
    return dict(dots=dots, orb=(round(X,1),round(Y,1),round(m['orb'][2]*k,1)))

# ---------------- round-1 explorations ----------------
def ex_a(): # 3x3, orb at top-right corner. Fewest, largest dots.
    return _place(_grid(3,1.0,(2,0),0.62,0.17), extent=600)
def ex_b(): # 4x4 uniform, orb on an inner lattice point (2,1)
    return _place(_grid(4,1.0,(2,1),0.58,0.15), extent=600)
def ex_c(): # 5x5 halftone: dots shrink with distance from the orb (the grid fades out of the sun)
    f=lambda d: max(0.0, 1.0-0.215*(d-1)) if d>=1 else 1
    return _place(_grid(5,1.0,(3,1),0.62,0.24,falloff=f), extent=620)
def ex_d(): # 4x4, orb oversized and eclipsing its neighbours; far dots fade in opacity
    m=_grid(4,1.0,(2,1),0.78,0.15,alpha=lambda d: max(0.35,1-0.22*(d-1)))
    ox,oy,orr=m['orb']; m['dots']=[d for d in m['dots'] if math.hypot(d[0]-ox,d[1]-oy)>orr+0.12]
    return _place(m, extent=600)
EXPLORATIONS=[('a','3x3, corner orb',ex_a),('b','4x4, inner orb',ex_b),('c','5x5 halftone falloff',ex_c),('d','4x4, eclipsing orb',ex_d)]

# ---------------- round-1b: answers to round-1 ----------------
def ex_e(): # 3x3, orb at middle-right: off-centre without reading as a notification badge
    return _place(_grid(3,1.0,(2,1),0.62,0.17), extent=600)
def ex_f(): # 3x3, orb at top-middle: a sun over two rows
    return _place(_grid(3,1.0,(1,0),0.62,0.17), extent=600)
def ex_g(): # 4x4 with heavier dots
    return _place(_grid(4,1.0,(2,1),0.62,0.2), extent=620)
def ex_h(): # 3x3 corner orb, grid fades away from the sun (brightest next to it)
    return _place(_grid(3,1.0,(2,0),0.62,0.17,alpha=lambda d: 1.15-0.28*d), extent=600)
EXPLORATIONS_B=[('e','3x3, middle-right orb',ex_e),('f','3x3, top-middle orb',ex_f),('g','4x4, heavy dots',ex_g),('h','3x3 corner, fading grid',ex_h)]

# ---------------- chosen: 3x3, orb at middle-right (exploration e), refined ----------------
DOT_R=0.18      # dot radius in lattice units (was 0.17 in v0 at 5x5 scale; up for small sizes)
ORB_R=0.62      # the one: 3.4x a dot; leaves a 0.20u gap to its left neighbour
STAR=(2,1)
def lattice():  return _grid(3,1.0,STAR,ORB_R,DOT_R)

def master(extent=600, nudge=(0,0)):
    """1024 master. extent 600 = 58.6% of the square. opt=0.3 pulls the heavy orb toward the centre."""
    return _place(lattice(), extent=extent, nudge=nudge, opt=0.3)

def star_index(): # index in the 9-cell reading order where the orb sits
    return STAR[1]*3+STAR[0]

def hinted(px, sp, dd, od, x0, y0):
    """Pixel-fitted small-size variant drawn for one target size `px`.
    sp: lattice spacing in px; dd: dot diameter in px (whole px so the dot covers whole pixels);
    od: orb diameter in px; x0,y0: centre of the top-left dot in px. Returned in 1024 units."""
    s=1024/px; dots=[]
    for r in range(3):
        for c in range(3):
            if (c,r)==STAR: continue
            dots.append((round((x0+c*sp)*s,2), round((y0+r*sp)*s,2), round(dd/2*s,2), 1.0))
    return dict(dots=dots, orb=(round((x0+STAR[0]*sp)*s,2), round((y0+STAR[1]*sp)*s,2), round(od/2*s,2)))

# whole-pixel dots: an even diameter sits on an integer centre, an odd one on a half-pixel centre
HINTS={
  29: dict(sp=7,  dd=2, od=9,  x0=6,   y0=7),
  40: dict(sp=10, dd=3, od=12, x0=7.5, y0=9.5),
  48: dict(sp=12, dd=3, od=15, x0=8.5, y0=11.5),
}
def small(px): return hinted(px, **HINTS[px])
