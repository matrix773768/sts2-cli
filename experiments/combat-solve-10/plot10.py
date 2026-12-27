"""One chart of measured time vs actual damage. No extrapolation."""
from base10 import *
def chart():
    data={r['arm']:r for r in csvread(DOC/'RESULTS.csv')if r['batch']=='curve' and r['room']=='Normal'}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="535" viewBox="0 0 1000 535" role="img">',
         '<title>44 场普通战实测整战墙钟与战损</title>',
         '<desc>r 是同场战损参照。所有预算点总损失均高于 r，高档超过时间上限。</desc>',
         '<rect width="1000" height="535" fill="#fafbf8"/>',
         '<g font-family="Segoe UI,Microsoft YaHei,Noto Sans CJK SC,sans-serif" fill="#18303c">']
    def label(x,y,s,size=16,fill='#18303c',weight=400,anchor='start'):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>')
    def line(x,y,u,v,color,w=1,d=''):
        svg.append(f'<path d="M{x:.2f} {y:.2f} L{u:.2f} {v:.2f}" stroke="{color}" stroke-width="{w}" {d}/>')
    def px(v):return 88+(v-.3)*338
    def py(n):return 414-(n-344)*9.3
    blue='#275db8';teal='#007e70'
    label(44,45,'增加预算能否降低整战损失',26,weight=700)
    label(45,78,'复查组  ·  44 个不同供体  ·  Normal  ·  战后治疗前累计实付，越低越好',16)
    label(60,109,'HP',14)
    for a in [344,350,355,360,365,370,375]:
        y=py(a);label(66,y+5,str(a),14,anchor='end')
        line(84,y,956,y,'#bdcbd0' if a==344 else '#e2e7e8')
    for t in [.5,1,1.5,2,2.5]:
        x=px(t);label(x,442,f'{t:.1f}×',14,anchor='middle')
        line(x,125,x,415,'#bfced2',1,'stroke-dasharray="4 6"')
    for letters,color,dy in [('bBL',blue,-14),('cCU',teal,24)]:
        pos=[]
        for a in letters:
            x=px(float(data[a]['wall_r']));y=py(int(data[a]['loss']))
            pos.append((x,y))
        for (x,y),(u,v) in zip(pos,pos[1:]):line(x,y,u,v,color,2.8)
        for j,((x,y),a)in enumerate(zip(pos,letters)):
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6.2" stroke="#fafbf8" stroke-width="2" fill="{color}"/>')
            shift=dy
            if a=='B':shift=28
            if a=='C':shift=-16
            label(x+(13 if a=='B' else 0),y+shift,f"{a}  {data[a]['loss']}",16,color,650,'middle')
    x=px(1);y=py(344)
    svg.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" fill="#18303c"/>')
    label(x+13,y-10,'r  344',16,weight=700)
    label(957,465,'整战墙钟相对 r',14,anchor='end')
    label(45,471,'● 普通加宽',16,blue,600);label(180,471,'● 反馈加宽',16,teal,600)
    label(45,505,'从左到右为低、主、高三档。右端同时增加宽度与样本数，L 和 U 均有单场超过 20 倍 P。',15)
    svg.append('</g></svg>')
    store(DOC/'BUDGET.svg',('\n'.join(svg)+'\n').encode())
if __name__=='__main__':chart()
