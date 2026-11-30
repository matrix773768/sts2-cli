"""Produce standalone SVG figures from the two complete, denominator-labelled CSV series."""
import csv
import os
from pathlib import Path
from xml.sax.saxutils import escape

HERE=Path(os.environ.get('FW4B_EVIDENCE_DIR',Path(__file__).resolve().parent))
COLORS=['#195d87','#b6512b','#2d7759']


def render(src,dst,title,subtitle):
    with (HERE/src).open() as f:rows=list(csv.DictReader(f))
    width,height=1040,958
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
         '<rect width="100%" height="100%" fill="white"/>']
    def label(x,y,t,size=14,color='#253741'):
        svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}">{escape(t)}</text>')
    def path(d,color,style=''):
        svg.append(f'<path d="{d}" fill="none" stroke="{color}" {style}/>')
    def xpos(total):return 86+(1002-86)*(float(total)/1e6-20)/4.45
    label(55,36,title,24);label(55,62,subtitle)
    panels=[('Full-run victory (%)',[('win','Victory')],None),('Act reach (%)',[('act1','Act I'),('act2','Act II'),('act3','Act III')],100),
            ('Boss pass / seen (%)',[('boss1','Act I'),('boss2','Act II'),('boss3','Act III')],100),
            ('Mean floor reached',[('floor','Floor')],30),
            ('Nonterminal outcomes (%)',[('abnormal','All nonterminal'),('trunc','Truncated'),('loop','Loop stop')],None)]
    for index,(name,series,cap) in enumerate(panels):
        y=92+index*167
        factor=1 if index==3 else 100
        if cap is None:cap=max(1,int(max(float(r[k])*factor for r in rows for k,_ in series))+1)
        def ypos(v):return y+130-(v/cap)*96
        label(55,y+14,name,17)
        for j,(_,text) in enumerate(series):label(540+j*160,y+14,text,14,COLORS[j])
        for v in (0,cap/2,cap):
            yy=ypos(v);path(f'M86 {yy} H1002','#dee5e9');label(42,yy+4,f'{v:g}',13)
        xx=xpos(22790325)
        path(f'M{xx:.2f} {y+30} V{y+130}','#92795b','stroke-dasharray="4 4"')
        for j,(k,_) in enumerate(series):
            segment=''
            for r in rows:
                if not r[k]:
                    if segment:path(segment,COLORS[j],'stroke-width="1.7"')
                    segment='';continue
                x,yy=xpos(r['total']),ypos(float(r[k])*factor)
                segment+=(' L' if segment else 'M')+f'{x:.2f} {yy:.2f}'
                svg.append(f'<circle cx="{x:.2f}" cy="{yy:.2f}" r="2.3" fill="{COLORS[j]}"/>')
            if segment:path(segment,COLORS[j],'stroke-width="1.7"')
        for v in (20,21,22,23,24):label(xpos(v*1e6)-6,y+151,str(v),13)
    label(375,height-15,'Cumulative effective decisions (millions)',16)
    (HERE/dst).write_text('\n'.join(svg+['</svg>']),encoding='utf8')


if __name__=='__main__':
    render('development.csv','development.svg','Fixed greedy development panel',
           '96 fresh starts per checkpoint, same worlds. Dashed line: selected checkpoint. The last point was evaluated after training.')
    render('training-A.csv','training-A.svg','On-policy natural fresh starts (task A)',
           'All attempts pooled between successive development checkpoints. Dashed line: selected checkpoint. Boss gaps: no encounter.')
