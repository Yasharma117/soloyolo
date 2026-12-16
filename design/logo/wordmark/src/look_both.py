import sys, cairosvg
sys.path.insert(0,'/home/user/logo2/wordmark')
import importlib, wordmark as W
def row_svg(items, out, bg='#f6f4ef', width=1500):
    y=50; parts=[]
    for style,kw,cap,label in items:
        g,w,h=W.wordmark(style,'#16150f' if bg!='#0e0d0b' else '#f2efe8',cap,**kw)
        m=W.info(style,cap,**{k:v for k,v in kw.items() if k=='y_form'})
        by=y+m['ascender']
        for gy,c in [(0,'#d9b'),(-m['x_height'],'#d9b')]:
            parts.append(f'<line x1="0" x2="{width}" y1="{by+gy}" y2="{by+gy}" stroke="{c}" stroke-width="1" opacity=".6"/>')
        parts.append(f'<g transform="translate(40 {by})">{g}</g>')
        parts.append(f'<text x="{60+w}" y="{by}" font-family="DejaVu Sans" font-size="14" fill="#999">{label}</text>')
        y+=h+40
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{y}"><rect width="100%" height="100%" fill="{bg}"/>{"".join(parts)}</svg>'
    open(out,'wb').write(cairosvg.svg2png(bytestring=svg.encode()))
if __name__=='__main__':
    row_svg([('mono',dict(y_form='cup'),150,'mono cup'),('mono',dict(y_form='v'),150,'mono v'),('serif',{},150,'serif'),
             ('mono',dict(y_form='cup'),36,'36'),('mono',dict(y_form='v'),36,'36'),('serif',{},36,'36'),
             ('mono',dict(y_form='cup'),18,'18'),('mono',dict(y_form='v'),18,'18'),('serif',{},18,'18')],
            '/home/user/logo2/wordmark/work/both_v1.png')
