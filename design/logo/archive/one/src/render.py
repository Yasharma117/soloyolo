"""SVG writers shared by explore.py and build.py."""
import sys; sys.path.insert(0,'/home/user/logo2/kit')
from kit import T, lg, lgu, W
INK=T['paper900']; BONE=T['night900']
STYLE=dict(
  light=dict(bg=(T['creamA'],T['creamB']), dot=INK, dot_a=0.34, orb=(T['sun'],T['tangerine'])),
  dark =dict(bg=(T['night100'],T['night0']), dot=BONE, dot_a=0.30, orb=(T['sun'],T['tangerine'])),
  tinted=dict(bg=('#000000','#000000'), dot='#ffffff', dot_a=0.42, orb=('#ffffff','#ffffff')),
  mono=dict(bg=None, dot='#000000', dot_a=1.0, orb=('#000000','#000000')),
)
def orb_defs(p, orb, a, b):
    x,y,r=orb
    # light falls from upper left: sun top-left -> tangerine bottom-right, on the orb's own box
    return lgu(p+'orb', a, b, x-r*0.75, y-r*0.95, x+r*0.7, y+r*1.0)

def body(m, mode, p='o_', classes=False, dot_alpha_scale=1.0):
    s=STYLE[mode]; out=[]
    for i,(x,y,r,a) in enumerate(m['dots']):
        if r<=0.5: continue
        op=s['dot_a']*a*dot_alpha_scale if mode!='mono' else 1.0
        cls=f' class="dot" style="--d:{m.get("delay",{}).get(i,0):.3f}s"' if classes else ''
        out.append(f'<circle{cls} cx="{x}" cy="{y}" r="{r}" fill="{s["dot"]}" fill-opacity="{min(op,1):.3f}"/>')
    x,y,r=m['orb']
    a,b=s['orb']
    fill=f'url(#{p}orb)' if a!=b else a
    cls=' class="orb"' if classes else ''
    out.append(f'<circle{cls} cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')
    defs=orb_defs(p,m['orb'],a,b) if a!=b else ''
    return defs, ''.join(out)

def icon(m, mode='light', bg=True, p='o_', size=W, extra_style='', classes=False):
    s=STYLE[mode]; defs,b=body(m,mode,p,classes)
    bgr=''
    if bg and s['bg']:
        defs+=lg(p+'bg',s['bg'][0],s['bg'][1],0,0,0,1); bgr=f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>'
    st=f'<style>{extra_style}</style>' if extra_style else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{size}" height="{size}">{st}<defs>{defs}</defs>{bgr}{b}</svg>'
