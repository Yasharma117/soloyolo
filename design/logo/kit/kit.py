"""Shared helpers for the soloyolo logo work. Import with:
    import sys; sys.path.insert(0,'/home/user/logo2/kit'); from kit import *
Lottie: PYTHONPATH must include /opt/lottiepkg/lottie-0.7.2/lib (python-lottie 0.7.2)."""
import io, math, sys
sys.path.insert(0,'/opt/lottiepkg/lottie-0.7.2/lib')
import cairosvg
from PIL import Image, ImageDraw, ImageFont

# Tokens copied from packages/design-system/src/tokens/index.ts (main @ 6727402)
T = dict(
  paper0='#ffffff', paper50='#f6f4ef', paper100='#ece9e2', paper200='#e6e2d9', paper300='#d9d4c8', paper500='#a8a399', paper700='#6b675e', paper900='#16150f',
  night0='#0e0d0b', night50='#1a1916', night100='#26241f', night200='#2c2a25', night500='#6a665d', night700='#a19c91', night900='#f2efe8',
  marigold50='#fbf1dc', marigold100='#fbeccb', marigold200='#fddca0', marigold300='#f2b33d', marigold500='#e8a317', marigold700='#a35c00', marigold900='#3a2b10', marigold950='#ffc35a',
  amber200='#fdd086', amber400='#fbad41',
  sun='#fbc157', tangerine='#ff7b02', orchid='#d15ff8', lilac='#e299ff', indigo='#4200ff', violet='#d879fc', creamA='#fff8ef', creamB='#f3eadd',
  leaf500='#2fa864', violet500='#6a5acd', violet400='#8b7dff',
)
ORBS=[('#ffb36b','#f0567a'),('#7fd1c7','#4f7cf0'),('#ffd36b','#ff8a3d'),('#b9a3ff','#ff86c8'),('#8fe3a1','#2fa8a0'),('#ffc9a8','#c879ff'),('#9ad0ff','#6a5acd'),('#ffe08a','#7fd17a')]

# Geometry. All icon art is drawn on a 1024 x 1024 square.
W = 1024; C = 512
ANDROID_SAFE_R = 1024*66/108/2   # 312.9: everything on an Android 108dp layer must sit inside this radius
ANDROID_VISIBLE = 1024*72/108    # 682.7: the part of the 108dp layer a launcher mask shows
IOS_CORNER = 0.2237              # approximation of Apple's continuous corner, for previews only

def png(svg_str, size):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg_str.encode(), output_width=size, output_height=size))).convert('RGBA')

def squircle(im):
    n=im.size[0]; m=Image.new('L',(n*4,n*4),0)
    ImageDraw.Draw(m).rounded_rectangle([0,0,n*4-1,n*4-1],radius=int(n*4*IOS_CORNER),fill=255)
    o=im.copy(); o.putalpha(m.resize((n,n),Image.LANCZOS)); return o

def android_preview(layer_im, shape='circle'):
    """layer_im: the full 108dp composite (bg+fg) at any size. Returns what a launcher shows (72dp), masked."""
    n=layer_im.size[0]; c=n/2; r=n*(72/108)/2
    im=layer_im.crop((int(c-r),int(c-r),int(c+r),int(c+r))); k=im.size[0]
    m=Image.new('L',(k*4,k*4),0); d=ImageDraw.Draw(m)
    if shape=='circle': d.ellipse([0,0,k*4-1,k*4-1],fill=255)
    else: d.rounded_rectangle([0,0,k*4-1,k*4-1],radius=int(k*4*0.25),fill=255)
    im.putalpha(m.resize((k,k),Image.LANCZOS)); return im

def font(sz,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if bold else ''),sz)

def safe_zone_check(svg_str, size=512, r=ANDROID_SAFE_R):
    """Rasterises an Android foreground (transparent bg) and returns the share of opaque pixels outside the safe circle."""
    im=png(svg_str,size); a=im.split()[-1].load(); s=size/1024; out=tot=0
    for y in range(0,size,2):
        for x in range(0,size,2):
            if a[x,y]>20:
                tot+=1
                if math.hypot(x/s-C,y/s-C)>r: out+=1
    return out/max(tot,1)

def lg(i,a,b,x1=0,y1=0,x2=1,y2=1):
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
def lgu(i,a,b,x1,y1,x2,y2):
    return f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
def wrap(body, defs='', size=W):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{size}" height="{size}"><defs>{defs}</defs>{body}</svg>'
