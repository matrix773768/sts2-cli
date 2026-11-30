"""Paired development panels on the two requested horizontal axes."""
from pathlib import Path
from xml.sax.saxutils import escape
import csv
HERE=Path(__file__).resolve().parent
def draw():
    rows=list(csv.DictReader((HERE/'development.csv').open()))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 800"><rect width="1080" height="800" fill="#fff"/>']
    def text(x,y,v,size=15,color='#223447'):
        svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}">{escape(str(v))}</text>')
    text(35,35,'Real A10 development • fixed panel of 96 greedy starts',23)
    text(35,63,'A  Real only',16,'#176894');text(190,63,'B  90% simplified starts',16,'#b55232')
    for col,(axis,div,title) in enumerate([('seconds',60,'Training wall time (minutes)'),('decisions',1e6,'Admitted decisions (millions)')]):
        x0=76+col*534;w=424
        xmax=max(float(r[axis])/div for r in rows)
        for row,(field,name) in enumerate([('wins','Full wins / 96'),('act2','Reached act 2 / 96'),('act3','Reached act 3 / 96'),('mean_floor','Mean floor')]):
            y0=115+row*167;h=102
            cap=max(1,max(float(r[field]) for r in rows))*1.05
            text(x0,y0-8,name)
            for j in (0,1,2):
                y=y0+h-j*h/2
                svg.append(f'<path d="M{x0} {y}h{w}" stroke="#d9e1e6"/>')
                text(x0-37,y+3,f'{cap*j/2:.1f}',11)
            for arm,color in [('A','#176894'),('B','#b55232')]:
                pts=' '.join(f'{x0+w*float(r[axis])/div/xmax:.1f},{y0+h*(1-float(r[field])/cap):.1f}' for r in rows if r['arm']==arm)
                svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
            for j in range(5):
                text(x0+w*j/4-7,y0+h+17,f'{xmax*j/4:.1f}',11)
        text(x0+75,778,title)
    (HERE/'development.svg').write_text('\n'.join(svg+['</svg>']),encoding='utf8')
if __name__=='__main__':draw()
