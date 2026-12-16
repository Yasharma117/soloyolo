import math
W=1024; C=512
P=dict(cream_a='#fff8ef',cream_b='#f3eadd',ink='#16150f',night0='#0e0d0b',night1='#26241f',bone='#f2efe8',
 sun='#fbc157',tang='#ff7b02',orchid='#d15ff8',lilac='#e299ff',indigo='#4200ff',violet='#d879fc',
 amb_a='#fdd086',amb_b='#fbad41',mari='#e8a317',mari3='#f2b33d',muted_l='#a8a399',muted_d='#6a665d',
 dot_l='#b9b2a2',dot_d='#3a372f',orb_a='#ffb36b',orb_b='#f0567a')

def lg(i,a,b,x1=0,y1=0,x2=1,y2=1):
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
def lgu(i,a,b,x1,y1,x2,y2):
    return f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'

BG={'cream':(P['cream_a'],P['cream_b']),'warm':(P['amb_a'],P['amb_b']),'night':(P['night1'],P['night0']),
    'tint':('#fbf1dc','#fbf1dc'),'tintd':('#1f1a10','#1f1a10')}

# each concept: fn(pfx, mode) -> (defs, body). mode in light/dark/mono_l/mono_d
def mono(mode): return mode.startswith('mono')
def monocol(mode): return '#3a2b10' if mode=='mono_l' else '#ffc35a'

def one_loop(p,mode):
    d=2.25; s=96; pts=[]
    for k in range(181):
        t=-math.pi+2*math.pi*k/180
        x=t - d*math.sin(t); y=1 - d*math.cos(t)
        pts.append((x,y))
    xs=[a for a,_ in pts]; ys=[b for _,b in pts]
    cx=(min(xs)+max(xs))/2; cy=(min(ys)+max(ys))/2
    P2=[(C+(x-cx)*s-34, C+(y-cy)*s+10) for x,y in pts]
    path='M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in P2)
    ex,ey=P2[-1]; sx,sy=P2[0]
    if mono(mode):
        col=monocol(mode); return '', f'<path d="{path}" fill="none" stroke="{col}" stroke-width="64" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{ex+92:.1f}" cy="{ey:.1f}" r="40" fill="{col}"/>'
    defs=lgu(p+'g',P['sun'],P['tang'],sx,0,ex,0) if mode=='dark' else ''
    stroke=f'url(#{p}g)' if mode=='dark' else P['ink']
    dot=P['tang'] if mode=='light' else P['lilac']
    return defs, f'<path class="draw" pathLength="1" d="{path}" fill="none" stroke="{stroke}" stroke-width="64" stroke-linecap="round" stroke-linejoin="round"/><circle class="pop" cx="{ex+92:.1f}" cy="{ey:.1f}" r="40" fill="{dot}"/>'

def underlined(p,mode):
    if mono(mode):
        col=monocol(mode); return '', f'<circle cx="512" cy="438" r="176" fill="{col}"/><rect x="302" y="676" width="420" height="56" rx="28" fill="{col}"/>'
    defs=lg(p+'o',P['orb_a'],P['orb_b'],0.15,0.1,0.85,0.95)+lg(p+'u',P['sun'],P['lilac'],0,0,1,0)
    return defs, f'<circle class="rise" cx="512" cy="438" r="176" fill="url(#{p}o)"/><rect class="swipe" x="302" y="676" width="420" height="56" rx="28" fill="url(#{p}u)"/>'

def pulled(p,mode):
    bub='M332 312 H592 A90 90 0 0 1 682 402 V542 A90 90 0 0 1 592 632 H372 L290 700 L308 612 A90 90 0 0 1 242 542 V402 A90 90 0 0 1 332 312 Z'
    if mono(mode):
        col=monocol(mode); bg=BG['tint' if mode=='mono_l' else 'tintd'][0]
        return '', f'<path d="{bub}" fill="{col}"/><rect x="312" y="384" width="290" height="34" rx="17" fill="{bg}" opacity=".55"/><rect x="312" y="440" width="210" height="34" rx="17" fill="{bg}" opacity=".55"/><rect x="312" y="500" width="500" height="56" rx="28" fill="{col}" stroke="{bg}" stroke-width="14"/>'
    fill=P['ink'] if mode=='light' else P['bone']; mut=P['muted_d'] if mode=='light' else P['muted_l']
    bgc=BG['cream' if mode=='light' else 'night'][1]
    defs=lg(p+'u',P['sun'],P['lilac'],0,0,1,0)
    return defs, f'<g class="bubble"><path d="{bub}" fill="{fill}"/><rect x="312" y="384" width="290" height="34" rx="17" fill="{mut}"/><rect x="312" y="440" width="210" height="34" rx="17" fill="{mut}"/></g><rect class="slide" x="312" y="500" width="500" height="56" rx="28" fill="url(#{p}u)" stroke="{fill}" stroke-width="0"/>'

def wink(p,mode):
    if mono(mode):
        col=monocol(mode); sm=col; ey=col; defs=''
    elif mode=='light':
        ey=P['ink']; sm=P['ink']; defs=''
    else:
        ey=P['mari3']; defs=lg(p+'u',P['sun'],P['lilac'],0,0,1,0); sm=f'url(#{p}u)'
    smile='M322 596 Q512 742 702 596'
    if mode=='dark':
        # gradient strokes need userspace
        defs=lgu(p+'u',P['sun'],P['lilac'],322,0,702,0)
    return defs, (f'<circle class="eye" cx="400" cy="436" r="64" fill="none" stroke="{ey}" stroke-width="46"/>'
       f'<path class="wk" d="M556 456 Q624 366 692 456" fill="none" stroke="{ey}" stroke-width="46" stroke-linecap="round"/>'
       f'<path class="draw" pathLength="1" d="{smile}" fill="none" stroke="{sm}" stroke-width="46" stroke-linecap="round"/>')

def cheer(p,mode):
    V=(500,560); path=f'M390 450 L{V[0]} {V[1]} L690 330 M{V[0]} {V[1]} L{V[0]} 760'
    if mono(mode):
        col=monocol(mode); return '', f'<path d="{path}" fill="none" stroke="{col}" stroke-width="86" stroke-linecap="round" stroke-linejoin="round"/><circle cx="500" cy="338" r="56" fill="{col}"/>'
    st=P['ink'] if mode=='light' else P['bone']
    defs=lg(p+'h',P['sun'],P['tang'],0.2,0.1,0.8,0.95)
    return defs, (f'<path class="stem" pathLength="1" d="M{V[0]} 760 L{V[0]} {V[1]}" fill="none" stroke="{st}" stroke-width="86" stroke-linecap="round"/>'
       f'<path class="arms" pathLength="1" d="M390 450 L{V[0]} {V[1]} L690 330" fill="none" stroke="{st}" stroke-width="86" stroke-linecap="round" stroke-linejoin="round"/>'
       f'<circle class="pop" cx="500" cy="338" r="56" fill="url(#{p}h)"/>')

def the_one(p,mode):
    out=[]; sp=100; star=(3,1)
    dotc = P['dot_l'] if mode in('light',) else P['dot_d'] if mode=='dark' else monocol(mode)
    for r in range(5):
        for c in range(5):
            x=C-200+c*sp; y=C-200+r*sp
            if (c,r)==star: continue
            dist=math.hypot(c-2,r-2)/2.83
            op=1-0.4*dist if not mono(mode) else 0.5
            out.append(f'<circle class="dot" style="--i:{int(abs(c-3)+abs(r-1))}" cx="{x}" cy="{y}" r="17" fill="{dotc}" fill-opacity="{op:.2f}"/>')
    sx=C-200+star[0]*sp; sy=C-200+star[1]*sp
    if mono(mode):
        out.append(f'<circle cx="{sx}" cy="{sy}" r="72" fill="{monocol(mode)}"/>'); return '', ''.join(out)
    defs=lg(p+'o',P['sun'],P['tang'],0.2,0.1,0.8,0.95)
    out.append(f'<circle class="swell" cx="{sx}" cy="{sy}" r="72" fill="url(#{p}o)"/>')
    return defs, ''.join(out)

CONCEPTS=[
 ('cheer','Cheer',cheer,'cream'),
 ('underlined','Underlined you',underlined,'cream'),
 ('loop','One loop',one_loop,'warm'),
 ('pulled','Pulled out',pulled,'cream'),
 ('wink','Wink',wink,'warm'),
 ('one','The one',the_one,'cream'),
]

def svg(key,mode,bgname=None,pfx=None,full=True,k=None):
    fn=[c for c in CONCEPTS if c[0]==key][0][2]
    p=(pfx or f'{key}{mode}')+'_'
    defs,body=fn(p,mode)
    if bgname is None:
        bgname={'light':[c for c in CONCEPTS if c[0]==key][0][3],'dark':'night','mono_l':'tint','mono_d':'tintd'}[mode]
    a,b=BG[bgname]
    defs+=lg(p+'bg',a,b,0,0,0,1)
    bg=f'<rect width="{W}" height="{W}" fill="url(#{p}bg)"/>' if full else ''
    if k is None: k=1.0 if mode.startswith('mono') else 1.2
    body=f'<g transform="translate(512 512) scale({k}) translate(-512 -512)">{body}</g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{W}" height="{W}"><defs>{defs}</defs>{bg}{body}</svg>'
