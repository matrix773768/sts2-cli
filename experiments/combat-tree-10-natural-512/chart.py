"""Draw the confidence intervals directly from the audited paired table."""
from corerun import *
def draw():
    guard()
    data={(r['A_minus_B'],r['measure']):r for r in table(DOC/'DIFFERENCES.csv')}
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="609" viewBox="0 0 1160 609">',
        '<title>512 个开局中各策略的配对增益及 95% 区间</title>',
        '<rect width="1160" height="609" fill="#ffffff"/>',
        '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#172d42">']
    def text(x,y,s,size=16,anchor='start',weight=400,color='#172d42'):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>')
    def x(v):return round(235+(v+5)*21,2)
    text(26,33,'两幕进度与通关率的配对差值',23,weight=700)
    text(1130,32,'512 个共同开局    ·    单位为百分点',16,'end')
    for j in range(-5,21,5):
        xx=x(j);c='#788697'if j==0 else'#dbe1e6'
        out.append(f'<path d="M{xx},74 V565" stroke="{c}" stroke-width="{2 if j==0 else 1}"/>')
        text(xx,65,str(j)if j<=0 else f'+{j}',15,'middle')
    text(893,65,'差值',15,'end')
    text(1027,65,'95% 配对区间',15,'middle')
    for i,(k,name,color)in enumerate([('TP','TREE-10 − W-safe','#006b67'),('PL','W-safe − ALL96','#a04a13'),('TL','TREE-10 − ALL96','#334f87')]):
        y=91+166*i
        text(26,y,name,17,weight=700,color=color)
        for j,(metric,label)in enumerate([('reach1','到达一幕首领'),('pass1','通过第一幕'),('reach2','到达二幕首领'),('clear','两幕通关')]):
            row=data[k,metric];dy=y+24+30*j
            lo,m,hi=[100*float(row[f])for f in ('lo','delta','hi')]
            assert -5<lo<=m<=hi<21
            weight=700 if j==3 else 400
            text(44,dy+5,label,16,weight=weight)
            out.append(f'<path d="M{x(lo)},{dy} H{x(hi)}" stroke="{color}" stroke-width="3" stroke-linecap="round"/>')
            out.append(f'<circle cx="{x(m)}" cy="{dy}" r="{6 if j==3 else 5}" fill="{color}" stroke="#fff" stroke-width="1.25"/>')
            text(893,dy+5,f'{m:+.2f}',16,'end',weight,color)
            text(1027,dy+5,f'[{lo:+.2f},  {hi:+.2f}]',16,'middle',weight)
        if i<2:out.append(f'<path d="M26,{y+135} H1130" stroke="#dbe1e6"/>')
    text(26,590,'点为实测差值，横线为按开局配对重抽的区间。竖线表示两种策略持平。TREE-10 有 1 局未完成，保留在分母中。',15,color='#44566d')
    report('PAIRED.svg',('\n'.join(out+['</g>','</svg>'])+'\n').encode())
if __name__=='__main__':draw()
