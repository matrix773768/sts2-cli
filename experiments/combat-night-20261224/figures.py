"""Rebuild the display from checked CSV rows only. Immutable output, no native input."""
from nbase import *
import csv,html,math,xml.etree.ElementTree as ET
lang={'P':'P · 192','W':'W · 2,816','N256m29':'256 保序','N256m36b96':'256 学习',
      'N384m10':'384 组合','N768m29':'768 保序','N2048m29':'2,048 保序',
      'N2304m29':'2,304 保序','N2560m29':'2,560 保序','N2816m28':'2,816 保序'}
def records(name):
    f=D/(name+'.csv')
    assert fh(f)==read(D/'TABLES.json')['tables'][name]
    with f.open(encoding='utf-8-sig')as h:return list(csv.DictReader(h))
def chart():
    frame=records('CRITERIA');assert len(frame)==10
    limits={q['arm']:q for q in records('ROOT-BOUNDS')if q['study']=='late'and q['numerator']=='found'}
    games={(q['study'],q['test']):q for q in records('FIXED-DELTA')if q['base']=='P'}
    ink='#132e40';grey='#466376';bg='#fcfdfc';muted='#cddadd';teal='#047569';blue='#225daa';copper='#a14913'
    shapes=['<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="955" viewBox="0 0 1300 955" role="img" aria-labelledby="title desc">',
        '<title id="title">同根目标覆盖与固定战净收益</title>',
        '<desc id="desc">两列分别使用留出决策根与八格固定战。横线为整簇重抽的描述性区间。数据和分母见原始表。</desc>',
        '<style>text{font-family:"Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums} .target:hover{fill:#e1effd}</style>']
    def rect(x,y,w,h,fill,r=0,extras=''):
        shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extras}/>')
    def textlabel(x,y,value,size=19,c=ink,bold=400,anchor='start'):
        shapes.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" fill="{c}" text-anchor="{anchor}">{html.escape(str(value))}</text>')
    def line(x0,y,x1,y1,c=muted,b=1):
        shapes.append(f'<path d="M{x0} {y}L{x1} {y1}" fill="none" stroke="{c}" stroke-width="{b}"/>')
    def point(x,y,mean,lo,hi,span,scale,c):
        assert lo-1e-8<=mean<=hi+1e-8 and lo>=0 and hi<=scale
        low=x+span*lo/scale;top=x+span*hi/scale
        if hi>lo:
            line(low,y,top,y,c,3)
            for k in (low,top):line(k,y-5,k,y+5,c,2)
        shapes.append(f'<circle cx="{x+span*mean/scale}" cy="{y}" r="6.8" fill="{c}" stroke="white" stroke-width="1.6"/>')
    rect(0,0,1300,955,bg)
    textlabel(38,47,'接近 P 的预算能多找回多少好路线？',32,ink,700)
    textlabel(40,82,'按同根决策 CPU 排列。两侧的成本都与各自的 P 比较，横线为按原始开局重抽的 95% 区间。',19,grey)
    line(39,103,1262,103,muted,2)
    textlabel(40,144,'研究策略',21,ink,650)
    textlabel(245,144,'留出决策根',23,ink,700);textlabel(725,144,'同入口固定整战',23,ink,700)
    textlabel(244,176,'7,680 个位置中 W 新增 316 个确定目标',17,grey)
    textlabel(725,176,'8,192 个入口，每个房型各 1,024 场',17,grey)
    textlabel(40,215,'上限 / 调度',17,grey)
    for x,w,cap,cost_x,val in [(245,262,1,671,'找回率'),(726,322,.5,1256,'省 HP')]:
        for f in (0,.25,.5,.75,1):
            axis=x+w*f
            v=f'{100*f:.0f}%' if cap==1 else f'{.5*f:.3f}'.rstrip('0').rstrip('.')or '0'
            textlabel(axis,215,v,15,grey,400,'middle')
        textlabel(cost_x-82,215,val,16,grey,400,'end')
        textlabel(cost_x,215,'CPU',16,grey,400,'end')
    for i,q in enumerate(frame):
        y=250+i*47;key=q['arm'];a=limits[key];label=lang[key]
        assert int(a['n'])==int(q['found'])and int(a['d'])==316
        color=teal if q['pass_practical']=='1'else blue
        fill='#e1f5ee' if key=='N2048m29'else '#e8f1fc' if key=='N256m36b96'else '#f0f5f6'if i%2 else bg
        if key in ('P','W'):color=grey
        loc=games.get(('f5',key));m,lo,hi=[float(loc[k])for k in ('delta','lo','hi')]if loc else [0,0,0]
        note=f"{label}　{a['n']}/316　固定战净节省 {m:.4f} HP [{lo:.4f}, {hi:.4f}]"
        shapes.append(f'<g><title>{html.escape(note)}</title>')
        rect(29,y-22,1242,44,fill,5,'class="target"')
        textlabel(40,y+7,label,19,color,650)
        for left,w in [(245,262),(726,322)]:
            line(left,y,left+w,y,muted)
            for f in (0,.25,.5,.75,1):line(left+w*f,y-4,left+w*f,y+4)
        v=float(a['value']);point(245,y,v,float(a['lo']),float(a['hi']),262,1,color)
        point(726,y,m,lo,hi,322,.5,color)
        textlabel(589,y+6,f'{100*v:.1f}%',18,color,650,'end')
        textlabel(671,y+6,f"{float(q['vs_P']):.2f}×",18,ink,500,'end')
        textlabel(1174,y+6,f'{m:+.3f}'if loc else '0.000',18,color,650,'end')
        textlabel(1256,y+6,f"{float(q['paired_vs_P']):.2f}×",18,ink,500,'end')
        shapes.append('</g>')
    line(698,128,698,692,muted)
    textlabel(40,731,'绿色为通过实用判据的研究方案。只有 2,816 保序版找回全部 316 个新目标。',18,teal,600)
    rect(31,754,1238,159,'#f0f4f8',12)
    textlabel(48,789,'32,768 入口复查',21,ink,700)
    textlabel(263,789,'此档只比较 P 和下列三组，未跑 W。',17,grey)
    for index,key in enumerate(['N256m29','N256m36b96','N384m10']):
        r=games['f6',key];x=47+index*413
        if index:line(x-15,800,x-15,897,muted)
        textlabel(x,832,lang[key],19,ink,600)
        textlabel(x+124,832,f"+{float(r['delta']):.3f} HP",21,blue,700)
        textlabel(x,862,f"比 P 净少死亡 {int(r['rescue'])-int(r['drop'])} 场",17,grey)
        textlabel(x,889,f"救回 {r['rescue']} 场，丢胜 {r['drop']} 场",17,grey)
    textlabel(39,941,'COMBAT-PLAN-1    /    仅固定战和同根比较。公开面板不代表自然两幕通过率。',16,grey)
    shapes.append('</svg>')
    xml='\n'.join(shapes)+'\n'
    ET.fromstring(xml)
    print(put(D/'COST-CURVES.svg',xml))
if __name__=='__main__':chart()
