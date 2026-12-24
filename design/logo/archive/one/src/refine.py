import sys,os; sys.path.insert(0,'/home/user/logo2/kit'); sys.path.insert(0,os.path.dirname(__file__))
from kit import *; from geom import *; from render import icon, STYLE
from PIL import Image, ImageDraw
OUT=os.path.join(os.path.dirname(__file__),'..','explorations')
m=master()
# 1) balance check: master at 1024 with centre cross and the 58.6% box
g=icon(m,'light').replace('</svg>','<path d="M512 0V1024M0 512H1024" stroke="#f0567a" stroke-width="2"/><rect x="212" y="212" width="600" height="600" fill="none" stroke="#4f7cf0" stroke-width="2"/></svg>')
png(g,700).save(f'{OUT}/refine_balance.png')
# 2) master vs hinted at small sizes
sh=Image.new('RGB',(900,420),T['paper50']); d=ImageDraw.Draw(sh)
y=20
for lab,fn in [('master',lambda px:m),('hinted',lambda px:small(px))]:
    x=20
    for mode in ['light','dark']:
        for px in (48,40,29):
            mm=fn(px); svg=icon(mm,mode)
            if lab=='hinted': svg=svg.replace(f'fill-opacity="{STYLE[mode]["dot_a"]:.3f}"', f'fill-opacity="{STYLE[mode]["dot_a"]*1.45:.3f}"')
            im=squircle(png(svg,px)); big=im.resize((px*3,px*3),Image.NEAREST)
            sh.paste(im,(x,y),im); sh.paste(big,(x,y+52),big); x+=px*3+14
    d.text((20,y+200),lab,fill=T['paper900'],font=font(15,True)); y+=210
sh.save(f'{OUT}/refine_small.png')
