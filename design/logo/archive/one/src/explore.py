import sys,os; sys.path.insert(0,'/home/user/logo2/kit'); sys.path.insert(0,os.path.dirname(__file__))
from kit import *; from geom import *; from render import icon
from PIL import Image, ImageDraw
OUT=os.path.join(os.path.dirname(__file__),'..','explorations')
def sheet(items, name):
    colw=420; Wd=40+colw*len(items); H=760
    sh=Image.new('RGB',(Wd,H),T['paper50']); d=ImageDraw.Draw(sh)
    for i,(k,label,m) in enumerate(items):
        x=40+i*colw
        for j,mode in enumerate(['light','dark']):
            im=squircle(png(icon(m,mode),180)); sh.paste(im,(x+j*200,40),im)
        d.text((x,236),f'{k}: {label}',fill=T['paper900'],font=font(17,True))
        # true small sizes, light and dark, shown at 1x and then 4x nearest so the pixels are visible
        yy=290
        for mode in ['light','dark']:
            xx=x
            for sz in (60,40,29):
                im=squircle(png(icon(m,mode),sz)); sh.paste(im,(xx,yy),im); xx+=sz+14
            yy+=74
        yy=450; xx=x
        for sz in (40,29):
            im=squircle(png(icon(m,'light'),sz)).resize((sz*4,sz*4),Image.NEAREST); sh.paste(im,(xx,yy),im); xx+=sz*4+14
        d.text((x,yy+170),'40 / 29 px, 4x nearest-neighbour',fill=T['paper700'],font=font(13))
        open(f'{OUT}/{name}_{k}.svg','w').write(icon(m,'light')); png(icon(m,'light'),1024).save(f'{OUT}/{name}_{k}-1024.png')
    sh.save(f'{OUT}/{name}.png')
if __name__=='__main__':
    sheet([(k,l,f()) for k,l,f in EXPLORATIONS],'round1')
    sheet([(k,l,f()) for k,l,f in EXPLORATIONS_B],'round1b')
