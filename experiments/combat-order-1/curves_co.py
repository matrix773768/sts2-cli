"""Portable point estimates. Intervals and within-ancestor contrasts are in paired.csv."""
from pathlib import Path
import csv
from math import ceil
from xml.etree import ElementTree as ET
def write():
    p=Path(__file__).resolve().parent/'results'
    with (p/'cost_curve.csv').open(encoding='utf8') as src:
        table={v['arm']:v for v in csv.DictReader(src) if v['room']=='balanced'}
    buf=['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="452" viewBox="0 0 1060 452">',
        '<title>两房等权的终局 HP、获胜率和单场策略 CPU</title>',
        '<rect width="1060" height="452" fill="#fafafa"/>',
        '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#24344c">']
    def text(x,y,t,n=14,anchor='start',color='#24344c'):
        buf.append(f'<text x="{x}" y="{y}" font-size="{n}" fill="{color}" text-anchor="{anchor}">{t}</text>')
    def line(x,y,a,b,col,width=1):
        buf.append(f'<path d="M{x:.2f} {y:.2f} L{a:.2f} {b:.2f}" stroke="{col}" stroke-width="{width}" fill="none"/>')
    text(32,37,'开放转移预算与单战表现',22)
    styles={'W':'#2e526f','A':'#d87c14','ALL':'#007f68'}
    for i,(t,c) in enumerate(styles.items()):
        line(730+99*i,31,751+99*i,31,c,3);text(759+99*i,36,t,15,color=c)
    for j,(metric,title,scale,minimum) in enumerate([('hp','终局 HP',1,1),('win','胜率（%）',100,2),('cpu','策略 CPU（毫秒）',1000,5)]):
        x=73+343*j
        text(x,85,title,17)
        vals={k:float(t[metric])*scale for k,t in table.items() if any(k==a+str(b) for a in styles for b in (16,32,64,96))}
        low=min(vals.values());high=max(vals.values())
        step=max(minimum,ceil((high-low)/(4*minimum))*minimum)
        floor=int(low//step)*step
        for i in range(6):
            y=349-46*i
            line(x,y,x+260,y,'#d5dfe5')
            text(x-9,y+5,str(floor+step*i),13,'end')
        for b in [16,32,64,96]:text(x+260*(b-16)/80,374,str(b),13,'middle')
        for a,c in styles.items():
            old=None
            for b in [16,32,64,96]:
                if a+str(b) not in vals:continue
                px=x+260*(b-16)/80;py=349-(vals[a+str(b)]-floor)*46/step
                if old:line(*old,px,py,c,2)
                buf.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4" stroke="{c}" fill="#fafafa" stroke-width="2.2"/>')
                old=px,py
    text(32,420,'横轴为每次外层开放搜索的转移上限。精英与 Boss 各占一半，死亡记 0 HP。图中为点估计，配对区间见正文。',14)
    buf.append('</g></svg>')
    svg='\n'.join(buf)+'\n'
    ET.fromstring(svg)
    fn=p/'curves.svg'
    if fn.exists():assert fn.read_text(encoding='utf8')==svg
    else:fn.write_bytes(svg.encode())
if __name__=='__main__':write()
