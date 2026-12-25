"""Standalone SVG. All plotted points are re-read from the monitoring or diagnosis ledgers."""
from nbase import *
import math,html,csv,xml.etree.ElementTree as et
def read_csv(name,pin):
    fn=D/(name+'.csv')
    assert fh(fn)==pin
    with fn.open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def figure():
    proof=read(D/'LEARNING-RECHECK.json')
    a=read_csv('LEARNING-M0',proof['primary']['table'])
    b=read_csv('LEARNING-M1',proof['second']['table'])
    stages=read_csv('SUFFIX-SUMMARY',read(D/'SUFFIX.json')['tables']['SUFFIX-SUMMARY'])
    assert len(a)==14 and len(b)==16
    components=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="845" viewBox="0 0 1240 845" role="img" aria-labelledby="t d">',
        '<title id="t">提案排序学习曲线与长后缀覆盖</title>',
        '<desc id="d">两个排序头分别在各自监测指标的第十一行选择。下方列出留出位置，按保序搜索首次命中的实测档分类。</desc>',
        '<style>text{font-family:"Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}</style>']
    ink='#153046';muted='#415d70';green='#006e60';blue='#225daa';paper='#fcfdfc';grid='#d3dfe3'
    def label(x,y,v,sz=18,color=ink,bold=400,anchor='start'):
        components.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{sz}" font-weight="{bold}" text-anchor="{anchor}">{html.escape(str(v))}</text>')
    def box(x,y,w,h,fill,r=0):
        components.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}"/>')
    def line(x1,y1,x2,y2,c=grid,w=1):
        components.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" fill="none" stroke-width="{w}"/>')
    def dot(x,y,col,size,note):
        components.append(f'<circle cx="{x}" cy="{y}" r="{size}" fill="{col}" stroke="white" stroke-width="1.3"><title>{html.escape(note)}</title></circle>')
    box(0,0,1240,845,paper)
    label(39,49,'学习排序带来的增益集中在哪里？',32,ink,700)
    label(40,85,'上图用同一批监测供体选检查点。下图用另留的 7,680 个决策位置检查实际候选。',19,muted)
    line(38,104,1202,104,grid,2)
    for left,rows,name,axis,color,subtitle in [
       (42,a,'M0　逐项监督',(.67,.74),blue,'前五分之一的分支覆盖，0 为完成第一轮'),
       (644,b,'M1　同根成对微调',(.63,.665),green,'两段队列的尾部覆盖，0 为微调前')]:
        label(left,145,name,23,ink,700);label(left,177,subtitle,17,muted)
        lo,hi=axis;x0=left+79;y0=381;span=455;top=215
        tx=lambda k:x0+span*k/(len(rows)-1)
        ty=lambda v:y0-(v-lo)*(y0-top)/(hi-lo)
        pick,=[int(q['round']) for q in rows if int(q['selected'])]
        values=[float(q['criterion'])for q in rows]
        assert pick==11 and values[pick]==max(values)
        box(tx(pick)-10,top-4,20,y0-top+6,'#e0eeed',4)
        for j in (0,2,4,6,7):
            v=lo+(hi-lo)*j/7
            line(x0,ty(v),x0+span,ty(v));label(x0-11,ty(v)+5,f'{v:.3f}',15,muted,400,'end')
        for i,v in enumerate(values):
            assert lo<=v<=hi and int(rows[i]['round'])==i
            if i:line(tx(i-1),ty(values[i-1]),tx(i),ty(v),color,2.6)
            if i in (0,3,6,9,11,len(values)-1):
                label(tx(i),y0+25,i,16,color if i==pick else muted,700 if i==pick else 400,'middle')
        for i,v in enumerate(values):
            dot(tx(i),ty(v),color,6.8 if i==pick else 4.1,f'{name}　{i}　{v:.6f}')
        label(left+14,449,'选中第 11 行',18,color,600)
        label(left+153,449,f'{values[pick]:.5f}',22,color,700)
        label(left+311,449,f'末行 {values[-1]:.5f}',17,muted)
    line(614,128,614,455)
    label(42,491,'两条纵轴为不同的加权指标，仅用于各自选点。分数越高越好。',17,muted)
    box(32,516,1176,280,'#eff4f7',12)
    label(54,554,'同样只走 256 步，M1 找回了哪些 W 新目标？',23,ink,700)
    label(54,587,'保序首次命中档',17,muted);label(292,587,'找回率',17,muted);label(910,587,'找回 / 目标',17,muted);label(1137,587,'比例',17,muted,400,'end')
    take={r['group'][5:]:r for r in stages if r['group'].startswith('band/')}
    assert sum(int(v['roots'])for v in take.values())==316 and sum(int(v['m1'])for v in take.values())==119
    last=['N2304m29','N2560m29','N2816m28']
    for i,(title,key)in enumerate([('256',['N256m29']),('768',['N768m29']),('2,048',['N2048m29']),('2,304 至 2,816',last)]):
        y=622+44*i
        n=sum(int(take[k]['roots'])for k in key);found=sum(int(take[k]['m1'])for k in key)
        label(55,y+2,title,19,ink,600)
        box(292,y-14,555,16,'#d4e1e7',5)
        if found:box(292,y-14,555*found/n,16,green,5)
        label(910,y+2,f'{found} / {n}',19,ink,600)
        label(1137,y+2,f'{100*found/n:.1f}%',19,green,700,'end')
    label(40,826,'首次命中档取已实测的保序档位。各行互斥，按最终池里是否出现相同完整路线判定。',16,muted)
    output='\n'.join(components+['</svg>',''])
    et.fromstring(output)
    return output
if __name__=='__main__':
    if sys.argv[1:]==['preview']:sys.stdout.write(figure())
    else:print(put(D/'LEARNING-CURVES.svg',figure()))
