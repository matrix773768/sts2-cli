"""Plot the preregistered development readouts. Pure local SVG."""
import csv
from pathlib import Path
from statistics import fmean
from math import ceil
P=Path(__file__).resolve().parent/'results'
def curves():
    with (P/'curves.csv').open(encoding='utf8') as f:data=list(csv.DictReader(f))
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 632" width="960" height="632" role="img" aria-label="十代开发面板的配对终局 HP 和胜率差">',
       '<rect width="960" height="632" rx="12" fill="#fbfaf7"/>',
       '<g font-family="Segoe UI, Microsoft YaHei, sans-serif" fill="#172e41">']
    def label(x,y,msg,size=14,align='start',weight=400,tone='#172e41'):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-weight="{weight}" fill="{tone}">{msg}</text>')
    def line(x,y,u,v,color='#dce1e5',width=1,dash=''):
        parts.append(f'<path d="M{x},{y} L{u},{v}" stroke="{color}" stroke-width="{width}" fill="none" {dash}/>')
    label(28,38,'固定开发面板上的逐代配对差',23,weight=700)
    label(28,62,'精英和 Boss 各 64 个入口，两房等权。正值表示前者领先。',14,tone='#435663')
    colors=['#0b7366','#2858ad','#b24a1c'];keys=['S-F','S-W','F-W']
    for j,k in enumerate(keys):
        x=614+108*j;line(x,37,x+22,37,colors[j],3)
        label(x+30,42,k.replace('-',' − '),16,weight=600,tone=colors[j])
    def x(j):return 99+89*j
    for i,m in enumerate(('hp','win')):
        scale=100 if i else 1
        traces=[[scale*fmean(float(r[m]) for r in data if r['contrast']==k and int(r['gen'])==j) for j in range(1,11)] for k in keys]
        span=max(.5,ceil(max(abs(h) for t in traces for h in t)*2)/2)
        y0=200+i*253
        label(27,y0-102,['终局 HP 差','胜率差（百分点）'][i],16,weight=600)
        def y(v):return round(y0-84*v/span,2)
        for step in [-1,-.5,0,.5,1]:
            h=span*step
            line(87,y(h),912,y(h),'#94a2ae' if h==0 else '#dfe4e6',1.6 if h==0 else 1)
            label(75,y(h)+5,f'{h:g}',13,'end')
        line(x(4),y0-84,x(4),y0+84,'#8b9baa',1,'stroke-dasharray="3 5"')
        for j in range(10):label(x(j),y0+107,str(j+1),14,'middle',weight=700 if j in (4,9) else 400)
        for j,t in reversed(list(enumerate(traces))):
            coords=' '.join(f'{x(l)},{y(v)}' for l,v in enumerate(t))
            parts.append(f'<polyline points="{coords}" fill="none" stroke="{colors[j]}" stroke-width="{3.5 if j==0 else 2.2}" stroke-linejoin="round"/>')
            for l,v in enumerate(t):
                parts.append(f'<circle cx="{x(l)}" cy="{y(v)}" r="4" fill="{colors[j]}" stroke="#fbfaf7" stroke-width="1.25"><title>{keys[j]}  G{l+1}  {v:+.3f}</title></circle>')
    label(495,589,'训练代次',14,'middle',600)
    label(28,615,'竖虚线标出预定中点。各代重复使用相同入口，最终检验采用独立确认面板。',14,tone='#435663')
    parts.append('</g></svg>')
    b=('\n'.join(parts)+'\n').encode()
    f=P/'curves.svg'
    if f.exists():assert f.read_bytes()==b
    else:f.write_bytes(b)
if __name__=='__main__':curves()
